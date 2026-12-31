# CampusShield database

`demo.db` is a **standalone SQLite example**, created from the SQLAlchemy table definitions in [`app.py`](../app.py). It has three invented reports: one pending, one genuine and one fraudulent. Every other table is empty, including accounts, password hashes, sessions and rate-limit counters. It contains no production data.

The live database is separate. Opening this file does not connect to it. You can inspect the example with a SQLite viewer, or use Python from the project folder:

```powershell
py -c "import sqlite3; c=sqlite3.connect('database/demo.db'); print(c.execute('SELECT id, source, status FROM reports ORDER BY id').fetchall()); c.close()"
```

## Entity relationship diagram

The diagram lists every application table and column defined in `app.py`. `PK` marks a primary key and `UK` a unique column. `string` is a SQLAlchemy `String` with its declared maximum length shown in the comment; SQLite does not enforce that length by itself. `text` and `int` correspond to SQLAlchemy `Text` and `Integer`.

**The dotted lines are logical relationships used by the application, not database-enforced foreign keys.** The schema defines no foreign-key constraints, so the database can contain orphaned IDs. The `reports` table does not record the submitting student or reviewing administrator, so it has no relationship lines to those tables.

```mermaid
erDiagram
    admins {
        int id PK
        string username UK "100 characters"
        string password_hash "255 characters"
    }
    auth_sessions {
        string id PK "64 characters"
        int admin_id
        int expires_at
    }
    students {
        int id PK
        string username UK "32 characters"
        string password_hash "255 characters"
    }
    student_profiles {
        int student_id PK
        string name "80 characters"
    }
    student_sessions {
        string id PK "64 characters"
        int student_id
        int expires_at
    }
    student_report_rate_limits {
        int student_id PK
        int window_seconds PK
        int bucket PK
        int count
    }
    reports {
        int id PK
        string source "30 characters"
        text message
        string suspicious_link "500 characters"
        text details
        string status "16 characters"
        text alert_text
        string created_at "32 characters"
        string reviewed_at "32 characters, nullable"
    }
    alert_details {
        int report_id PK
        string title "200 characters"
        string channel "80 characters"
        string claimed_sender "200 characters"
        string sender "500 characters"
        text message
        text warning_signs
        text advice
        text source_note
    }
    login_rate_limits {
        string visitor_hash PK "64 characters"
        int bucket PK
        int count
    }
    report_rate_limits {
        string visitor_hash PK "64 characters"
        int bucket PK
        int count
    }
    student_login_rate_limits {
        string visitor_hash PK "64 characters"
        int bucket PK
        int count
    }
    student_signup_rate_limits {
        string visitor_hash PK "64 characters"
        int bucket PK
        int count
    }
    reports ||..o| alert_details : "report_id"
    admins ||..o{ auth_sessions : "admin_id"
    students ||..o| student_profiles : "student_id"
    students ||..o{ student_sessions : "student_id"
    students ||..o{ student_report_rate_limits : "student_id"
```

## Table guide

| Table | Purpose |
| --- | --- |
| `admins` | Administrator usernames and password hashes. |
| `auth_sessions` | Active administrator session IDs, associated admin IDs and expiry timestamps. |
| `students` | Student usernames and password hashes. |
| `student_profiles` | Optional display names for student IDs; `student_id` is the primary key. |
| `student_sessions` | Student session IDs, associated student IDs and expiry timestamps. |
| `reports` | Submitted messages, source, optional context, review status, public warning and timestamps. Only this table has rows in the demo. |
| `alert_details` | Admin-authored public alert details associated with a report; the original report remains private. |
| `login_rate_limits` | Fixed-window counters for failed administrator sign-ins, keyed by hashed visitor IP and bucket. |
| `report_rate_limits` | Fixed-window report POST counters, keyed by hashed visitor IP and bucket. |
| `student_login_rate_limits` | Fixed-window counters for failed student sign-ins, keyed by hashed visitor IP and bucket. |
| `student_signup_rate_limits` | Fixed-window student sign-up POST counters, keyed by hashed visitor IP and bucket. |
| `student_report_rate_limits` | Fixed-window counts of accepted reports for each student account and window length. |

The four IP-based counter tables use a keyed hash rather than storing raw IP addresses. The demo leaves all of them empty. The account-based counter table stores student IDs, but it is empty in the demo too. Session expiry fields are integer Unix timestamps; report timestamps are stored as text.
