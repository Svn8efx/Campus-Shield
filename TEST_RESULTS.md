# Test results

- **Date:** 30 December 2026, approximately 2:22 PM IST (UTC+05:30).
- **Tested commit:** `2a161ea2fee18fff62000760f3a866737cb7318b` (`Remove example controls and keep automatic rotation`), the freshly cloned `main`. The demo database and documentation were added after the clone; application code and tests were not changed.
- **Environment:** Linux; Python 3.12.16; Flask 3.1.3; SQLAlchemy 2.1.10; SQLite 3.55.0; Node.js v24.24.0.
- **Isolation:** Python tests use a temporary SQLite database and test accounts. Turnstile HTTP responses are mocked. JavaScript runs under Node.js using mocked DOM objects.

## Commands run

From the repository root, using the existing local virtual environment:

```bash
set -o pipefail
../campusshield-actions-venv/bin/python -m unittest -v 2>&1 | tee /workspace/scratch/4e14e61eed66/campusshield_evidence_python.log
node test_frontend.js 2>&1 | tee /workspace/scratch/4e14e61eed66/campusshield_evidence_js.log
```

The log paths are temporary locations in the test environment. Results: **43 Python tests passed** (`Ran 43 tests ... OK`) and the JavaScript command exited successfully with `JavaScript interactions passed.`

## Python tests

Each row represents a test method actually reported as `ok` in this run. The expected-result summary describes its assertions; `ok` means those assertions passed, not that every possible case was exercised.

| Test case | Expected result | Actual result | Pass/fail |
| --- | --- | --- | --- |
| `test_account_limit_is_atomic_for_concurrent_requests` | Concurrent submissions respect the account limit without losing counts. | `ok` (all assertions passed) | Pass |
| `test_account_limits_follow_student_across_ips_and_preserve_text` | Per-account limit follows the student across IPs and keeps entered fields. | `ok` (all assertions passed) | Pass |
| `test_admin_and_student_sign_out_are_independent` | Admin and student sign-out leave the other session intact. | `ok` (all assertions passed) | Pass |
| `test_admin_creation_and_password_reset` | CLI creates or resets an admin and revokes their prior sessions. | `ok` (all assertions passed) | Pass |
| `test_awareness_cards_and_official_reporting_links` | Awareness page includes six cards and the specified reporting links. | `ok` (all assertions passed) | Pass |
| `test_base_template_default_title` | The base template title defaults to CampusShield. | `ok` (all assertions passed) | Pass |
| `test_cache_disabled` | Responses include the no-store cache directive. | `ok` (all assertions passed) | Pass |
| `test_custom_404_page_keeps_status_and_home_link` | A missing page returns the custom 404 with a home link. | `ok` (all assertions passed) | Pass |
| `test_daily_account_limit_and_fixed_utc_reset` | The account limit blocks after 20 accepted reports and resets at the UTC boundary. | `ok` (all assertions passed) | Pass |
| `test_dashboard_paginates_and_preserves_filter` | Dashboard pages contain the expected reports and keep the selected filter. | `ok` (all assertions passed) | Pass |
| `test_existing_student_greeting_falls_back_to_username` | An existing student without a profile is greeted by username. | `ok` (all assertions passed) | Pass |
| `test_expired_student_session_cannot_report` | An expired student session cannot open the report form. | `ok` (all assertions passed) | Pass |
| `test_failed_logins_are_limited_per_visitor` | Failed admin sign-ins are limited per visitor and reset in a later bucket. | `ok` (all assertions passed) | Pass |
| `test_forwarded_header_is_only_used_on_vercel` | Forwarded visitor IP is used only with the Vercel marker; invalid values fall back. | `ok` (all assertions passed) | Pass |
| `test_header_profile_and_admin_navigation` | Header links to the specified GitHub profile and conditionally shows the admin dashboard. | `ok` (all assertions passed) | Pass |
| `test_home_latest_alerts_use_warning_style_and_only_published_reports` | Home shows up to three published warnings with the warning style, not pending messages. | `ok` (all assertions passed) | Pass |
| `test_init_db_adds_profiles_without_changing_existing_accounts` | Reinitialization creates profiles without altering an existing student account. | `ok` (all assertions passed) | Pass |
| `test_init_db_preserves_legacy_login_attempts_table` | Initialization leaves a legacy login_attempts table and its data intact. | `ok` (all assertions passed) | Pass |
| `test_invalid_jwt_rejected` | An invalid admin JWT cannot access the admin dashboard. | `ok` (all assertions passed) | Pass |
| `test_jwt_cookie_and_logout_revocation` | Admin authentication uses an HttpOnly token and logout revokes it. | `ok` (all assertions passed) | Pass |
| `test_missing_csrf_and_report_validation` | Missing CSRF and invalid reports are rejected without saving a report. | `ok` (all assertions passed) | Pass |
| `test_name_is_preserved_on_validation_error_and_escaped_in_greeting` | Invalid sign-up keeps the name and escapes it in the later greeting. | `ok` (all assertions passed) | Pass |
| `test_non_ascii_csrf_token_is_rejected` | A non-ASCII CSRF token returns 400 without creating a report. | `ok` (all assertions passed) | Pass |
| `test_old_rate_limit_rows_are_deleted_without_touching_reports` | Expired IP rate counters are cleaned up while reports remain intact. | `ok` (all assertions passed) | Pass |
| `test_password_controls_on_every_password_form` | All student and admin password forms contain their visibility controls. | `ok` (all assertions passed) | Pass |
| `test_public_alerts_but_reports_require_student_login` | Alerts and awareness are public; unauthenticated reports are redirected and not stored. | `ok` (all assertions passed) | Pass |
| `test_public_pages_and_admin_protection` | Public pages and static files load while the dashboard requires admin authentication. | `ok` (all assertions passed) | Pass |
| `test_remember_checkbox_retained_after_bad_login` | An unsuccessful student login retains the remember-me choice. | `ok` (all assertions passed) | Pass |
| `test_remembered_student_session_survives_admin_signin_and_logout` | Admin sign-in/out preserves remembered student session; student logout revokes it. | `ok` (all assertions passed) | Pass |
| `test_report_counter_does_not_lose_concurrent_increments` | Concurrent report-counter increments are recorded atomically. | `ok` (all assertions passed) | Pass |
| `test_report_limit_keeps_all_fields_and_is_per_visitor` | Per-IP report limit returns 429, preserves fields and separates visitors. | `ok` (all assertions passed) | Pass |
| `test_report_rejects_missing_csrf_even_when_limited` | A report without CSRF is rejected even when the rate limit is reached. | `ok` (all assertions passed) | Pass |
| `test_review_publish_and_unpublish` | Reviewing a fraudulent report publishes a warning; changing status removes it. | `ok` (all assertions passed) | Pass |
| `test_static_urls_serve_public_assets` | Static URLs return the expected local files and content types. | `ok` (all assertions passed) | Pass |
| `test_student_login_and_signup_have_limits` | Student login failures and sign-up requests are rate limited. | `ok` (all assertions passed) | Pass |
| `test_student_login_default_and_remembered_session_expiry` | Default and remembered sessions expire after two hours and 60 days respectively. | `ok` (all assertions passed) | Pass |
| `test_student_password_rules_and_existing_password_compatibility` | New passwords satisfy the rules while existing student credentials still work. | `ok` (all assertions passed) | Pass |
| `test_student_signup_login_report_and_logout` | Student registration, login, reporting, logout and session revocation work. | `ok` (all assertions passed) | Pass |
| `test_student_signup_validation_and_csrf` | Sign-up rejects missing CSRF, invalid fields and duplicate usernames. | `ok` (all assertions passed) | Pass |
| `test_turnstile_fails_closed_in_production_and_allows_local_opt_out` | Production sign-up fails closed without keys; local opt-out permits sign-up. | `ok` (all assertions passed) | Pass |
| `test_turnstile_verification_and_hostname` | Mocked Turnstile accepts valid hostname responses and rejects failures, malformed data and timeouts. | `ok` (all assertions passed) | Pass |
| `test_untrusted_html_is_escaped` | Report and alert text containing HTML is escaped before display. | `ok` (all assertions passed) | Pass |
| `test_warning_required_and_missing_report` | Fraudulent review requires a warning and missing reports return 404. | `ok` (all assertions passed) | Pass |

