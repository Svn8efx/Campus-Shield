"""Tests use a temporary real SQLite database, never the user's data."""
import os
import tempfile
import unittest
from pathlib import Path

_temp = tempfile.TemporaryDirectory()
os.environ['DATABASE_URL'] = 'sqlite:///' + (Path(_temp.name) / 'test.db').as_posix()
os.environ.pop('APP_ENV', None)
from sqlalchemy import insert, select
from werkzeug.security import generate_password_hash
from app import app, get_engine, init_db, metadata, admins, reports


class CampusReporterTest(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        metadata.drop_all(get_engine())
        init_db()
        with get_engine().begin() as connection:
            connection.execute(insert(admins).values(username='admin', password_hash=generate_password_hash('example-password')))
        self.client = app.test_client()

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

    def test_missing_csrf_and_report_validation(self):
        self.assertEqual(self.client.post('/report', data={'source': 'SMS', 'message': 'hello'}).status_code, 400)
        self.assertEqual(self.post_form('/report', {'source': 'SMS', 'message': ''}).status_code, 400)
        with get_engine().connect() as connection:
            self.assertEqual(connection.execute(select(reports)).all(), [])

    def test_review_publish_and_unpublish(self):
        self.submit('Private original message')
        self.assertNotIn(b'Private original message', self.client.get('/alerts').data)
        self.login()
        report_id = self.report_id()
        self.post_form(f'/admin/report/{report_id}', {'status': 'fraudulent', 'alert_text': 'Watch out for fake scholarship fees.'})
        alerts = self.client.get('/alerts').data
        self.assertIn(b'Watch out for fake scholarship fees.', alerts)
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
        self.post_form(f'/admin/report/{self.report_id()}', {'status': 'fraudulent', 'alert_text': '<script>alert(1)</script>'})
        alerts = self.client.get('/alerts').data
        self.assertNotIn(b'<script>alert(1)</script>', alerts)
        self.assertIn(b'&lt;script&gt;', alerts)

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
