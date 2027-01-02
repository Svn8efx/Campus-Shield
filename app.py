"""CampusShield: Flask, SQLite/MySQL, and JWT admin authentication."""
import hmac
import ipaddress
import json
import os
import re
import secrets
import ssl
from urllib import parse, request as urlrequest

import certifi
import time
from datetime import datetime, timedelta, timezone
from functools import wraps
from pathlib import Path

import jwt
from flask import Flask, abort, flash, g, make_response, redirect, render_template, request, session, url_for
from sqlalchemy import Column, Index, Integer, MetaData, String, Table, Text, create_engine, delete, func, insert, select, update
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

# Load settings once when the app starts. Production needs persistent secrets.
BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__, static_folder='public/static', static_url_path='/static')
production = os.environ.get('APP_ENV') == 'production' or os.environ.get('VERCEL_ENV') == 'production'
secret = os.environ.get('SECRET_KEY')
jwt_secret = os.environ.get('JWT_SECRET_KEY')
database_url = os.environ.get('DATABASE_URL')
if production and (not secret or len(secret) < 32 or not jwt_secret or len(jwt_secret) < 32 or secret == jwt_secret):
    raise RuntimeError('Set distinct SECRET_KEY and JWT_SECRET_KEY values of at least 32 characters.')
if production and not database_url:
    raise RuntimeError('Set DATABASE_URL to your persistent SQL database before starting production.')
app.config.update(
    SECRET_KEY=secret or secrets.token_hex(32),
    JWT_SECRET_KEY=jwt_secret or secrets.token_hex(32),
    DATABASE_URL=database_url or f'sqlite:///{(BASE_DIR / "campus.db").as_posix()}',
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=production,
    PERMANENT_SESSION_LIFETIME=timedelta(days=60),
    MAX_CONTENT_LENGTH=32 * 1024,
    LOGIN_FAILURE_LIMIT=30,
    LOGIN_WINDOW_SECONDS=900,
    REPORT_POST_LIMIT=5,
    REPORT_WINDOW_SECONDS=900,
    STUDENT_REPORT_SHORT_LIMIT=5,
    STUDENT_REPORT_SHORT_WINDOW_SECONDS=900,
    STUDENT_REPORT_DAILY_LIMIT=20,
    STUDENT_REPORT_DAILY_WINDOW_SECONDS=86400,
    TURNSTILE_REQUIRED=production or os.environ.get('TURNSTILE_ENABLED', '').lower() in ('1', 'true', 'yes'),
    TURNSTILE_SITE_KEY=os.environ.get('TURNSTILE_SITE_KEY', ''),
    TURNSTILE_SECRET_KEY=os.environ.get('TURNSTILE_SECRET_KEY', ''),
    TURNSTILE_EXPECTED_HOSTNAME='project-mcy66.vercel.app' if production else '',
    DASHBOARD_PAGE_SIZE=20,
    ALERTS_PAGE_SIZE=10,
    STUDENT_LOGIN_FAILURE_LIMIT=10,
    STUDENT_SIGNUP_LIMIT=5,
    STUDENT_AUTH_WINDOW_SECONDS=900,
)

# These table definitions are shared by SQLite locally and MySQL in production.
metadata = MetaData()
admins = Table('admins', metadata,
    Column('id', Integer, primary_key=True),
    Column('username', String(100), unique=True, nullable=False),
    Column('password_hash', String(255), nullable=False))
reports = Table('reports', metadata,
    Column('id', Integer, primary_key=True),
    Column('source', String(30), nullable=False),
    Column('message', Text, nullable=False),
    Column('suspicious_link', String(500), nullable=False, default=''),
    Column('details', Text, nullable=False, default=''),
    Column('status', String(16), nullable=False, default='pending'),
    Column('alert_text', Text, nullable=False, default=''),
    Column('created_at', String(32), nullable=False),
    Column('reviewed_at', String(32)))
