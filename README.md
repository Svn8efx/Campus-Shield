<div align="center">

<img src="docs/screenshots/banner.png" alt="A green shield and message in front of a college campus" width="100%">

# CampusShield

**A suspicious message can fool one student. One report can help warn the whole campus.**

[![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=flat-square&logo=html5&logoColor=white)](#-built-with)
[![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=flat-square&logo=css3&logoColor=white)](#-built-with)
[![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=flat-square&logo=javascript&logoColor=black)](#-built-with)
[![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)](#-built-with)
[![Flask](https://img.shields.io/badge/Flask-25483A?style=flat-square&logo=flask&logoColor=white)](#-built-with)
[![SQLite / MySQL](https://img.shields.io/badge/database-SQLite%20%2F%20MySQL-1572B6?style=flat-square)](#-built-with)
[![Tests](https://github.com/Svn8efx/Campus-Shield/actions/workflows/tests.yml/badge.svg)](https://github.com/Svn8efx/Campus-Shield/actions/workflows/tests.yml)

[**Visit CampusShield ↗**](https://project-mcy66.vercel.app/) · [How it works](#-how-does-it-work) · [Run it locally](#-run-it-on-your-computer)

</div>

---

## 👀 What is CampusShield?

A fake scholarship offer. An urgent fee request. A message claiming to have your exam results. Students receive messages like these, but figuring out where to report them isn't always obvious.

**CampusShield** is a student project that gives a college community one place to report suspicious messages, read warnings reviewed by an administrator, and learn the common signs of phishing.

Anyone can read verified alerts. To send a report, create a student account and sign in. An admin reviews each submission; the website **does not automatically decide** whether a message is a scam.

---

## ⚡ What can it do?

### For students

- **Create an account and sign in:** enter your name, username and password before submitting a report. Production sign-up includes a Cloudflare Turnstile check. Passwords are stored as server-side hashes. New student passwords need at least 8 characters, including an uppercase letter, a lowercase letter and a number; an eye icon shows or hides password fields.
- **Remember me:** choose to stay signed in on your device for up to 60 days; otherwise, student sign-in expires after 2 hours. Signing out revokes the session.
- **A personal greeting:** signed-in students see their name in the navigation. Older accounts without a saved name see their username instead.
- **Report a message:** choose where it came from and describe what looks suspicious.
- **Add context:** include a suspicious link as text and any useful details, if needed.
- **Read verified alerts:** open a warning to see the reported message, suspicious sender or link as plain text, warning signs, advice and source context. Admins write every public field separately; submitted reports are never published automatically.
- **Browse alerts 10 at a time:** use Next and Previous below the cards. Returning from an alert returns to the same page.
- **Visit the developer’s GitHub:** use the GitHub icon beside the CampusShield name in the header.
- **Learn the signs:** tap six interactive cards about pressure, unknown senders, links, OTPs and unusual fees. The page also links to Indian cybercrime reporting resources.
- **Animated guidance:** the home page automatically cycles through fictional scam examples with highlighted warning signs. The report page highlights simple keyword hints as you type. The hints are illustrative, not a verdict; an administrator reviews each report.
- **Use it on a phone:** a compact menu, responsive cards and touch-friendly controls make the site easier to navigate on smaller screens.

### For administrators

- **Sign in to the dashboard** using an admin account created by the project owner.
- **Review reports** and mark them as pending, fraudulent or genuine.
- **Write a separate public warning and details** for a fraudulent report. Include a title, channel, claimed sender, suspicious sender or link, message, warning signs, advice and source when appropriate. Review and remove reporter information; the original report is never automatically published.
- **Filter reports** by their review status.
- **See report totals and keyword hints:** dashboard counts come from saved reports. Highlighted words are suggestions, not an automated scam verdict.
- **Browse reports 20 at a time** while keeping the selected status filter.
- **Remove a warning from public view** by changing its report back to pending or genuine.

---

## 🔄 How does it work?

```mermaid
flowchart LR
    A["Student submits report"] --> B["Pending review"]
    B --> C["Admin checks report"]
    C --> D["Fraudulent"]
    C --> E["Genuine or pending"]
    D --> F["Admin publishes warning"]
```

1. A student creates an account, signs in, and submits a suspicious message and its source.
2. The report is stored in the database as **pending**.
3. An admin reviews the message and selects a status.
4. For a fraudulent report, the admin writes a separate warning for the alerts page.
5. Other students can read that warning and browse the awareness tips.

---

## 📸 Preview

The desktop screenshots below are captures of the live site. The alerts shown include examples based on publicly documented scams; they are not necessarily incidents at our campus. The older admin and phone previews use fictional local examples and may differ from the current design.

<div align="center">

<a href="docs/screenshots/landing-current.jpg"><img src="docs/screenshots/landing-current.jpg" alt="CampusShield home page" width="100%"></a>

*1. The home page: an animated message example, reporting links and the latest verified alerts.*

<br>

<a href="docs/screenshots/report-current.jpg"><img src="docs/screenshots/report-current.jpg" alt="CampusShield suspicious message reporting form" width="100%"></a>

*2. The report form and radar: signed-in students can describe a suspicious message.*

<br>

<a href="docs/screenshots/alerts-current.jpg"><img src="docs/screenshots/alerts-current.jpg" alt="CampusShield verified alerts page with an example warning" width="100%"></a>

*3. Verified alerts: administrator-written warnings appear with a red border and scam-warning badge.*

<br>

<a href="docs/screenshots/alert-detail-current.jpg"><img src="docs/screenshots/alert-detail-current.jpg" alt="CampusShield alert detail with warning signs, advice and source context" width="100%"></a>

*4. Alert details: read the message, warning signs, advice and source context.*

<br>

<a href="docs/screenshots/awareness-current.jpg"><img src="docs/screenshots/awareness-current.jpg" alt="CampusShield phishing awareness page" width="100%"></a>

*5. Stay informed: interactive safety cards and reporting resources.*

<br>

<a href="docs/screenshots/dashboard.png"><img src="docs/screenshots/dashboard.png" alt="CampusShield admin dashboard showing example reports" width="100%"></a>

*6. An earlier admin dashboard preview with fictional example reports. The current publishing form may look different.*

<br>

<a href="docs/screenshots/phone.png"><img src="docs/screenshots/phone.png" alt="Four phone-sized views of CampusShield: home, reporting, alerts and awareness" width="100%"></a>

*7. An earlier phone preview: home, reporting, alerts and awareness. Some details may have changed.*

</div>

---

## 🚀 Try the live site

Open [**CampusShield ↗**](https://project-mcy66.vercel.app/) on your phone or computer. You can browse the site without signing up; create a student account to submit a report.

**Please use an invented example when testing.** Don't send passwords, OTPs, bank details or someone else's private information through the form.

The admin dashboard is for the project owner. No live admin password is published in this repository.

---

## 🔗 Live links

| What | Link |
| --- | --- |
| **Live website** · Vercel | [Open CampusShield ↗](https://project-mcy66.vercel.app/) |
| **Report a message** | [Open the report form ↗](https://project-mcy66.vercel.app/report) |
| **Verified alerts** | [See campus alerts ↗](https://project-mcy66.vercel.app/alerts) |
| **Phishing awareness** | [Learn the signs ↗](https://project-mcy66.vercel.app/awareness) |
| **Student sign in** | [Sign in ↗](https://project-mcy66.vercel.app/student/login) |
| **Student sign up** | [Create an account ↗](https://project-mcy66.vercel.app/student/signup) |
| **Admin sign-in** | [Open admin login ↗](https://project-mcy66.vercel.app/admin/login) |
| **GitHub repository** | [Svn8efx/Campus-Shield ↗](https://github.com/Svn8efx/Campus-Shield) |

The Flask backend runs with the website on Vercel, and the live app uses Filess MySQL. There is no separate Render API or dedicated API health-check page in this project.

---

## 🛠️ Recent fixes and improvements

- **Fairer admin login limit:** failed attempts are limited per visitor instead of sharing one global counter. Successful sign-ins don't add to the failure count.
- **Report form protection:** the existing limit is 5 report POST requests per visitor in a 15-minute fixed window. Each account can also submit up to 5 accepted reports per 15 minutes and 20 per UTC day, even when its IP changes. A blocked form keeps its text.
- **Turnstile at sign-up:** a free Cloudflare challenge is verified on the server in production to make automated account creation harder. It cannot guarantee that all sign-ups are genuine.
- **Easier report review:** the dashboard loads 20 reports per page and keeps the selected status filter when moving between pages.
- **More private counters:** the database stores a keyed hash of the visitor's IP instead of the raw address, and expired counter rows are removed during later requests.
- **Small details:** the default browser tab title is CampusShield, and the existing CSRF protection remains in place.
- **Student accounts:** reports require student sign-in, while alerts stay public. Passwords use Werkzeug's server-side password hashing.
- **Consistent warning cards:** the home page’s latest alerts use the same red badge and border as the alerts page.
- **Refreshed interface:** an animated home page, responsive mobile menu, awareness cards and a GitHub profile link in the header.

These are basic protections; people on the same Wi-Fi may share a limit. See **Good to know** below for their limits and configuration.

---

## 💻 Run it on your computer

You'll need **Python 3.12 or newer**. The project runs locally with SQLite, so you don't have to install MySQL just to try it.

### 1. Get the project

```bash
git clone https://github.com/Svn8efx/Campus-Shield.git
cd Campus-Shield
```

Or download the ZIP, extract it, and open the project folder in VS Code. Open **Terminal → New Terminal** in that folder.

### 2. Create an environment and install dependencies

**Windows — PowerShell:**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### 3. Create your own local admin

**Windows:**

```powershell
.\.venv\Scripts\python.exe -m flask --app app create-admin
```

**macOS / Linux:**

```bash
python -m flask --app app create-admin
```

Choose a username and a password with **at least 12 characters**. The terminal does not display characters while you type the password; that is normal. Press Enter when you're done.

### 4. Start the app

**Windows:**

```powershell
.\.venv\Scripts\python.exe app.py
```

**macOS / Linux:**

```bash
python app.py
```

Open **http://127.0.0.1:5000**. SQLite creates `campus.db` locally on first run. Use the admin account you just created to sign in. Press **Ctrl + C** in the terminal to stop the server.

> Your local database and admin account are separate from the live website. A fresh local setup does not automatically copy live reports or accounts.

---

## 📱 Made for smaller screens

The layout adapts to desktop, tablet and phone widths. On a phone, use the **Menu** button to open the navigation. The report form, review cards and action buttons are sized for smaller screens and touch input.

You can open the live link in a mobile browser. CampusShield currently needs an internet connection; it is **not an offline app or an installable PWA**.

---

## 🧰 Built with

| Technology | What it does |
| --- | --- |
| **HTML + Jinja templates** | Pages and server-rendered content |
| **CSS + vanilla JavaScript** | Layout, mobile menu, character counter and form helpers |
| **Python + Flask** | Web routes, validation and the admin workflow |
| **SQLite** | Local database for development and testing |
| **MySQL + SQLAlchemy + PyMySQL** | Optional external database for hosting |
| **PyJWT + Werkzeug** | Admin session tokens and password hashing |
| **Vercel + Filess MySQL** | Current live deployment and hosted database |
| **Google Fonts** | Bricolage Grotesque, Manrope and DM Sans, with system font fallbacks |

---

## 🗂️ Project structure

```text
Campus-Shield/
├── app.py                    # Flask routes, SQL tables and admin authentication
├── requirements.txt          # Python dependencies
├── pyproject.toml            # Vercel build settings and dependencies
├── .env.example              # Variable names and examples; no real secrets
├── templates/                # HTML pages
│   ├── base.html             # Shared navigation and footer
│   ├── home.html             # Landing page
│   ├── report.html           # Suspicious message form
│   ├── alerts.html           # Published warnings
│   ├── alert_detail.html     # Full public warning and safety guidance
│   ├── awareness.html        # Phishing safety tips
│   ├── login.html            # Admin login
│   ├── student_login.html    # Student sign-in
│   ├── student_signup.html   # Student registration
│   ├── dashboard.html        # Admin report review
│   └── 404.html              # Page-not-found design
├── public/static/            # CSS (including redesign.css), JavaScript and favicon
├── docs/screenshots/         # Banner and example screenshots in this README
├── database/
│   ├── demo.db               # Fictional SQLite reports; all account tables empty
│   └── README.md             # Database diagram and table guide
├── .github/workflows/        # GitHub Actions test workflow
├── test_app.py               # Backend workflow tests
├── test_frontend.js          # JavaScript helper checks
├── TEST_RESULTS.md           # Recorded local test run
└── DEPLOYMENT.md             # Hosting setup notes
```

---

## 🧪 Tests

See the [recorded local test results](TEST_RESULTS.md), the [database diagram and table guide](database/README.md), and the [fictional SQLite demo database](database/demo.db). The demo contains no accounts, sessions or real submissions.

Run the backend tests from the project folder:

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

On macOS or Linux, with the virtual environment activated, use `python -m unittest -v`. The tests use a temporary SQLite database instead of your reports, and mock Cloudflare verification.

If Node.js is installed, you can also check the JavaScript form helpers:

```bash
node test_frontend.js
```

GitHub Actions runs the Python and JavaScript tests automatically on every push. See the repository’s **Actions** tab for each run.

---

## 🌐 Deployment notes

The current website uses **Vercel for the Flask app** and an external **MySQL database**. The files in `public/static/` are the single source of CSS, JavaScript and the favicon for both Flask and Vercel; their URLs remain under `/static/`. `pyproject.toml` configures the Vercel build to initialise missing database tables.

For a hosted setup, configure `APP_ENV=production`, `DATABASE_URL`, `SECRET_KEY`, `JWT_SECRET_KEY`, `TURNSTILE_SITE_KEY` and `TURNSTILE_SECRET_KEY` as environment variables. Keep the Turnstile secret private; its site key is public. Use different, long random values for the two signing keys and a TLS connection to the database. See [DEPLOYMENT.md](DEPLOYMENT.md) for more details.

The existing Vercel project is connected to this GitHub repository, with `main` as the production branch. A later push was verified to trigger an automatic deployment; check Vercel’s deployment status after each push to confirm it succeeded.

---

## 📝 Good to know

- **Student accounts:** registration is open and does not verify college membership. There is no password-reset flow yet; a lost password cannot be recovered through the site. Student logins are required to report, but reports are not linked to student identities in the database.
- **Request limits:** each visitor can make up to 5 report POST requests and 30 failed admin sign-ins per 15-minute fixed window. Separately, each signed-in account can submit 5 accepted reports per 15-minute fixed window and 20 per UTC day, regardless of IP address. The account quotas and report are saved atomically. Fixed windows can permit bursts across boundaries. Invalid report submissions also count after CSRF validation. These defaults can be adjusted in `app.config` in `app.py`. Students sharing a public IP, such as a college Wi-Fi network, share a limit. The report form keeps its text when the limit is reached.
- **How visitors are identified:** database counters use a keyed hash of the IP address, not the address itself. Vercel's forwarded IP is used only in the Vercel runtime; elsewhere the direct connection address is used. Expired counter rows are removed during later requests. Fixed windows and IP limits are basic protections and can be bypassed by distributed traffic; concurrent login requests may exceed the failure threshold briefly.
- **Sign-up verification:** Turnstile is required in production; missing keys or a failed verification prevent sign-up with a retry message. Local development defaults to off and may enable the check using `TURNSTILE_ENABLED=1` and test keys. Existing accounts can still sign in.
- **An administrator makes the decision.** The app does not scan links or automatically classify messages.
- **Reports are stored on the server.** They are visible to signed-in administrators, while only separately written warnings are shown publicly.
- **Old alerts:** previously published short warnings are hidden from the new alert pages until an admin adds a title and saves the detailed version. Existing reports remain in the database.
- **Suspicious details:** numbers, addresses and links are shown as plain text; they should be reviewed carefully and never include reporter information. State accurately when an alert describes an outside source or a demonstration.
- **A report is not proof by itself.** Admins should independently check information before publishing a warning.
- **This is a student prototype.** Review security, privacy, retention, backups and college approval before collecting real reports.
- **Keep secrets out of Git.** Don't commit real database files, environment variables, passwords, signing keys or actual student submissions. `database/demo.db` is the intentionally shareable fictional example; Git ignores `*.db`, so it must be added explicitly with `git add -f database/demo.db`.
- **Free hosting has limits.** The live database and hosting plans have usage and storage limits, so check their current terms before relying on them.

---

## 💭 Why I built this

Campus messages can look urgent and convincing, especially when they mention fees, results, scholarships or internships. I wanted to make it easier for students to share a suspicious message and for an admin to warn others in one place.

CampusShield is a college project built to explore web development, databases and a practical approach to phishing awareness.

---

## 🛣️ What's next?

- [x] A place to report suspicious messages
- [x] Admin review and verified public warnings
- [x] A phishing-awareness page
- [x] A live deployment with a hosted database
- [ ] Stronger moderation, abuse protection and account management
- [ ] Privacy, retention and security review before real-world use
- [x] Connect the repository to the existing Vercel project
- [x] Verify automatic deployment after a new push

---

<div align="center">

Made by **Anish Kumar Jha** 💚

**CampusShield: pause, report, protect.**

If you find the project useful, consider giving it a ⭐

</div>
