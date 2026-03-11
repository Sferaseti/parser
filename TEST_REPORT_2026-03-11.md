# Test Report — Admin/User/Trial Flow

Date: 2026-03-11
Environment: production service (`parser`), API on `http://127.0.0.1:8000` (executed from server host)

## Scope
- Admin user management
- Popup user editor trigger from username click
- 3-day trial lock/unlock flow
- Language-dependent lock messages
- Support contact in blocked/error messaging
- Admin subscription update validation

## Test Cases

| ID | Test Case | Expected | Result |
|---|---|---|---|
| TC01 | Admin login | 200 + token | PASS |
| TC02 | `GET /api/admin/users` fields | includes `trial_unlocked`, `preferred_language`, `trial_days_left` | PASS |
| TC03 | Create RU user via admin API | user created | PASS |
| TC04 | Create EN user via admin API | user created | PASS |
| TC05 | Fresh trial login | login allowed | PASS |
| TC06 | RU user after trial expiry | 403 RU text + `office@eutends.com` | PASS |
| TC07 | EN user after trial expiry | 403 EN text + `office@eutends.com` | PASS |
| TC08 | Admin unlock expired user | login works again | PASS |
| TC09 | `GET /api/admin/users/{id}` detail | includes trial/lang/subscriptions fields | PASS |
| TC10 | Invalid `delivery_time=25:61` | 400 validation error | PASS |
| TC11 | Valid subscription update | 200 | PASS |
| TC12 | Delete missing subscription | 404 | PASS |

## UI Contract Checks

Static verification in `app/static/js/app.js`:
- username click calls `openAdminUserModal(user.id)` — PASS
- modal builder `ensureAdminUserModal()` exists — PASS
- modal render target `admin-user-modal-body` exists — PASS
- support email constant `office@eutends.com` exists — PASS
- editor contains trial toggle `admin-edit-trial-unlocked` — PASS
- editor contains language selector `admin-edit-lang` — PASS

## Notes
- During first run TC10 failed (invalid time was accepted). Fixed by adding strict 24h range validation in `app/api/admin.py`, then re-tested TC10 successfully.