# Public details are separately authored by an administrator; submitted reports stay private.
alert_details = Table('alert_details', metadata,
    Column('report_id', Integer, primary_key=True),
    Column('title', String(200), nullable=False),
    Column('channel', String(80), nullable=False, default=''),
    Column('claimed_sender', String(200), nullable=False, default=''),
    Column('sender', String(500), nullable=False, default=''),
    Column('message', Text, nullable=False, default=''),
    Column('warning_signs', Text, nullable=False, default=''),
    Column('advice', Text, nullable=False, default=''),
    Column('source_note', Text, nullable=False, default=''))
# Admin and student sessions are kept separately so one login does not replace the other.
auth_sessions = Table('auth_sessions', metadata,
    Column('id', String(64), primary_key=True),
    Column('admin_id', Integer, nullable=False, index=True),
    Column('expires_at', Integer, nullable=False, index=True))
students = Table('students', metadata,
    Column('id', Integer, primary_key=True),
    Column('username', String(32), unique=True, nullable=False),
    Column('password_hash', String(255), nullable=False))
student_profiles = Table('student_profiles', metadata,
    Column('student_id', Integer, primary_key=True),
    Column('name', String(80), nullable=False))
student_sessions = Table('student_sessions', metadata,
    Column('id', String(64), primary_key=True),
    Column('student_id', Integer, nullable=False, index=True),
    Column('expires_at', Integer, nullable=False, index=True))
# Visitor limits store a keyed hash rather than a raw IP address.
student_login_rate_limits = Table('student_login_rate_limits', metadata,
    Column('visitor_hash', String(64), primary_key=True),
    Column('bucket', Integer, primary_key=True, index=True),
    Column('count', Integer, nullable=False))
student_signup_rate_limits = Table('student_signup_rate_limits', metadata,
    Column('visitor_hash', String(64), primary_key=True),
    Column('bucket', Integer, primary_key=True, index=True),
    Column('count', Integer, nullable=False))
login_rate_limits = Table('login_rate_limits', metadata,
    Column('visitor_hash', String(64), primary_key=True),
    Column('bucket', Integer, primary_key=True, index=True),
    Column('count', Integer, nullable=False))
report_rate_limits = Table('report_rate_limits', metadata,
    Column('visitor_hash', String(64), primary_key=True),
    Column('bucket', Integer, primary_key=True, index=True),
    Column('count', Integer, nullable=False))

# Separate account buckets; only accepted reports consume this quota.
student_report_rate_limits = Table('student_report_rate_limits', metadata,
    Column('student_id', Integer, primary_key=True),
    Column('window_seconds', Integer, primary_key=True),
    Column('bucket', Integer, primary_key=True),
    Column('count', Integer, nullable=False))
Index('ix_student_report_window_bucket', student_report_rate_limits.c.window_seconds, student_report_rate_limits.c.bucket)

_engine = None
_engine_url = None


def get_engine():
    """Build a reusable SQLAlchemy engine for the configured SQL database."""
    global _engine, _engine_url
    url = app.config['DATABASE_URL']
    if _engine is None or _engine_url != url:
        if _engine is not None:
            _engine.dispose()
        if not (url.startswith('sqlite:///') or url.startswith('mysql+pymysql://')):
            raise RuntimeError('DATABASE_URL must use sqlite:/// or mysql+pymysql://')
        _engine = create_engine(
            url,
            pool_pre_ping=True,
            pool_size=1,
            max_overflow=0,
            connect_args={"ssl": ssl.create_default_context(cafile=certifi.where())}
            if url.startswith("mysql+pymysql://") else {},
        )
        _engine_url = url
    return _engine


def init_db():
    metadata.create_all(get_engine())


def public_time():
    return datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')