## JavaScript test

| Test case | Expected result | Actual result | Pass/fail |
| --- | --- | --- | --- |
| `node test_frontend.js` | The script's assertions for carousel examples, reduced-motion behaviour, password controls, awareness cards, radar hints and review form logic pass. | Exit code 0; output: `JavaScript interactions passed.` | Pass |

The JavaScript command emits one overall result, not separate results per assertion; those checks are not presented as individually reported tests.

## Demo database verification

After creating `database/demo.db` from the application's metadata, a read-only SQLite inspection returned `PRAGMA integrity_check = ok`. The 11 application tables and their columns matched the application metadata and diagram, with one fictional report in each of `pending`, `genuine` and `fraudulent`; every other table had zero rows. `PRAGMA foreign_key_list` returned no foreign keys for each table.

| Check | Expected result | Actual result | Pass/fail |
| --- | --- | --- | --- |
| Initial schema-comparison setup using `sqlite:///:memory:` | Import the app against an isolated in-memory SQLite database. | Failed before comparison: the app passes `max_overflow` to SQLite's in-memory `SingletonThreadPool`, which rejects it. | Fail |
| Schema comparison using an isolated temporary SQLite **file** | The demo's tables and columns match the app and diagram; integrity is OK; account and counter tables are empty. | All checks passed. | Pass |

The failed in-memory setup did not run against the demo file or production, and it did not affect the 43 passing automated tests, which use a temporary SQLite file. The app code was not changed.

## Not tested in this run

- The live website, Vercel deployment and real production data.
- MySQL / Filess connectivity, MySQL schema creation or MySQL concurrency.
- A real Cloudflare Turnstile challenge or live Siteverify request; the Python suite uses mocks.
- A real browser, mobile device, visual appearance, accessibility tools or actual browser animation timing; the JavaScript test uses mocks.
- Network services and deployment-specific environment variables.

These results cover this local run and commit only. They do not establish production security, uptime or correctness in every environment.
