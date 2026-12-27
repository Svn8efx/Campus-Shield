# Campus Phishing Reporter — Project Guide

## Problem
Students receive suspicious messages about scholarships, examinations, fees and internships. A central place to report and review them can help the college share warnings.

## Main workflow
1. A student submits a suspicious message and its source. Python validates the input and saves the report in the SQL database as `pending`.
2. The administrator signs in. A short-lived JWT is kept in an HttpOnly cookie. The SQL database stores a session record that can be revoked.
3. The administrator reviews the report and selects pending, genuine or fraudulent.
4. To publish a fraudulent alert, the administrator writes a separate public summary. The student's original report remains private to the administrator.
5. Changing the status to pending or genuine removes the public warning. Logging out revokes that admin session.

## Database tables
- `admins`: ID, username and hashed password.
- `reports`: ID, source, message, suspicious link, details, status, warning and dates.
- `auth_sessions`: random session ID, admin ID and expiry.
- `login_attempts`: basic shared fixed-window login counter.

SQLite is used locally. An external MySQL database can be configured using `DATABASE_URL` for hosting. Existing data is not automatically migrated between database versions.

## Technologies
HTML, CSS and JavaScript for the frontend; Python and Flask for the backend; SQLite or MySQL as the database; SQLAlchemy and PyMySQL for database access; PyJWT and Werkzeug password hashing for the admin login.

## Suggested demonstration
Submit an invented suspicious message, sign in, mark it fraudulent, write a public warning, show the alert, then change it to genuine and show the alert disappear. See README.md for test commands. Automated backend testing was performed with SQLite. MySQL and live deployment need separate testing. Do not claim interviews, live deployment, or real-user testing unless they actually occurred.