def visitor_hash():
    """Use Vercel's overwritten header only within its hosted runtime."""
    candidate = (
        request.headers.get('X-Vercel-Forwarded-For', '')
        if os.environ.get('VERCEL') == '1' else ''
    )
    try:
        address = str(ipaddress.ip_address(candidate.strip()))
    except ValueError:
        try:
            address = str(ipaddress.ip_address(request.remote_addr or ''))
        except ValueError:
            address = 'unknown'
    return hmac.digest(app.config['SECRET_KEY'].encode(), address.encode(), 'sha256').hex()


def rate_count(table, seconds, increment=False):
    """Count a visitor in a fixed window, using an atomic database upsert."""
    bucket = int(time.time()) // seconds
    key = visitor_hash()
    engine = get_engine()
    with engine.begin() as connection:
        connection.execute(delete(table).where(table.c.bucket < bucket))
    # Commit cleanup first so an expired-bucket range lock is not held while
    # another request inserts or updates its current bucket (notably on MySQL).
    with engine.begin() as connection:
        if increment:
            if engine.dialect.name == 'sqlite':
                statement = sqlite_insert(table).values(visitor_hash=key, bucket=bucket, count=1)
                statement = statement.on_conflict_do_update(index_elements=['visitor_hash', 'bucket'], set_={'count': table.c.count + 1})
            else:
                statement = mysql_insert(table).values(visitor_hash=key, bucket=bucket, count=1)
                statement = statement.on_duplicate_key_update(count=table.c.count + 1)
            connection.execute(statement)
        count = connection.execute(select(table.c.count).where(table.c.visitor_hash == key, table.c.bucket == bucket)).scalar_one_or_none()
    return count or 0



class StudentReportLimitReached(Exception):
    def __init__(self, seconds):
        self.seconds = seconds


