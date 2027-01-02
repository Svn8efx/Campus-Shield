"""Tests use a temporary real SQLite database, never the user's data."""
import os
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch, MagicMock

_temp = tempfile.TemporaryDirectory()
os.environ['DATABASE_URL'] = 'sqlite:///' + (Path(_temp.name) / 'test.db').as_posix()
os.environ.pop('APP_ENV', None)
from sqlalchemy import insert, select, text
from werkzeug.security import generate_password_hash
from app import (
    StudentReportLimitReached, admins, alert_details, app, get_engine, init_db,
    login_rate_limits, metadata, rate_count, report_rate_limits, reports,
    save_student_report, student_profiles, student_report_rate_limits,
    student_sessions, students, verify_turnstile,
)


class CampusReporterTest(unittest.TestCase):
    # Start each test with a fresh local database and a signed-in student.
    def setUp(self):
        app.config['TESTING'] = True
        app.config.update(LOGIN_FAILURE_LIMIT=30, LOGIN_WINDOW_SECONDS=900,
                          REPORT_POST_LIMIT=5, REPORT_WINDOW_SECONDS=900, DASHBOARD_PAGE_SIZE=20,
                          STUDENT_LOGIN_FAILURE_LIMIT=10, STUDENT_SIGNUP_LIMIT=5, STUDENT_AUTH_WINDOW_SECONDS=900,
                          STUDENT_REPORT_SHORT_LIMIT=5, STUDENT_REPORT_SHORT_WINDOW_SECONDS=900,
                          STUDENT_REPORT_DAILY_LIMIT=20, STUDENT_REPORT_DAILY_WINDOW_SECONDS=86400,
                          TURNSTILE_REQUIRED=False, TURNSTILE_SITE_KEY='', TURNSTILE_SECRET_KEY='', TURNSTILE_EXPECTED_HOSTNAME='')
        metadata.drop_all(get_engine())
        init_db()
        with get_engine().begin() as connection:
            connection.execute(insert(admins).values(username='admin', password_hash=generate_password_hash('example-password')))
            student_id = connection.execute(insert(students).values(username='existing_student', password_hash=generate_password_hash('student-password-123'))).inserted_primary_key[0]
            connection.execute(insert(student_sessions).values(id='fixture-session', student_id=student_id, expires_at=int(time.time()) + 7200))
        self.client = app.test_client()
        with self.client.session_transaction() as sess:
            sess['student_session_id'] = 'fixture-session'

    def post_form(self, url, data):
        with self.client.session_transaction() as sess:
            sess['csrf_token'] = 'test-token'
        return self.client.post(url, data={**data, 'csrf_token': 'test-token'}, follow_redirects=True)

    def login(self):
        return self.post_form('/admin/login', {'username': 'admin', 'password': 'example-password'})

    def submit(self, message='You won a scholarship!'):
        return self.post_form('/report', {'source': 'SMS', 'message': message, 'details': 'Example only'})

    def report_id(self):
        with get_engine().connect() as connection:
            return connection.execute(select(reports.c.id)).scalar_one()

    def test_public_pages_and_admin_protection(self):
        for path in ['/', '/report', '/alerts', '/awareness', '/admin/login', '/static/favicon.svg', '/static/app.js']:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            response.close()
        self.assertEqual(self.client.get('/admin').status_code, 302)

    def test_static_urls_serve_public_assets(self):
        for name, mimes in [('style.css', {'text/css'}), ('redesign.css', {'text/css'}), ('app.js', {'text/javascript', 'application/javascript'}), ('favicon.svg', {'image/svg+xml'})]:
            with self.subTest(asset=name):
                response = self.client.get('/static/' + name)
                try:
                    self.assertEqual(response.status_code, 200)
                    self.assertIn(response.mimetype, mimes)
                    self.assertEqual(response.data, (Path(app.root_path) / 'public' / 'static' / name).read_bytes())
                finally:
                    response.close()

    def test_base_template_default_title(self):
        from flask import render_template
        with app.test_request_context('/'):
            self.assertIn('<title>CampusShield</title>', render_template('base.html'))

    def test_header_profile_and_admin_navigation(self):
        page = self.client.get('/').data
        header = page.split(b'<header', 1)[1].split(b'</header>', 1)[0]
        footer = page.split(b'<footer', 1)[1].split(b'</footer>', 1)[0]
        self.assertIn(b'href="https://github.com/Svn8efx"', header)
        self.assertIn(b'aria-label="Svn8efx on GitHub"', header)
        self.assertIn(b'rel="noopener noreferrer"', header)
        self.assertNotIn(b'href="/admin/login"', header)
        self.assertIn(b'href="/admin/login"', footer)
        self.assertEqual(self.client.get('/admin').status_code, 302)
        self.login()
        logged_in_header = self.client.get('/').data.split(b'<header', 1)[1].split(b'</header>', 1)[0]
        self.assertIn(b'href="/admin"', logged_in_header)
        self.assertIn(b'>Dashboard</a>', logged_in_header)

    def test_custom_404_page_keeps_status_and_home_link(self):
        response = self.client.get('/this-page-does-not-exist')
        self.assertEqual(response.status_code, 404)
        self.assertIn(b'This link leads nowhere.', response.data)
        self.assertIn(b'Back to home', response.data)

    def test_home_latest_alerts_use_warning_style_and_only_published_reports(self):
        with get_engine().begin() as connection:
            for i in range(4):
                new_id = connection.execute(insert(reports).values(source='SMS', message='private', suspicious_link='', details='', status='fraudulent', alert_text=f'Example warning {i}', created_at='2026-01-01', reviewed_at=None)).inserted_primary_key[0]
                connection.execute(insert(alert_details).values(report_id=new_id, title=f'Alert {i}'))
            connection.execute(insert(reports).values(source='SMS', message='unreviewed secret', suspicious_link='', details='', status='pending', alert_text='', created_at='2026-01-01'))
        home = self.client.get('/').data
        self.assertEqual(home.count(b'class="alert-card verified-warning"'), 3)
        self.assertEqual(home.count(b'class="warning-stamp"'), 3)
        self.assertNotIn(b'Example warning 0', home)
        self.assertIn(b'Example warning 3', home)
        self.assertNotIn(b'unreviewed secret', home)

    def test_public_alerts_paginate_and_preserve_return_page(self):
        with get_engine().begin() as connection:
            for i in range(1, 21):
                report_id = connection.execute(insert(reports).values(source='SMS', message='private',
                    status='fraudulent', alert_text=f'Public warning {i:02d}', created_at='2026-01-01')).inserted_primary_key[0]
                connection.execute(insert(alert_details).values(report_id=report_id, title=f'Example {i:02d}'))
            pending_id = connection.execute(insert(reports).values(source='SMS', message='private',
                status='pending', alert_text='Unpublished warning', created_at='2026-01-01')).inserted_primary_key[0]
            connection.execute(insert(alert_details).values(report_id=pending_id, title='Unpublished example'))
            connection.execute(insert(reports).values(source='SMS', message='private',
                status='fraudulent', alert_text='Legacy warning', created_at='2026-01-01'))
        first = self.client.get('/alerts').data
        second = self.client.get('/alerts?page=2').data
        self.assertEqual(first.count(b'class="alert-card verified-warning"'), 10)
        self.assertEqual(second.count(b'class="alert-card verified-warning"'), 10)
        self.assertIn(b'Example 20', first)
        self.assertNotIn(b'Example 10', first)
        self.assertIn(b'Example 10', second)
        self.assertIn(b'Example 01', second)
        self.assertNotIn(b'Unpublished example', first + second)
        self.assertNotIn(b'Legacy warning', first + second)
        self.assertIn(b'Page 1 of 2', first)
        self.assertIn(b'href="/alerts?page=2"', first)
        self.assertNotIn(b'rel="prev"', first)
        self.assertIn(b'Page 2 of 2', second)
        self.assertIn(b'href="/alerts?page=1"', second)
        self.assertNotIn(b'rel="next"', second)
        self.assertIn(b'/alerts/10?page=2', second)
        details = self.client.get('/alerts/10?page=2').data
        self.assertIn(b'href="/alerts?page=2"', details)
        self.assertIn(b'Page 1 of 2', self.client.get('/alerts?page=bad').data)
        self.assertIn(b'Page 1 of 2', self.client.get('/alerts?page=-3').data)
        self.assertIn(b'Page 2 of 2', self.client.get('/alerts?page=999').data)

    def test_public_alerts_without_multiple_pages_have_no_navigation(self):
        empty = self.client.get('/alerts').data
        self.assertIn(b'No verified alerts yet', empty)
        self.assertNotIn(b'aria-label="Alert pages"', empty)
        with get_engine().begin() as connection:
            for i in range(10):
                report_id = connection.execute(insert(reports).values(source='SMS', message='private',
                    status='fraudulent', alert_text=f'Warning {i}', created_at='2026-01-01')).inserted_primary_key[0]
                connection.execute(insert(alert_details).values(report_id=report_id, title=f'Alert {i}'))
        self.assertNotIn(b'aria-label="Alert pages"', self.client.get('/alerts').data)

    def test_awareness_cards_and_official_reporting_links(self):
        response = self.client.get('/awareness')
        self.assertEqual(response.status_code, 200)
        page = response.data
        self.assertEqual(page.count(b'data-awareness-card'), 6)
        self.assertIn(b'href="/report"', page)
        self.assertIn(b'href="tel:1930"', page)
        self.assertIn(b'href="https://cybercrime.gov.in/"', page)
        self.assertIn(b'href="https://sancharsaathi.gov.in/"', page)

    def test_missing_csrf_and_report_validation(self):
        self.assertEqual(self.client.post('/report', data={'source': 'SMS', 'message': 'hello'}).status_code, 400)
        self.assertEqual(self.post_form('/report', {'source': 'SMS', 'message': ''}).status_code, 400)
        with get_engine().connect() as connection:
            self.assertEqual(connection.execute(select(reports)).all(), [])

    def test_public_alerts_but_reports_require_student_login(self):
        visitor = app.test_client()
        self.assertEqual(visitor.get('/alerts').status_code, 200)
        self.assertEqual(visitor.get('/awareness').status_code, 200)
        self.assertIn('/student/login', visitor.get('/report').headers['Location'])
        with visitor.session_transaction() as sess:
            sess['csrf_token'] = 'test-token'
        response = visitor.post('/report', data={'csrf_token': 'test-token', 'source': 'SMS', 'message': 'example'})
        self.assertEqual(response.status_code, 302)
        self.assertIn('/student/login', response.headers['Location'])
        with get_engine().connect() as connection:
            self.assertEqual(connection.execute(select(reports)).all(), [])

    # Student account and session behaviour.
    def test_student_signup_login_report_and_logout(self):
        visitor = app.test_client()
        def post(path, data):
            with visitor.session_transaction() as sess:
                sess['csrf_token'] = 'test-token'
            return visitor.post(path, data={**data, 'csrf_token': 'test-token'})
        self.assertEqual(visitor.get('/student/signup').status_code, 200)
        response = post('/student/signup', {'name': 'Anish Kumar', 'username': 'Student_One', 'password': 'A-strong-password-123', 'confirm_password': 'A-strong-password-123'})
        self.assertEqual(response.status_code, 302)
        self.assertIn('/student/login', response.headers['Location'])
        with get_engine().connect() as connection:
            row = connection.execute(select(students).where(students.c.username == 'student_one')).mappings().one()
            self.assertEqual(connection.execute(select(student_profiles.c.name).where(student_profiles.c.student_id == row['id'])).scalar_one(), 'Anish Kumar')
            self.assertNotEqual(row['password_hash'], 'A-strong-password-123')
            from werkzeug.security import check_password_hash
            self.assertTrue(check_password_hash(row['password_hash'], 'A-strong-password-123'))
        self.assertEqual(visitor.get('/report').status_code, 302)
        self.assertEqual(post('/student/login', {'username': 'STUDENT_ONE', 'password': 'wrong'}).status_code, 401)
        self.assertEqual(post('/student/login', {'username': 'STUDENT_ONE', 'password': 'A-strong-password-123'}).status_code, 302)
        report_page = visitor.get('/report')
        self.assertEqual(report_page.status_code, 200)
        self.assertIn(b'Hi, Anish Kumar!', report_page.data)
        self.assertIn(b'Hi, Anish Kumar! You can now submit a report.', report_page.data)
        self.assertEqual(visitor.get('/admin').status_code, 302)
        self.assertEqual(post('/report', {'source': 'SMS', 'message': 'Example'}).status_code, 302)
        old_cookie = visitor.get_cookie(app.config['SESSION_COOKIE_NAME']).value
        self.assertTrue(visitor.get_cookie(app.config['SESSION_COOKIE_NAME']).http_only)
        self.assertEqual(post('/student/logout', {}).status_code, 302)
        self.assertEqual(visitor.get('/report').status_code, 302)
        visitor.set_cookie(app.config['SESSION_COOKIE_NAME'], old_cookie)
        self.assertEqual(visitor.get('/report').status_code, 302)

    def test_student_signup_validation_and_csrf(self):
        app.config['STUDENT_SIGNUP_LIMIT'] = 20
        visitor = app.test_client()
        data = {'name': 'New Student', 'username': 'newstudent', 'password': 'A-good-password1', 'confirm_password': 'A-good-password1'}
        self.assertEqual(visitor.post('/student/signup', data=data).status_code, 400)
        with visitor.session_transaction() as sess:
            sess['csrf_token'] = 'test-token'
        base = {**data, 'csrf_token': 'test-token'}
        self.assertEqual(visitor.post('/student/signup', data={**base, 'name': '   '}).status_code, 400)
        self.assertEqual(visitor.post('/student/signup', data={**base, 'name': 'x' * 81}).status_code, 400)
        self.assertEqual(visitor.post('/student/signup', data={**base, 'name': 'Bad\nName'}).status_code, 400)
        self.assertEqual(visitor.post('/student/signup', data={**base, 'username': 'bad name'}).status_code, 400)
        self.assertEqual(visitor.post('/student/signup', data={**base, 'password': 'short', 'confirm_password': 'short'}).status_code, 400)
        self.assertEqual(visitor.post('/student/signup', data={**base, 'confirm_password': 'not-the-same'}).status_code, 400)
        self.assertEqual(visitor.post('/student/signup', data={**base, 'username': 'EXISTING_STUDENT'}).status_code, 400)
        with get_engine().connect() as connection:
            self.assertEqual(len(connection.execute(select(students)).all()), 1)

    def test_student_password_rules_and_existing_password_compatibility(self):
        app.config['STUDENT_SIGNUP_LIMIT'] = 20
        visitor = app.test_client()
        with visitor.session_transaction() as sess:
            sess['csrf_token'] = 'test-token'
        data = {'csrf_token': 'test-token', 'name': 'Test Student', 'username': 'new_student'}
        for password in ['Abcdef1', 'abcdefg1', 'ABCDEFG1', 'Abcdefgh', 'A1' + 'x' * 255]:
            with self.subTest(password=password):
                response = visitor.post('/student/signup', data={**data, 'password': password, 'confirm_password': password})
                self.assertEqual(response.status_code, 400)
                self.assertIn(b'one uppercase letter', response.data)
        response = visitor.post('/student/signup', data={**data, 'password': 'Abcdefg1', 'confirm_password': 'Abcdefg1'})
        self.assertEqual(response.status_code, 302)
        with get_engine().connect() as connection:
            row = connection.execute(select(students).where(students.c.username == 'new_student')).mappings().one()
            from werkzeug.security import check_password_hash
            self.assertTrue(check_password_hash(row['password_hash'], 'Abcdefg1'))
        self.assertEqual(visitor.post('/student/login', data={'csrf_token': 'test-token', 'username': 'existing_student', 'password': 'student-password-123'}).status_code, 302)

    def test_existing_student_greeting_falls_back_to_username(self):
        self.assertIn(b'Hi, existing_student!', self.client.get('/').data)

    def test_init_db_adds_profiles_without_changing_existing_accounts(self):
        student_profiles.drop(get_engine())
        init_db()
        with get_engine().connect() as connection:
            self.assertEqual(connection.execute(select(students.c.username)).scalar_one(), 'existing_student')
            self.assertEqual(connection.execute(select(student_profiles)).all(), [])
        self.assertIn(b'Hi, existing_student!', self.client.get('/report').data)

    def test_name_is_preserved_on_validation_error_and_escaped_in_greeting(self):
        visitor = app.test_client()
        with visitor.session_transaction() as sess:
            sess['csrf_token'] = 'test-token'
        data = {'csrf_token': 'test-token', 'name': '<Student>', 'username': 'newstudent',
                'password': 'short', 'confirm_password': 'short'}
        failed = visitor.post('/student/signup', data=data)
        self.assertIn(b'value="&lt;Student&gt;"', failed.data)
        data.update(password='A-good-password1', confirm_password='A-good-password1')
        self.assertEqual(visitor.post('/student/signup', data=data).status_code, 302)
        self.assertEqual(visitor.post('/student/login', data={'csrf_token': 'test-token', 'username': 'newstudent', 'password': 'A-good-password1'}).status_code, 302)
        page = visitor.get('/').data
        self.assertIn(b'Hi, &lt;Student&gt;!', page)
        self.assertNotIn(b'Hi, <Student>!', page)

    def test_password_controls_on_every_password_form(self):
        for path, count in [('/student/signup', 2), ('/student/login', 1), ('/admin/login', 1)]:
            with self.subTest(path=path):
                page = self.client.get(path).data
                self.assertEqual(page.count(b'class="password-toggle"'), count)
                self.assertEqual(page.count(b'aria-pressed="false" hidden'), count)

    def test_student_login_and_signup_have_limits(self):
        app.config.update(STUDENT_LOGIN_FAILURE_LIMIT=2, STUDENT_SIGNUP_LIMIT=2)
        visitor = app.test_client()
        with visitor.session_transaction() as sess:
            sess['csrf_token'] = 'test-token'
        login = {'username': 'existing_student', 'password': 'wrong', 'csrf_token': 'test-token'}
        for _ in range(2):
            self.assertEqual(visitor.post('/student/login', data=login).status_code, 401)
        self.assertEqual(visitor.post('/student/login', data=login).status_code, 429)
        signup = {'username': '!', 'password': 'A-good-password1', 'confirm_password': 'A-good-password1', 'csrf_token': 'test-token'}
        for _ in range(2):
            self.assertEqual(visitor.post('/student/signup', data=signup).status_code, 400)
        self.assertEqual(visitor.post('/student/signup', data=signup).status_code, 429)
        self.assertEqual(visitor.post('/student/logout', data={}).status_code, 400)

    def test_student_login_default_and_remembered_session_expiry(self):
        for remember, seconds in [(False, 7200), (True, 60 * 86400)]:
            with self.subTest(remember=remember):
                visitor = app.test_client()
                with visitor.session_transaction() as sess:
                    sess['csrf_token'] = 'test-token'
                data = {'csrf_token': 'test-token', 'username': 'existing_student', 'password': 'student-password-123'}
                if remember:
                    data['remember'] = '1'
                clock = int(time.time())
                with patch('app.time', MagicMock(time=lambda: clock)):
                    response = visitor.post('/student/login', data=data)
                    self.assertEqual(response.status_code, 302)
                    cookie = visitor.get_cookie(app.config['SESSION_COOKIE_NAME'])
                    self.assertTrue(cookie.http_only)
                    self.assertEqual(cookie.expires is not None, remember)
                    with visitor.session_transaction() as sess:
                        token = sess['student_session_id']
                        self.assertEqual(sess.permanent, remember)
                    with get_engine().connect() as connection:
                        expiry = connection.execute(select(student_sessions.c.expires_at).where(student_sessions.c.id == token)).scalar_one()
                    self.assertEqual(expiry, clock + seconds)
                with patch('app.time', MagicMock(time=lambda: clock + seconds - 1)):
                    self.assertEqual(visitor.get('/report').status_code, 200)
                with patch('app.time', MagicMock(time=lambda: clock + seconds)):
                    self.assertEqual(visitor.get('/report').status_code, 302)

    def test_remembered_student_session_survives_admin_signin_and_logout(self):
        visitor = app.test_client()
        with visitor.session_transaction() as sess: sess['csrf_token'] = 'test-token'
        self.assertEqual(visitor.post('/student/login', data={'csrf_token': 'test-token', 'username': 'existing_student', 'password': 'student-password-123', 'remember': '1'}).status_code, 302)
        with visitor.session_transaction() as sess:
            token = sess['student_session_id']
            self.assertTrue(sess.permanent)
            sess['csrf_token'] = 'test-token'
        self.assertEqual(visitor.post('/admin/login', data={'csrf_token': 'test-token', 'username': 'admin', 'password': 'example-password'}).status_code, 302)
        with visitor.session_transaction() as sess:
            self.assertTrue(sess.permanent)
            self.assertEqual(sess['student_session_id'], token)
            sess['csrf_token'] = 'test-token'
        self.assertEqual(visitor.post('/admin/logout', data={'csrf_token': 'test-token'}).status_code, 302)
        with visitor.session_transaction() as sess:
            self.assertTrue(sess.permanent)
            self.assertEqual(sess['student_session_id'], token)
            sess['csrf_token'] = 'test-token'
        old_cookie = visitor.get_cookie(app.config['SESSION_COOKIE_NAME']).value
        self.assertEqual(visitor.post('/student/logout', data={'csrf_token': 'test-token'}).status_code, 302)
        with get_engine().connect() as connection:
            self.assertIsNone(connection.execute(select(student_sessions.c.id).where(student_sessions.c.id == token)).scalar_one_or_none())
        visitor.set_cookie(app.config['SESSION_COOKIE_NAME'], old_cookie)
        self.assertEqual(visitor.get('/report').status_code, 302)

    def test_remember_checkbox_retained_after_bad_login(self):
        page = self.client.get('/student/login').data
        self.assertIn(b'Remember me for 60 days', page)
        self.assertNotIn(b'value="1" checked', page)
        with self.client.session_transaction() as sess: sess['csrf_token'] = 'test-token'
        response = self.client.post('/student/login', data={'csrf_token': 'test-token', 'username': 'existing_student', 'password': 'wrong', 'remember': '1'})
        self.assertEqual(response.status_code, 401)
        self.assertIn(b'value="1" checked', response.data)

    def test_expired_student_session_cannot_report(self):
        from sqlalchemy import update
        with get_engine().begin() as connection:
            connection.execute(update(student_sessions).where(student_sessions.c.id == 'fixture-session').values(expires_at=int(time.time()) - 1))
        self.assertEqual(self.client.get('/report').status_code, 302)
        self.assertEqual(self.client.get('/alerts').status_code, 200)

    def test_admin_and_student_sign_out_are_independent(self):
        self.login()
        self.assertEqual(self.client.get('/admin').status_code, 200)
        self.assertEqual(self.client.get('/report').status_code, 200)
        self.post_form('/admin/logout', {})
        self.assertEqual(self.client.get('/admin').status_code, 302)
        self.assertEqual(self.client.get('/report').status_code, 200)
        self.login()
        self.post_form('/student/logout', {})
        self.assertEqual(self.client.get('/report').status_code, 302)
        self.assertEqual(self.client.get('/admin').status_code, 200)

    def test_non_ascii_csrf_token_is_rejected(self):
        with self.client.session_transaction() as sess:
            sess['csrf_token'] = 'test-token'
        response = self.client.post('/report', data={'source': 'SMS', 'message': 'hello', 'csrf_token': 'é'})
        self.assertEqual(response.status_code, 400)
        with get_engine().connect() as connection:
            self.assertEqual(connection.execute(select(reports)).all(), [])

    def test_init_db_preserves_legacy_login_attempts_table(self):
        self.assertNotIn('login_attempts', metadata.tables)
        with get_engine().begin() as connection:
            connection.execute(text('CREATE TABLE login_attempts (bucket INTEGER PRIMARY KEY, count INTEGER NOT NULL)'))
            connection.execute(text('INSERT INTO login_attempts (bucket, count) VALUES (1, 7)'))
        init_db()
        with get_engine().connect() as connection:
            self.assertEqual(connection.execute(text('SELECT count FROM login_attempts WHERE bucket = 1')).scalar_one(), 7)

    # Admin review controls what becomes a public alert.
    def test_review_publish_and_unpublish(self):
        self.submit('Private original message')
        self.assertNotIn(b'Private original message', self.client.get('/alerts').data)
        self.assertNotIn(b'SCAM WARNING', self.client.get('/alerts').data)
        self.login()
        report_id = self.report_id()
        self.post_form(f'/admin/report/{report_id}', {'status': 'fraudulent', 'alert_text': 'Watch out for fake scholarship fees.', 'public_title': 'Scholarship scam'})
        alerts = self.client.get('/alerts').data
        self.assertIn(b'Watch out for fake scholarship fees.', alerts)
        self.assertIn(b'SCAM WARNING', alerts)
        self.assertNotIn(b'Private original message', alerts)
        self.post_form(f'/admin/report/{report_id}', {'status': 'genuine', 'alert_text': 'old warning'})
        self.assertNotIn(b'Watch out for fake scholarship fees.', self.client.get('/alerts').data)

    def test_warning_required_and_missing_report(self):
        self.submit()
        self.login()
        report_id = self.report_id()
        self.post_form(f'/admin/report/{report_id}', {'status': 'fraudulent', 'alert_text': ''})
        with get_engine().connect() as connection:
            self.assertEqual(connection.execute(select(reports.c.status)).scalar_one(), 'pending')
        self.assertEqual(self.post_form('/admin/report/99999', {'status': 'genuine'}).status_code, 404)

    def test_untrusted_html_is_escaped(self):
        self.submit('<script>alert(1)</script>')
        self.login()
        page = self.client.get('/admin').data
        self.assertNotIn(b'<script>alert(1)</script>', page)
        self.assertIn(b'&lt;script&gt;', page)
        self.post_form(f'/admin/report/{self.report_id()}', {'status': 'fraudulent', 'alert_text': '<script>alert(1)</script>', 'public_title': 'Warning'})
        alerts = self.client.get('/alerts').data
        self.assertNotIn(b'<script>alert(1)</script>', alerts)
        self.assertIn(b'&lt;script&gt;', alerts)

    def test_detailed_alert_keeps_reports_private_and_links_as_text(self):
        self.submit('private reporter and secret')
        self.login()
        report_id = self.report_id()
        form = {'status': 'fraudulent', 'alert_text': 'Beware of fake fees.',
                'public_title': 'Fake fee alert', 'public_channel': 'SMS',
                'public_claimed_sender': 'College office', 'public_sender': '+1 555 0100',
                'public_message': 'Pay at https://scam.invalid/pay <script>bad()</script>',
                'public_warning_signs': 'Urgency\nUnexpected fee', 'public_advice': 'Contact your college directly.',
                'public_source_note': 'External example, not a confirmed local incident.'}
        self.assertEqual(self.post_form(f'/admin/report/{report_id}', form).status_code, 200)
        response = self.client.get(f'/alerts/{report_id}')
        self.assertEqual(response.status_code, 200)
        page = response.data
        self.assertIn(b'Fake fee alert', page)
        self.assertIn(b'+1 555 0100', page)
        self.assertIn(b'https://scam.invalid/pay', page)
        self.assertNotIn(b'href="https://scam.invalid/pay"', page)
        self.assertNotIn(b'<script>bad()</script>', page)
        self.assertIn(b'&lt;script&gt;bad()', page)
        self.assertNotIn(b'private reporter and secret', page)
        self.post_form(f'/admin/report/{report_id}', {'status': 'pending'})
        self.assertEqual(self.client.get(f'/alerts/{report_id}').status_code, 404)

    def test_legacy_alert_hidden_without_deleting_report(self):
        with get_engine().begin() as connection:
            report_id = connection.execute(insert(reports).values(source='SMS', message='Original private report',
                suspicious_link='', details='', status='fraudulent', alert_text='Old short alert', created_at='2026-01-01')).inserted_primary_key[0]
        self.assertNotIn(b'Old short alert', self.client.get('/alerts').data)
        self.assertNotIn(b'Old short alert', self.client.get('/').data)
        self.assertEqual(self.client.get(f'/alerts/{report_id}').status_code, 404)
        with get_engine().connect() as connection:
            self.assertEqual(connection.execute(select(reports.c.message).where(reports.c.id == report_id)).scalar_one(), 'Original private report')
        self.login()
        dashboard = self.client.get('/admin').data
        self.assertIn(b'Original private report', dashboard)
        self.assertNotIn(b'name="public_message" maxlength="5000">Original private report', dashboard)

    def test_detailed_alert_requires_title_and_enforces_lengths(self):
        self.submit()
        self.login()
        report_id = self.report_id()
        self.post_form(f'/admin/report/{report_id}', {'status': 'fraudulent', 'alert_text': 'Warning'})
        with get_engine().connect() as connection:
            self.assertEqual(connection.execute(select(reports.c.status)).scalar_one(), 'pending')
        result = self.post_form(f'/admin/report/{report_id}', {'status': 'fraudulent', 'alert_text': 'Warning', 'public_title': 'x' * 201})
        self.assertEqual(result.status_code, 400)

    def test_jwt_cookie_and_logout_revocation(self):
        self.assertIn(b'Incorrect username or password', self.post_form('/admin/login', {'username': 'admin', 'password': 'wrong-password'}).data)
        self.login()
        cookie = self.client.get_cookie('admin_token')
        self.assertIsNotNone(cookie)
        self.assertTrue(cookie.http_only)
        self.assertEqual(self.client.get('/admin').status_code, 200)
        old_token = cookie.value
        self.post_form('/admin/logout', {})
        self.client.set_cookie('admin_token', old_token)
        self.assertEqual(self.client.get('/admin').status_code, 302)

    def test_invalid_jwt_rejected(self):
        self.client.set_cookie('admin_token', 'invalid.jwt.token')
        self.assertEqual(self.client.get('/admin').status_code, 302)

    def test_cache_disabled(self):
        self.assertIn('no-store', self.client.get('/').headers['Cache-Control'])

    # Limits are checked per visitor or account, never as one shared bucket.
    def test_failed_logins_are_limited_per_visitor(self):
        app.config['LOGIN_FAILURE_LIMIT'] = 2
        clock = (int(time.time()) // 900 + 1) * 900 + 100
        with self.client.session_transaction() as sess:
            sess['csrf_token'] = 'test-token'
        def login_from(ip, password):
            return self.client.post('/admin/login', data={'csrf_token': 'test-token', 'username': 'admin', 'password': password}, environ_overrides={'REMOTE_ADDR': ip})
        with patch('app.time.time', return_value=clock):
            self.assertEqual(login_from('192.0.2.10', 'wrong').status_code, 200)
            self.assertEqual(login_from('192.0.2.10', 'wrong').status_code, 200)
            blocked = login_from('192.0.2.10', 'example-password')
            self.assertEqual(blocked.status_code, 429)
            self.assertIn('Retry-After', blocked.headers)
            self.assertEqual(login_from('192.0.2.11', 'example-password').status_code, 302)
        with get_engine().connect() as connection:
            rows = connection.execute(select(login_rate_limits)).mappings().all()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['count'], 2)
            self.assertNotIn('192.0.2.10', str(rows))
        with patch('app.time.time', return_value=clock + 900):
            with self.client.session_transaction() as sess:
                sess['csrf_token'] = 'test-token'
            self.assertEqual(login_from('192.0.2.10', 'example-password').status_code, 302)

    def test_report_limit_keeps_all_fields_and_is_per_visitor(self):
        app.config['STUDENT_REPORT_SHORT_LIMIT'] = 20
        clock = (int(time.time()) // 900 + 1) * 900 + 100
        with self.client.session_transaction() as sess:
            sess['csrf_token'] = 'test-token'
        data = {'csrf_token': 'test-token', 'source': 'SMS', 'message': 'My typed message',
                'suspicious_link': 'example.invalid', 'details': 'Keep my details'}
        with patch('app.time.time', return_value=clock):
            for _ in range(5):
                self.assertEqual(self.client.post('/report', data=data, environ_overrides={'REMOTE_ADDR': '192.0.2.20'}).status_code, 302)
            response = self.client.post('/report', data=data, environ_overrides={'REMOTE_ADDR': '192.0.2.20'})
            self.assertEqual(response.status_code, 429)
            self.assertIn(b'My typed message', response.data)
            self.assertIn(b'example.invalid', response.data)
            self.assertIn(b'Keep my details', response.data)
            self.assertIn(b'value="SMS" checked', response.data)
            self.assertIn('Retry-After', response.headers)
            self.assertEqual(self.client.post('/report', data=data, environ_overrides={'REMOTE_ADDR': '192.0.2.21'}).status_code, 302)
        with get_engine().connect() as connection:
            self.assertEqual(len(connection.execute(select(reports)).all()), 6)
            self.assertNotIn('192.0.2.20', str(connection.execute(select(report_rate_limits)).all()))

    def test_account_limits_follow_student_across_ips_and_preserve_text(self):
        clock = int(time.time()) // 86400 * 86400 + 1000
        with self.client.session_transaction() as sess:
            sess['csrf_token'] = 'test-token'
        data = {'csrf_token': 'test-token', 'source': 'SMS', 'message': 'Typed text',
                'suspicious_link': 'example.invalid', 'details': 'More details'}
        with get_engine().begin() as connection:
            other = connection.execute(insert(students).values(username='other', password_hash='unused')).inserted_primary_key[0]
            connection.execute(insert(student_sessions).values(id='other-session', student_id=other, expires_at=int(time.time()) + 7200))
        visitor = app.test_client()
        with visitor.session_transaction() as sess:
            sess['student_session_id'] = 'other-session'
            sess['csrf_token'] = 'test-token'
        with patch('app.time', MagicMock(time=lambda: clock)):
            for i in range(5):
                self.assertEqual(self.client.post('/report', data=data, environ_overrides={'REMOTE_ADDR': f'192.0.2.{i+1}'}).status_code, 302)
            blocked = self.client.post('/report', data=data, environ_overrides={'REMOTE_ADDR': '192.0.2.70'})
            self.assertEqual(blocked.status_code, 429)
            for text_value in [b'Typed text', b'example.invalid', b'More details', b'value="SMS" checked']:
                self.assertIn(text_value, blocked.data)
            self.assertEqual(blocked.headers['Retry-After'], str(900 - clock % 900))
            self.assertEqual(visitor.post('/report', data=data, environ_overrides={'REMOTE_ADDR': '192.0.2.71'}).status_code, 302)
        with patch('app.time', MagicMock(time=lambda: clock + 900)):
            self.assertEqual(self.client.post('/report', data=data, environ_overrides={'REMOTE_ADDR': '192.0.2.70'}).status_code, 302)

    def test_daily_account_limit_and_fixed_utc_reset(self):
        clock = int(time.time()) // 86400 * 86400 + 1000
        with self.client.session_transaction() as sess: sess['csrf_token'] = 'test-token'
        data = {'csrf_token': 'test-token', 'source': 'SMS', 'message': 'Example'}
        for batch in range(4):
            with patch('app.time', MagicMock(time=lambda: clock + batch * 900)):
                for i in range(5):
                    self.assertEqual(self.client.post('/report', data=data, environ_overrides={'REMOTE_ADDR': f'198.51.100.{i+1}'}).status_code, 302)
        with patch('app.time', MagicMock(time=lambda: clock + 3600)):
            result = self.client.post('/report', data=data, environ_overrides={'REMOTE_ADDR': '198.51.100.44'})
            self.assertEqual(result.status_code, 429)
            self.assertIn(b'Example', result.data)
            self.assertEqual(result.headers['Retry-After'], str(86400 - (clock + 3600) % 86400))
        with get_engine().connect() as connection:
            self.assertEqual(len(connection.execute(select(reports)).all()), 20)
            daily = connection.execute(select(student_report_rate_limits.c.count).where(student_report_rate_limits.c.window_seconds == 86400)).scalar_one()
            self.assertEqual(daily, 20)
        # Keep the fixture session valid while advancing to the next UTC day.
        with get_engine().begin() as connection:
            from sqlalchemy import update
            connection.execute(update(student_sessions).where(student_sessions.c.id == 'fixture-session').values(expires_at=clock + 172800))
        with patch('app.time', MagicMock(time=lambda: clock // 86400 * 86400 + 86401)):
            self.assertEqual(self.client.post('/report', data=data, environ_overrides={'REMOTE_ADDR': '198.51.100.44'}).status_code, 302)

    def test_account_limit_is_atomic_for_concurrent_requests(self):
        with get_engine().connect() as connection:
            student_id = connection.execute(select(students.c.id)).scalar_one()
        def submit(_):
            try:
                save_student_report(student_id, 'SMS', 'Example', '', '')
                return True
            except StudentReportLimitReached:
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(submit, range(20)))
        self.assertEqual(sum(outcomes), 5)
        with get_engine().connect() as connection:
            self.assertEqual(len(connection.execute(select(reports)).all()), 5)
            self.assertEqual(sorted(row.count for row in connection.execute(select(student_report_rate_limits))), [5, 5])

    # Production verification must fail safely if Turnstile is unavailable.
    def test_turnstile_fails_closed_in_production_and_allows_local_opt_out(self):
        app.config.update(STUDENT_SIGNUP_LIMIT=20, TURNSTILE_REQUIRED=False)
        visitor = app.test_client()
        with visitor.session_transaction() as sess: sess['csrf_token'] = 'test-token'
        data = {'csrf_token': 'test-token', 'name': 'New Student', 'username': 'newstudent',
                'password': 'Abcdefg1', 'confirm_password': 'Abcdefg1'}
        with patch('app.production', True):
            page = visitor.get('/student/signup')
            self.assertIn(b'Verification is temporarily unavailable', page.data)
            response = visitor.post('/student/signup', data=data)
            self.assertEqual(response.status_code, 400)
            self.assertIn(b'value="New Student"', response.data)
            self.assertIn(b'value="newstudent"', response.data)
            with get_engine().connect() as connection:
                self.assertEqual(len(connection.execute(select(students)).all()), 1)
        self.assertEqual(visitor.post('/student/signup', data=data).status_code, 302)

    def test_turnstile_verification_and_hostname(self):
        app.config.update(STUDENT_SIGNUP_LIMIT=20, TURNSTILE_REQUIRED=True,
                          TURNSTILE_SITE_KEY='example-site-key', TURNSTILE_SECRET_KEY='example-secret',
                          TURNSTILE_EXPECTED_HOSTNAME='project-mcy66.vercel.app')
        visitor = app.test_client()
        with visitor.session_transaction() as sess: sess['csrf_token'] = 'test-token'
        data = {'csrf_token': 'test-token', 'name': 'New Student', 'username': 'newstudent',
                'password': 'Abcdefg1', 'confirm_password': 'Abcdefg1', 'cf-turnstile-response': 'token'}
        self.assertIn(b'class="cf-turnstile"', visitor.get('/student/signup').data)
        for body in [b'{"success": false}', b'{"success": true, "hostname":"other.example"}', b'not-json']:
            response = MagicMock(); response.__enter__.return_value.read.return_value = body
            with patch('app.urlrequest.urlopen', return_value=response):
                self.assertEqual(visitor.post('/student/signup', data=data).status_code, 400)
        with patch('app.urlrequest.urlopen', side_effect=TimeoutError()):
            self.assertEqual(visitor.post('/student/signup', data=data).status_code, 400)
        response = MagicMock(); response.__enter__.return_value.read.return_value = b'{"success": true, "hostname":"project-mcy66.vercel.app"}'
        with patch('app.urlrequest.urlopen', return_value=response) as mocked:
            self.assertEqual(visitor.post('/student/signup', data=data).status_code, 302)
            self.assertEqual(mocked.call_args.kwargs['timeout'], 5)
        self.assertFalse(verify_turnstile(''))
        self.assertFalse(verify_turnstile('x' * 2049))

    def test_forwarded_header_is_only_used_on_vercel(self):
        from app import visitor_hash
        environ = {'REMOTE_ADDR': '192.0.2.5', 'HTTP_X_VERCEL_FORWARDED_FOR': '198.51.100.7'}
        with patch.dict(os.environ, {'VERCEL': '0'}):
            with app.test_request_context('/', environ_overrides=environ): local = visitor_hash()
            with app.test_request_context('/', environ_overrides={'REMOTE_ADDR': '192.0.2.5', 'HTTP_X_VERCEL_FORWARDED_FOR': '203.0.113.8'}): self.assertEqual(local, visitor_hash())
        with patch.dict(os.environ, {'VERCEL': '1'}):
            with app.test_request_context('/', environ_overrides=environ): forwarded = visitor_hash()
            with app.test_request_context('/', environ_overrides={'REMOTE_ADDR': '198.51.100.7'}): self.assertEqual(forwarded, visitor_hash())
            with app.test_request_context('/', environ_overrides={'REMOTE_ADDR': '192.0.2.5', 'HTTP_X_VERCEL_FORWARDED_FOR': 'bad, spoof'}): self.assertEqual(local, visitor_hash())

    def test_old_rate_limit_rows_are_deleted_without_touching_reports(self):
        with get_engine().begin() as connection:
            connection.execute(insert(reports).values(source='SMS', message='Preserve this report', suspicious_link='', details='', status='pending', alert_text='', created_at='2026-01-01'))
        init_db()  # Re-running the deployment build must not erase existing reports.
        with app.test_request_context('/', environ_overrides={'REMOTE_ADDR': '192.0.2.30'}):
            with patch('app.time.time', return_value=900):
                rate_count(login_rate_limits, 900, increment=True)
                rate_count(report_rate_limits, 900, increment=True)
            with patch('app.time.time', return_value=1800):
                rate_count(login_rate_limits, 900, increment=True)
                rate_count(report_rate_limits, 900, increment=True)
        with get_engine().connect() as connection:
            for table in (login_rate_limits, report_rate_limits):
                self.assertEqual([row.bucket for row in connection.execute(select(table))], [2])
            self.assertEqual(connection.execute(select(reports.c.message)).scalar_one(), 'Preserve this report')

    def test_dashboard_paginates_and_preserves_filter(self):
        with get_engine().begin() as connection:
            connection.execute(insert(reports), [dict(source='SMS', message=f'Message {i}', suspicious_link='', details='', status='pending' if i < 25 else 'genuine', alert_text='', created_at='2026-01-01') for i in range(45)])
        self.login()
        first = self.client.get('/admin?status=pending').data
        self.assertEqual(first.count(b'class="review-card"'), 20)
        self.assertIn(b'<strong>25</strong><span>Pending</span>', first)
        self.assertIn(b'<strong>20</strong><span>Genuine</span>', first)
        self.assertIn(b'<strong>0</strong><span>Fraudulent</span>', first)
        self.assertIn(b'Page 1 of 2', first)
        self.assertIn(b'status=pending&amp;page=2', first)
        second = self.client.get('/admin?status=pending&page=2').data
        self.assertEqual(second.count(b'class="review-card"'), 5)
        self.assertIn(b'Page 2 of 2', second)
        self.assertIn(b'name="filter" value="pending"', second)
        self.assertIn(b'name="page" value="2"', second)
        self.assertIn(b'Page 3 of 3', self.client.get('/admin?page=999').data)
        self.assertIn(b'Page 1 of 3', self.client.get('/admin?page=bad').data)
        self.assertEqual(self.client.get('/admin?status=genuine').data.count(b'class="review-card"'), 20)
        result = self.post_form('/admin/report/1', {'status': 'pending', 'filter': 'pending', 'page': '2'})
        self.assertIn(b'status=pending', result.request.query_string)
        self.assertIn(b'page=2', result.request.query_string)

    def test_report_rejects_missing_csrf_even_when_limited(self):
        app.config['REPORT_POST_LIMIT'] = 0
        self.assertEqual(self.client.post('/report', data={'message': 'hello'}).status_code, 400)

    def test_report_counter_does_not_lose_concurrent_increments(self):
        def record(_):
            with app.test_request_context('/', environ_overrides={'REMOTE_ADDR': '192.0.2.88'}):
                return rate_count(report_rate_limits, 900, increment=True)
        with ThreadPoolExecutor(max_workers=8) as pool:
            counts = list(pool.map(record, range(20)))
        self.assertEqual(sorted(counts), list(range(1, 21)))

    def test_admin_creation_and_password_reset(self):
        result = app.test_cli_runner().invoke(args=['create-admin'], input='teacher\npassword-is-12-plus\n')
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn('Admin account saved', result.output)
        self.assertEqual(self.post_form('/admin/login', {'username': 'teacher', 'password': 'password-is-12-plus'}).status_code, 200)
        self.assertEqual(self.client.get('/admin').status_code, 200)
        reset = app.test_cli_runner().invoke(args=['create-admin'], input='teacher\nanother-strong-pass\n')
        self.assertEqual(reset.exit_code, 0, reset.output)
        self.assertEqual(self.client.get('/admin').status_code, 302)


if __name__ == '__main__':
    unittest.main()
