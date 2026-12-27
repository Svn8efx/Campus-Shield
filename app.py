"""CampusShield: Flask, SQLite/MySQL, and JWT admin authentication."""
import hmac
import os
import secrets
import ssl

import certifi
import time
from datetime import datetime, timedelta, timezone
from functools import wraps
from pathlib import Path

import jwt
from flask import Flask, abort, flash, g, make_response, redirect, render_template, request, session, url_for
from sqlalchemy import Column, Integer, MetaData, String, Table, Text, create_engine, delete, func, insert, select, update
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)
production = os.environ.get('APP_ENV') == 'production'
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
    MAX_CONTENT_LENGTH=32 * 1024,
)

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
auth_sessions = Table('auth_sessions', metadata,
    Column('id', String(64), primary_key=True),
    Column('admin_id', Integer, nullable=False, index=True),
    Column('expires_at', Integer, nullable=False, index=True))
login_attempts = Table('login_attempts', metadata,
    Column('bucket', Integer, primary_key=True),
    Column('count', Integer, nullable=False))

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
        _engine = create_engine(url, pool_pre_ping=True, pool_size=1, max_overflow=0, connect_args={"ssl": ssl.create_default_context(cafile=certifi.where())} if url.startswith("mysql+pymysql://") else {})
        _engine_url = url
    return _engine


def init_db():
    metadata.create_all(get_engine())


def public_time():
    return datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')


@app.before_request
def protect_forms():
    if request.method == 'POST':
        supplied = request.form.get('csrf_token', '')
        if not supplied or not hmac.compare_digest(session.get('csrf_token', ''), supplied):
            abort(400, 'Your form has expired. Please refresh the page and try again.')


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


@app.context_processor
def template_helpers():
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_urlsafe(32)
    return {'csrf_token': session['csrf_token'], 'is_admin': current_admin() is not None}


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


@app.route('/')
def home():
    query = select(reports.c.alert_text, reports.c.reviewed_at).where(reports.c.status == 'fraudulent', reports.c.alert_text != '').order_by(reports.c.id.desc()).limit(3)
    with get_engine().connect() as connection:
        latest = connection.execute(query).mappings().all()
    return render_template('home.html', latest=latest)


@app.route('/report', methods=['GET', 'POST'])
def report():
    if request.method == 'POST':
        source = request.form.get('source', '').strip()
        message = request.form.get('message', '').strip()
        link = request.form.get('suspicious_link', '').strip()
        details = request.form.get('details', '').strip()
        if source not in ('WhatsApp', 'Email', 'SMS', 'Social media', 'Other') or not message or len(message) > 5000 or len(link) > 500 or len(details) > 2000:
            flash('Choose a source and enter a message of up to 5,000 characters. Check the other field limits too.', 'error')
            return render_template('report.html', form=request.form), 400
        with get_engine().begin() as connection:
            connection.execute(insert(reports).values(source=source, message=message, suspicious_link=link, details=details, status='pending', alert_text='', created_at=public_time()))
        flash('Your report was submitted for review. Thank you for helping your campus stay aware.', 'success')
        return redirect(url_for('report'))
    return render_template('report.html', form={})


@app.route('/alerts')
def alerts():
    query = select(reports.c.alert_text, reports.c.reviewed_at).where(reports.c.status == 'fraudulent', reports.c.alert_text != '').order_by(reports.c.id.desc())
    with get_engine().connect() as connection:
        items = connection.execute(query).mappings().all()
    return render_template('alerts.html', alerts=items)


@app.route('/awareness')
def awareness():
    return render_template('awareness.html')


def record_login_attempt():
    """A simple shared global limit; not a substitute for a production WAF."""
    bucket = int(time.time()) // 900
    engine = get_engine()
    # Updating first and inserting second handles SQLite and MySQL without dialect-specific SQL.
    with engine.begin() as connection:
        connection.execute(delete(login_attempts).where(login_attempts.c.bucket < bucket - 1))
        result = connection.execute(update(login_attempts).where(login_attempts.c.bucket == bucket).values(count=login_attempts.c.count + 1))
    if not result.rowcount:
        try:
            with engine.begin() as connection:
                connection.execute(insert(login_attempts).values(bucket=bucket, count=1))
        except IntegrityError:
            with engine.begin() as connection:
                connection.execute(update(login_attempts).where(login_attempts.c.bucket == bucket).values(count=login_attempts.c.count + 1))
    with engine.connect() as connection:
        return connection.execute(select(login_attempts.c.count).where(login_attempts.c.bucket == bucket)).scalar_one()


@app.route('/admin/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if record_login_attempt() > 30:
            flash('Too many login attempts. Please try again later.', 'error')
            return render_template('login.html'), 429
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
            session.clear()
            flash('Welcome to the admin dashboard.', 'success')
            response = make_response(redirect(url_for('dashboard')))
            response.set_cookie('admin_token', token, max_age=7200, httponly=True, secure=production, samesite='Lax')
            return response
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
    session.clear()
    flash('You have been logged out.', 'success')
    response = make_response(redirect(url_for('home')))
    response.delete_cookie('admin_token', secure=production, httponly=True, samesite='Lax')
    return response


@app.route('/admin')
@admin_required
def dashboard():
    status = request.args.get('status', 'all')
    query = select(reports).order_by(reports.c.id.desc())
    if status in ('pending', 'fraudulent', 'genuine'):
        query = query.where(reports.c.status == status)
    else:
        status = 'all'
    with get_engine().connect() as connection:
        all_reports = connection.execute(query).mappings().all()
        counts = {row.status: row.total for row in connection.execute(select(reports.c.status, func.count().label('total')).group_by(reports.c.status))}
    return render_template('dashboard.html', reports=all_reports, counts=counts, selected=status)


@app.route('/admin/report/<int:report_id>', methods=['POST'])
@admin_required
def review(report_id):
    status = request.form.get('status', '')
    alert_text = request.form.get('alert_text', '').strip()
    if status not in ('pending', 'fraudulent', 'genuine') or len(alert_text) > 1000:
        abort(400)
    if status == 'fraudulent' and not alert_text:
        flash('Write a public warning before marking a report fraudulent. Do not include personal information or clickable links.', 'error')
        return redirect(url_for('dashboard'))
    if status != 'fraudulent':
        alert_text = ''
    with get_engine().begin() as connection:
        result = connection.execute(update(reports).where(reports.c.id == report_id).values(status=status, alert_text=alert_text, reviewed_at=public_time()))
    if not result.rowcount:
        abort(404)
    flash('Report updated.', 'success')
    return redirect(url_for('dashboard'))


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
