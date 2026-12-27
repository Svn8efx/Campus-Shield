# Hosting guide: SQL, Render and Vercel

The files prepare the app for deployment; they do not constitute a completed deployment. Never put credentials, database URLs, passwords, signing keys or real student reports in Git or chat.

## Local development

The app uses SQLite automatically. Follow README.md. The stored reports and accounts belong to that local database and are not automatically copied to a hosted database.

## Persistent database for Render

For a durable hosted deployment, choose an external MySQL service and configure its network access, TLS requirements, credentials and database according to that provider. `DATABASE_URL` has this shape:

```
mysql+pymysql://USER:PASSWORD@HOST:PORT/DATABASE?charset=utf8mb4
```

Use your provider's required TLS settings and percent-encode reserved characters in credentials. Keep the actual URL private. The database and database user need permission to create the application's tables. Provider plans, availability and any charges must be checked when choosing a service. No database service has been selected or connected yet.

Render's free filesystem is temporary, so an ordinary local SQLite file on it is not durable. A persistent disk for SQLite is another possible arrangement on a supported paid service, but configure and test it explicitly before storing anything important.

## Create the admin account

From a secure terminal that can reach the same MySQL database, set `DATABASE_URL` privately, install the dependencies, then run:

```
python -m flask --app app create-admin
```

This creates the tables if needed and asks you to choose an admin username and password. The password is hidden as you type. Never send the database URI or admin password in chat. Using the same username again resets that account's password and revokes its existing sessions. Only create the admin on a trusted computer and connection.

## Render

The included `render.yaml` has the following settings:

- Build: `pip install -r requirements.txt`
- Start: `python -m flask --app app init-db && gunicorn --workers 2 --bind 0.0.0.0:$PORT app:app`
- `APP_ENV=production`
- `DATABASE_URL`: the private persistent MySQL connection URL.
- `SECRET_KEY` and `JWT_SECRET_KEY`: distinct random values, each at least 32 characters. Render's Blueprint requests generated values.

A Render web service needs a supported source such as a Git repository or a prebuilt container image. Deployment, environment variables, external database connectivity and login must all be tested in the actual account. Do not use an unprotected or temporary SQLite location for real data. Changing a signing key signs users out.

## Vercel

The Flask app serves both frontend and backend on Render. `vercel-edge` is a separate reverse-proxy template, not a React frontend. After the Render service has a URL, replace `https://REPLACE-WITH-YOUR-RENDER-SERVICE.onrender.com` inside `vercel-edge/vercel.json` with the actual Render HTTPS URL, keeping the `/:path*` path. Deploy the `vercel-edge` folder on Vercel. Verify the home page, favicon, form submission, admin login, warning publishing and logout through the Vercel URL. Responses use `Cache-Control: no-store, private`.

## Before real use

This is a student prototype. Use invented messages and do not collect real reports before a security and privacy review, retention policy, access control review, backup strategy, institutional permission and abuse protection are in place. The login attempt limit is a simple global fixed window and needs improvement for real campus use.
