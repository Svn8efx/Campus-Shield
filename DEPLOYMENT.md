# Deployment notes

CampusShield is a Flask application. The current live version runs directly on Vercel with an external Filess MySQL database. The local SQLite database is for development; it is separate from the hosted database.

The Vercel project is connected to GitHub, so pushes to its production branch trigger deployments. Check deployment status in Vercel after pushing. Check the selected hosting and database plans and their usage limits before deploying; this project does not require a paid plan for local use.

## Configuration

Set these environment variables in the hosting project, including the build environment. Keep secrets private:

- `APP_ENV=production`
- `DATABASE_URL`: the private MySQL connection string, using the form `mysql+pymysql://USER:PASSWORD@HOST:PORT/DATABASE?charset=utf8mb4`. Percent-encode special characters in the username or password.
- `SECRET_KEY`: a random signing secret of at least 32 characters.
- `JWT_SECRET_KEY`: a different random signing secret of at least 32 characters.
- `TURNSTILE_SITE_KEY`: the public site key for a Turnstile widget on `project-mcy66.vercel.app`.
- `TURNSTILE_SECRET_KEY`: the corresponding private secret; store as a Vercel Secret (formerly Sensitive). Never commit or share it.

Keep actual credentials and signing keys out of Git. The database must permit connections from the host and its user must be allowed to create the application's tables. The app configures TLS certificate verification for MySQL using certifi. Confirm the connection settings and network access required by your database provider.

## Vercel

Deploy the repository root as a Python application. `pyproject.toml` declares the dependencies and a build command that initialises missing tables, so the database environment variables need to be available during the build. The app uses the external database for persistent data; do not rely on a local SQLite file in the serverless environment.

The files in `public/static/` are the single source of static assets for Flask and Vercel, served under `/static/`. After deploying, test the home page, favicon, report submission, admin sign-in, review, public alerts and logout with invented sample data.

The build runs `init-db`, which creates missing tables without deleting existing tables or reports. Student accounts use `students`, `student_profiles`, `student_sessions`, `student_login_rate_limits`, `student_signup_rate_limits` and the new `student_report_rate_limits` table. The new profiles table stores names for newly registered students; older accounts continue working and display their username. Existing admin and report data remain in their existing tables. The previous global `login_attempts` table, if present, is not used or dropped. The database user needs permission to create tables and indexes, including the new profiles table, during the build.

## Request limits and IP addresses

In `app.py`, `LOGIN_FAILURE_LIMIT` and `LOGIN_WINDOW_SECONDS` default to 30 failed logins per 900 seconds, while `REPORT_POST_LIMIT` and `REPORT_WINDOW_SECONDS` default to 5 report POSTs per 900 seconds. Change these `app.config` defaults and redeploy if your campus needs different values. A fixed window can allow bursts across its boundary. Visitors on the same Wi-Fi share an IP limit.

Student accounts use separate per-visitor counters: `STUDENT_LOGIN_FAILURE_LIMIT` defaults to 10 failed attempts and `STUDENT_SIGNUP_LIMIT` defaults to 5 sign-up POSTs per `STUDENT_AUTH_WINDOW_SECONDS` (900 seconds). Accounts use a name, username and password and are not college-verified. There is no self-service password reset. The browser holds a signed, HttpOnly session cookie and the student session is checked in the database. Sign-in expires after two hours by default; if “Remember me” is selected, the cookie and database session can last up to 60 days from sign-in. Signing out revokes that session. Students should avoid selecting it on shared devices.

The counters use an HMAC of the visitor IP with the existing `SECRET_KEY`; the new tables do not store raw IP addresses. Keep that key stable across instances. Rotating it starts new counter identities. Expired counter rows are deleted on later requests. On Vercel, where the platform overwrites `X-Vercel-Forwarded-For`, the app uses that header only when the server-side `VERCEL` environment marker equals `1`. Elsewhere it ignores forwarded IP headers and uses the direct connection address. A missing or invalid Vercel address falls back to the connection address, which can cause visitors to share a bucket. Do not run this configuration behind an untrusted direct-to-app proxy.

The limit is a basic safeguard, not a distributed-attack defence. Several simultaneous login attempts can pass the check before their failures have been recorded. The report counter uses an atomic database upsert; request limits depend on the shared database being available.

## Turnstile and account report limits

Create a free Cloudflare Turnstile widget for `project-mcy66.vercel.app`, then add its site key and secret to the existing Vercel project for Production before deploying this code. Mark the secret as a Vercel Secret. Environment changes affect new deployments, so check the next deployment. The server validates the token and production hostname with Cloudflare; the secret never belongs in the browser or repository. A missing key, failed verification, timeout or hostname mismatch prevents sign-up. The form keeps the name and username so the user can retry. Existing sign-in and public alerts remain available.

Turnstile is mandatory when `APP_ENV=production` or `VERCEL_ENV=production`, even if the local opt-out is set. Local development and tests default to off; optionally set `TURNSTILE_ENABLED=1` with Cloudflare's test keys in a non-production environment. Do not use test keys in production. Test verification failure, expiry, missing keys and network errors before deployment. Sign-up needs JavaScript and access to Cloudflare.

Account quotas count accepted report submissions: 5 in a fixed 900-second window and 20 in a fixed 86,400-second UTC day, separately from the IP limit. Configure `STUDENT_REPORT_SHORT_LIMIT`, `STUDENT_REPORT_SHORT_WINDOW_SECONDS`, `STUDENT_REPORT_DAILY_LIMIT` and `STUDENT_REPORT_DAILY_WINDOW_SECONDS` in `app.py`. The new table stores student ID, window and count; old counter rows are removed on later submissions. Both increments and the report insert share a transaction; blocked submissions are rolled back and return 429 with the user's typed text. IP limits still apply to report POSTs, including invalid submissions. Fixed windows can permit bursts near boundaries. These safeguards make abuse harder but do not prevent people from creating multiple accounts.

## Admin setup

From a trusted terminal that can reach the same database, install the dependencies, set `DATABASE_URL` privately and run:

```bash
python -m flask --app app create-admin
```

Choose a username and password when prompted. Password characters are intentionally hidden while typing. Running this command for an existing username resets its password and revokes its existing sessions. The local SQLite account and the hosted MySQL account are separate.

## Before real use

This is a student prototype. Use invented messages for demonstrations. Arrange a security and privacy review, retention policy, access control review, backups, institutional permission and abuse protection before collecting real reports.

## Detailed alert rollout

The build must run `flask init-db` with access to the production database and permission to create the new `alert_details` table. No existing report or account is deleted. Previously published short-only alerts will be hidden until an admin adds a public title and saves each one in the new format. Source and suspicious links are plain text. Review every field for reporter privacy and identify external or illustrative cases accurately. Test publication and unpublication with fictional data before using real reports.
