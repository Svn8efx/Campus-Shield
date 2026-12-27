# Deployment notes

CampusShield is a Flask application. The current live version runs directly on Vercel with an external Filess MySQL database. The local SQLite database is for development; it is separate from the hosted database.

The existing deployment was uploaded directly and is not connected to GitHub for automatic updates. Pushing this repository alone does not update that deployment. Connect the repository in Vercel or upload a new deployment when you are ready. Check the selected hosting and database plans and their usage limits before deploying; this project does not require a paid plan for local use.

## Configuration

Set these as private environment variables in the hosting project, including the build environment:

- `APP_ENV=production`
- `DATABASE_URL`: the private MySQL connection string, using the form `mysql+pymysql://USER:PASSWORD@HOST:PORT/DATABASE?charset=utf8mb4`. Percent-encode special characters in the username or password.
- `SECRET_KEY`: a random signing secret of at least 32 characters.
- `JWT_SECRET_KEY`: a different random signing secret of at least 32 characters.

Keep actual credentials and signing keys out of Git. The database must permit connections from the host and its user must be allowed to create the application's tables. The app configures TLS certificate verification for MySQL using certifi. Confirm the connection settings and network access required by your database provider.

## Vercel

Deploy the repository root as a Python application. `pyproject.toml` declares the dependencies and a build command that initialises missing tables, so the database environment variables need to be available during the build. The app uses the external database for persistent data; do not rely on a local SQLite file in the serverless environment.

The files in `public/static/` are served as static assets by Vercel. Keep them identical to the matching files in `static/` when making changes. After deploying, test the home page, favicon, report submission, admin sign-in, review, public alerts and logout with invented sample data.

## Admin setup

From a trusted terminal that can reach the same database, install the dependencies, set `DATABASE_URL` privately and run:

```bash
python -m flask --app app create-admin
```

Choose a username and password when prompted. Password characters are intentionally hidden while typing. Running this command for an existing username resets its password and revokes its existing sessions. The local SQLite account and the hosted MySQL account are separate.

## Optional Render setup

`render.yaml` provides an alternative web-service configuration. It is not needed for the current Vercel deployment. If using it, provide a persistent external database and the private environment variables above; test the whole workflow in that environment. Review the provider's current pricing and free-plan limits before choosing a service.

## Before real use

This is a student prototype. Use invented messages for demonstrations. Arrange a security and privacy review, retention policy, access control review, backups, institutional permission and abuse protection before collecting real reports. The login attempt limit is a basic shared fixed window and needs improvement for real campus use.