def save_student_report(student_id, source, message, link, details):
    """Atomically reserve both account quotas and save the report, or roll back all three."""
    now = int(time.time())
    windows = [(app.config['STUDENT_REPORT_SHORT_WINDOW_SECONDS'], app.config['STUDENT_REPORT_SHORT_LIMIT']),
               (app.config['STUDENT_REPORT_DAILY_WINDOW_SECONDS'], app.config['STUDENT_REPORT_DAILY_LIMIT'])]
    engine = get_engine()
    # Expired counters are temporary bookkeeping; existing reports/accounts are never removed.
    with engine.begin() as connection:
        for seconds, _ in windows:
            connection.execute(delete(student_report_rate_limits).where(
                student_report_rate_limits.c.window_seconds == seconds,
                student_report_rate_limits.c.bucket < now // seconds))
    with engine.begin() as connection:
        for seconds, limit in windows:
            bucket = now // seconds
            values = dict(student_id=student_id, window_seconds=seconds, bucket=bucket, count=1)
            if engine.dialect.name == 'sqlite':
                stmt = sqlite_insert(student_report_rate_limits).values(**values)
                stmt = stmt.on_conflict_do_update(index_elements=['student_id', 'window_seconds', 'bucket'],
                                                  set_={'count': student_report_rate_limits.c.count + 1})
            else:
                stmt = mysql_insert(student_report_rate_limits).values(**values)
                stmt = stmt.on_duplicate_key_update(count=student_report_rate_limits.c.count + 1)
            connection.execute(stmt)
            count = connection.execute(select(student_report_rate_limits.c.count).where(
                student_report_rate_limits.c.student_id == student_id,
                student_report_rate_limits.c.window_seconds == seconds,
                student_report_rate_limits.c.bucket == bucket)).scalar_one()
            if count > limit:
                raise StudentReportLimitReached(seconds)
        connection.execute(insert(reports).values(source=source, message=message, suspicious_link=link,
                           details=details, status='pending', alert_text='', created_at=public_time()))


def turnstile_required():
    # Environment markers cannot be overridden by a local-only opt-out.
    return (production or os.environ.get('VERCEL_ENV') == 'production' or
            app.config['TURNSTILE_REQUIRED'])


def verify_turnstile(token):
    """Verify a single-use token with Cloudflare; fail closed on any service error."""
    site_key = app.config['TURNSTILE_SITE_KEY']
    secret_key = app.config['TURNSTILE_SECRET_KEY']
    if not site_key or not secret_key or not token or len(token) > 2048:
        return False
    payload = parse.urlencode({'secret': secret_key, 'response': token}).encode('utf-8')
    req = urlrequest.Request('https://challenges.cloudflare.com/turnstile/v0/siteverify', data=payload)
    try:
        context = ssl.create_default_context(cafile=certifi.where())
        with urlrequest.urlopen(req, timeout=5, context=context) as response:
            result = json.loads(response.read(16385))
        if not isinstance(result, dict) or result.get('success') is not True:
            return False
        hostname = app.config['TURNSTILE_EXPECTED_HOSTNAME']
        return not hostname or result.get('hostname') == hostname
    except (OSError, ValueError, TypeError):
        return False


def rate_limited_response(template, seconds, **context):
    response = make_response(render_template(template, **context), 429)
    response.headers['Retry-After'] = str(seconds - int(time.time()) % seconds)
    return response


# Check the CSRF token before accepting any form submission.
@app.before_request
def protect_forms():
    if request.method == 'POST':
        supplied = request.form.get('csrf_token', '')
        if not supplied or not hmac.compare_digest(
            session.get('csrf_token', '').encode('utf-8'), supplied.encode('utf-8')
        ):
            abort(400, 'Your form has expired. Please refresh the page and try again.')


# Read the signed admin cookie and check that its database session still exists.
def current_admin():
    if 'admin' in g:
        return g.admin
    g.admin = None
    token = request.cookies.get('admin_token')
    if not token:
        return None
    try:
        claims = jwt.decode(token, app.config['JWT_SECRET_KEY'], algorithms=['HS256'], options={'require': ['sub', 'exp', 'iat', 'jti']})
        if not isinstance(claims['jti'], str) or len(claims['jti']) > 64:
            return None
        admin_id = int(claims['sub'])
        query = select(admins).join(auth_sessions, admins.c.id == auth_sessions.c.admin_id).where(
            auth_sessions.c.id == claims['jti'], admins.c.id == admin_id, auth_sessions.c.expires_at > int(time.time()))
        with get_engine().connect() as connection:
            g.admin = connection.execute(query).mappings().first()
    except (jwt.InvalidTokenError, TypeError, KeyError, ValueError, OverflowError):
        pass
    return g.admin


# Read the student session and use the username when no profile name exists.
def current_student():
    if 'student' in g:
        return g.student
    g.student = None
    token = session.get('student_session_id')
    if not isinstance(token, str) or not token or len(token) > 64:
        return None
    query = select(students.c.id, students.c.username,
        func.coalesce(student_profiles.c.name, students.c.username).label('display_name')).select_from(
        students.join(student_sessions, students.c.id == student_sessions.c.student_id)
        .outerjoin(student_profiles, students.c.id == student_profiles.c.student_id)
    ).where(student_sessions.c.id == token, student_sessions.c.expires_at > int(time.time()))
    with get_engine().connect() as connection:
        g.student = connection.execute(query).mappings().first()
    return g.student


def student_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_student():
            flash('Please sign in as a student before submitting a report.', 'error')
            return redirect(url_for('student_login'))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def template_helpers():
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_urlsafe(32)
    return {
        'csrf_token': session['csrf_token'],
        'is_admin': current_admin() is not None,
        'student': current_student(),
    }


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_admin():
            flash('Please log in to access the admin dashboard.', 'error')
            return redirect(url_for('login'))
        return view(*args, **kwargs)
    return wrapped


@app.after_request
def security_headers(response):
    response.headers['Cache-Control'] = 'no-store, private'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    return response


# Public pages: home, verified alerts, and safety advice.
@app.route('/')
def home():
    query = (
        select(reports.c.id, reports.c.alert_text, reports.c.reviewed_at,
               alert_details.c.title, alert_details.c.channel)
        .select_from(reports.join(alert_details, reports.c.id == alert_details.c.report_id))
        .where(reports.c.status == 'fraudulent', reports.c.alert_text != '')
        .order_by(reports.c.id.desc())
        .limit(3)
    )
    with get_engine().connect() as connection:
        latest = connection.execute(query).mappings().all()
    return render_template('home.html', latest=latest)


# Reports are private until an admin writes and publishes a separate warning.
@app.route('/report', methods=['GET', 'POST'])
@student_required
def report():
    if request.method == 'POST':
        window = app.config['REPORT_WINDOW_SECONDS']
        if rate_count(report_rate_limits, window, increment=True) > app.config['REPORT_POST_LIMIT']:
            flash('You have sent several reports recently. Please wait a little and try again; your text is still here.', 'error')
            return rate_limited_response('report.html', window, form=request.form)
        source = request.form.get('source', '').strip()
        message = request.form.get('message', '').strip()
        link = request.form.get('suspicious_link', '').strip()
        details = request.form.get('details', '').strip()
        if source not in ('WhatsApp', 'Email', 'SMS', 'Social media', 'Other') or not message or len(message) > 5000 or len(link) > 500 or len(details) > 2000:
            flash('Choose a source and enter a message of up to 5,000 characters. Check the other field limits too.', 'error')
            return render_template('report.html', form=request.form), 400
        try:
            save_student_report(current_student()['id'], source, message, link, details)
        except StudentReportLimitReached as limited:
            flash('Your account has reached its reporting limit. Please wait and try again; your text is still here.', 'error')
            return rate_limited_response('report.html', limited.seconds, form=request.form)
        flash('Your report was submitted for review. Thank you for helping your campus stay aware.', 'success')
        return redirect(url_for('report'))
    return render_template('report.html', form={})


@app.route('/alerts')
def alerts():
    page = max(1, request.args.get('page', 1, type=int))
    per_page = app.config['ALERTS_PAGE_SIZE']
    published = (reports.c.status == 'fraudulent') & (reports.c.alert_text != '')
    joined = reports.join(alert_details, reports.c.id == alert_details.c.report_id)
    with get_engine().connect() as connection:
        total = connection.execute(select(func.count()).select_from(joined).where(published)).scalar_one()
        pages = max(1, (total + per_page - 1) // per_page)
        page = min(page, pages)
        query = (select(reports.c.id, reports.c.alert_text, reports.c.reviewed_at,
                        alert_details.c.title, alert_details.c.channel)
                 .select_from(joined).where(published).order_by(reports.c.id.desc())
                 .limit(per_page).offset((page - 1) * per_page))
        items = connection.execute(query).mappings().all()
    return render_template('alerts.html', alerts=items, page=page, pages=pages)


@app.route('/alerts/<int:report_id>')
def alert_detail(report_id):
    query = (select(reports.c.id, reports.c.alert_text, reports.c.reviewed_at, alert_details)
             .select_from(reports.join(alert_details, reports.c.id == alert_details.c.report_id))
             .where(reports.c.id == report_id, reports.c.status == 'fraudulent', reports.c.alert_text != ''))
    with get_engine().connect() as connection:
        item = connection.execute(query).mappings().first()
    if item is None:
        abort(404)
    page = max(1, request.args.get('page', 1, type=int))
    return render_template('alert_detail.html', alert=item, page=page)


@app.route('/awareness')
def awareness():
    return render_template('awareness.html')


@app.errorhandler(404)
def page_not_found(_error):
    return render_template('404.html'), 404


# Student accounts are needed to send a report, but not to read alerts.
@app.route('/student/signup', methods=['GET', 'POST'])
def student_signup():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        username = request.form.get('username', '').strip().lower()
        window = app.config['STUDENT_AUTH_WINDOW_SECONDS']
        if rate_count(student_signup_rate_limits, window, increment=True) > app.config['STUDENT_SIGNUP_LIMIT']:
            flash('Too many sign-up attempts. Please wait a little and try again.', 'error')
            return rate_limited_response('student_signup.html', window, name=name, username=username, turnstile_required=turnstile_required(), turnstile_site_key=app.config['TURNSTILE_SITE_KEY'])
        password = request.form.get('password', '')
        confirmation = request.form.get('confirm_password', '')
        if not name or len(name) > 80 or not all(char.isprintable() for char in name):
            flash('Enter a name between 1 and 80 characters.', 'error')
        elif not re.fullmatch(r'[a-z0-9_]{3,32}', username):
            flash('Use 3–32 letters, numbers or underscores for your username.', 'error')
        elif (len(password) < 8 or len(password) > 256 or
              not re.search(r'[A-Z]', password) or not re.search(r'[a-z]', password) or
              not re.search(r'[0-9]', password)):
            flash('Use 8–256 characters with at least one uppercase letter, one lowercase letter and one number.', 'error')
        elif password != confirmation:
            flash('Your passwords do not match. Please try again.', 'error')
        elif turnstile_required() and not verify_turnstile(request.form.get('cf-turnstile-response', '')):
            flash('Verification could not be completed. Please try again.', 'error')
        else:
            password_hash = generate_password_hash(password)
            try:
                with get_engine().begin() as connection:
                    student_id = connection.execute(insert(students).values(username=username, password_hash=password_hash)).inserted_primary_key[0]
                    connection.execute(insert(student_profiles).values(student_id=student_id, name=name))
            except IntegrityError:
                flash('That username is already taken. Please choose another.', 'error')
            else:
                flash('Your account is ready. Sign in to submit a report.', 'success')
                return redirect(url_for('student_login'))
        return render_template('student_signup.html', name=name, username=username, turnstile_required=turnstile_required(), turnstile_site_key=app.config['TURNSTILE_SITE_KEY']), 400
    return render_template('student_signup.html', name='', username='', turnstile_required=turnstile_required(), turnstile_site_key=app.config['TURNSTILE_SITE_KEY'])


@app.route('/student/login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip().lower()
        password = request.form.get('password', '')
        remember = request.form.get('remember') == '1'
        window = app.config['STUDENT_AUTH_WINDOW_SECONDS']
        if rate_count(student_login_rate_limits, window) >= app.config['STUDENT_LOGIN_FAILURE_LIMIT']:
            flash('Too many sign-in attempts. Please wait a little and try again.', 'error')
            return rate_limited_response('student_login.html', window, username=username, remember=remember)
        with get_engine().connect() as connection:
            query = select(students, func.coalesce(student_profiles.c.name, students.c.username).label('display_name')).select_from(
                students.outerjoin(student_profiles, students.c.id == student_profiles.c.student_id)
            ).where(students.c.username == username)
            student = connection.execute(query).mappings().first() if len(username) <= 32 else None
        if student and len(password) <= 256 and check_password_hash(student['password_hash'], password):
            token = secrets.token_urlsafe(32)
            old_token = session.get('student_session_id')
            now = int(time.time())
            with get_engine().begin() as connection:
                connection.execute(delete(student_sessions).where(student_sessions.c.expires_at <= now))
                if isinstance(old_token, str) and len(old_token) <= 64:
                    connection.execute(delete(student_sessions).where(student_sessions.c.id == old_token))
                connection.execute(insert(student_sessions).values(id=token, student_id=student['id'], expires_at=now + (60 * 86400 if remember else 7200)))
            session['student_session_id'] = token
            session.permanent = remember
            session.pop('csrf_token', None)
            flash(f"Hi, {student['display_name']}! You can now submit a report.", 'success')
            return redirect(url_for('report'))
        rate_count(student_login_rate_limits, window, increment=True)
        flash('Incorrect username or password.', 'error')
        return render_template('student_login.html', username=username, remember=remember), 401
    return render_template('student_login.html', username='', remember=False)


@app.route('/student/logout', methods=['POST'])
def student_logout():
    token = session.pop('student_session_id', None)
    session.permanent = False
    if isinstance(token, str) and len(token) <= 64:
        with get_engine().begin() as connection:
            connection.execute(delete(student_sessions).where(student_sessions.c.id == token))
    session.pop('csrf_token', None)
    flash('You have signed out.', 'success')
    return redirect(url_for('home'))


# Admin sign-in uses its own cookie and its own login limit.
@app.route('/admin/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        window = app.config['LOGIN_WINDOW_SECONDS']
        if rate_count(login_rate_limits, window) >= app.config['LOGIN_FAILURE_LIMIT']:
            flash('Too many login attempts. Please try again later.', 'error')
            return rate_limited_response('login.html', window)
        with get_engine().connect() as connection:
            admin = connection.execute(select(admins).where(admins.c.username == username)).mappings().first() if len(username) <= 100 else None
        if admin and len(password) <= 1024 and check_password_hash(admin['password_hash'], password):
            now = datetime.now(timezone.utc)
            expires = now + timedelta(hours=2)
            token_id = secrets.token_urlsafe(32)
            with get_engine().begin() as connection:
                connection.execute(delete(auth_sessions).where(auth_sessions.c.expires_at <= int(time.time())))
                connection.execute(insert(auth_sessions).values(id=token_id, admin_id=admin['id'], expires_at=int(expires.timestamp())))
            token = jwt.encode({'sub': str(admin['id']), 'iat': now, 'exp': expires, 'jti': token_id}, app.config['JWT_SECRET_KEY'], algorithm='HS256')
            student_token = session.get('student_session_id')
            student_remembered = session.permanent
            session.clear()
            if student_token:
                session['student_session_id'] = student_token
                session.permanent = student_remembered
            flash('Welcome to the admin dashboard.', 'success')
            response = make_response(redirect(url_for('dashboard')))
            response.set_cookie('admin_token', token, max_age=7200, httponly=True, secure=production, samesite='Lax')
            return response
        rate_count(login_rate_limits, window, increment=True)
        flash('Incorrect username or password.', 'error')
    return render_template('login.html')


@app.route('/admin/logout', methods=['POST'])
@admin_required
def logout():
    token = request.cookies.get('admin_token', '')
    try:
        claims = jwt.decode(token, app.config['JWT_SECRET_KEY'], algorithms=['HS256'])
        with get_engine().begin() as connection:
            connection.execute(delete(auth_sessions).where(auth_sessions.c.id == claims['jti']))
    except (jwt.InvalidTokenError, KeyError):
        pass
    student_token = session.get('student_session_id')
    student_remembered = session.permanent
    session.clear()
    if student_token:
        session['student_session_id'] = student_token
        session.permanent = student_remembered
    flash('You have been logged out.', 'success')
    response = make_response(redirect(url_for('home')))
    response.delete_cookie('admin_token', secure=production, httponly=True, samesite='Lax')
    return response


# The dashboard filters and paginates reports for review.
@app.route('/admin')
@admin_required
def dashboard():
    status = request.args.get('status', 'all')
    if status in ('pending', 'fraudulent', 'genuine'):
        condition = reports.c.status == status
    else:
        status = 'all'
        condition = True
    try:
        page = max(1, int(request.args.get('page', '1')))
    except ValueError:
        page = 1
    per_page = app.config['DASHBOARD_PAGE_SIZE']
    with get_engine().connect() as connection:
        counts = {row.status: row.total for row in connection.execute(select(reports.c.status, func.count().label('total')).group_by(reports.c.status))}
        total = connection.execute(select(func.count()).select_from(reports).where(condition)).scalar_one()
        pages = max(1, (total + per_page - 1) // per_page)
        page = min(page, pages)
        query = (
            select(reports, *[c.label('public_' + c.name)
                              for c in alert_details.c if c.name != 'report_id'])
            .select_from(reports.outerjoin(alert_details, reports.c.id == alert_details.c.report_id))
            .where(condition)
            .order_by(reports.c.id.desc())
            .limit(per_page)
            .offset((page - 1) * per_page)
        )
        page_reports = connection.execute(query).mappings().all()
    return render_template('dashboard.html', reports=page_reports, counts=counts, selected=status, page=page, pages=pages)


# Only the fields written by the admin are included in a public warning.
@app.route('/admin/report/<int:report_id>', methods=['POST'])
@admin_required
def review(report_id):
    status = request.form.get('status', '')
    alert_text = request.form.get('alert_text', '').strip()
    limits = {'title': 200, 'channel': 80, 'claimed_sender': 200, 'sender': 500,
              'message': 5000, 'warning_signs': 2000, 'advice': 2000, 'source_note': 1000}
    public_details = {name: request.form.get('public_' + name, '').strip() for name in limits}
    if any(len(public_details[name]) > limit for name, limit in limits.items()):
        abort(400)
    selected = request.form.get('filter', 'all')
    selected = selected if selected in ('all', 'pending', 'fraudulent', 'genuine') else 'all'
    page = request.form.get('page', '1')
    destination = url_for('dashboard', status=selected, page=page)
    if status not in ('pending', 'fraudulent', 'genuine') or len(alert_text) > 1000:
        abort(400)
    if status == 'fraudulent' and not alert_text:
        flash('Write a public warning before marking a report fraudulent. Remove reporter information and keep suspicious links as text.', 'error')
        return redirect(destination)
    if status == 'fraudulent' and not public_details['title']:
        flash('Add a public title before publishing the detailed alert.', 'error')
        return redirect(destination)
    if status != 'fraudulent':
        alert_text = ''
    with get_engine().begin() as connection:
        result = connection.execute(update(reports).where(reports.c.id == report_id).values(status=status, alert_text=alert_text, reviewed_at=public_time()))
        if not result.rowcount:
            abort(404)
        if status == 'fraudulent':
            exists = connection.execute(select(alert_details.c.report_id).where(alert_details.c.report_id == report_id)).first()
            if exists:
                connection.execute(update(alert_details).where(alert_details.c.report_id == report_id).values(**public_details))
            else:
                connection.execute(insert(alert_details).values(report_id=report_id, **public_details))
    flash('Report updated.', 'success')
    return redirect(destination)


# These commands prepare the database and manage an admin from the terminal.
@app.cli.command('init-db')
def init_db_command():
    """Create missing SQL tables. This does not remove existing data."""
    init_db()
    print('Database tables are ready.')


@app.cli.command('create-admin')
def create_admin():
    """Create or reset an admin on the currently configured SQL database."""
    import getpass
    username = input('Admin username: ').strip()
    password = getpass.getpass('Admin password (at least 12 characters): ')
    if not username or len(username) > 100 or len(password) < 12 or len(password) > 1024:
        print('Use a username (1–100 characters) and a password (12–1024 characters).')
        return
    init_db()
    with get_engine().begin() as connection:
        existing = connection.execute(select(admins.c.id).where(admins.c.username == username)).scalar_one_or_none()
        if existing is not None:
            connection.execute(delete(auth_sessions).where(auth_sessions.c.admin_id == existing))
            connection.execute(update(admins).where(admins.c.id == existing).values(password_hash=generate_password_hash(password)))
        else:
            connection.execute(insert(admins).values(username=username, password_hash=generate_password_hash(password)))
    print('Admin account saved. The password was hidden while typing.')


if not production:
    init_db()

if __name__ == '__main__':
    app.run(debug=False)
