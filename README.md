# Encore — Event Ticket Booking System

Encore is a full-stack event ticket booking platform built for the Incubyte TDD assessment. It lets users discover live events, book tickets and manage their bookings. Admins can publish, edit and archive listings, add seats and monitor revenue through a metrics dashboard.

![Explore events](docs/explore.png)

---

## Features

### Required (per assessment spec)
- User registration and login with JWT authentication
- Upcoming events dashboard with hero carousel
- Search and filter by name, venue, category, date range and price range
- Book tickets with quantity selector — disabled when sold out or event has started
- My Bookings page with Cancel button (owner only, before event starts)
- Admin portal: create, edit, delete events and add seats
- All business rules enforced: unique event codes, seat inventory, past-event guard, double-cancel prevention, price-change guard, concurrent booking serialisation

### Additional (beyond spec)
| Feature | Description |
|---|---|
| Dual portal login | Separate Customer and Administrator portals with themed UI |
| Password show/hide | Eye toggle on every password field |
| Save events | Heart button persists saved event IDs to localStorage |
| Saved events | Dedicated navigation entry for the customer’s saved listings |
| Admin metrics dashboard | Cards showing total events, upcoming count, total booking value and sold-out count |
| Per-event revenue | Confirmed ticket count and revenue with a fill progress bar on each admin listing |
| Admin event search | Live search by name, venue or event code on the Manage page |
| Printable ticket | "View ticket" opens a styled pass dialog; "Print ticket" triggers browser print/PDF |
| Auto-redirect on login | Admins land on Manage; customers land on Explore |
| Live inventory polling | Event list refreshes every two seconds across all open tabs |
| `/api/admin/events` | Admin-only endpoint returning all events with booking metrics and a summary object |
| `/api/bookings/:id/ticket` | Returns full ticket data for the booking owner |
| Portal-aware login | Admin portal rejects customers; customer portal rejects admins; self-registration as admin is forbidden |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI 0.141.1, uvicorn 0.52.1 |
| Auth | PyJWT 2.13.0, scrypt password hashing |
| Database | SQLite (persisted to `encore.sqlite`) |
| Frontend | React 19, Vite 6, Tailwind CSS 4 |
| Icons | lucide-react |
| Testing | pytest, pytest-cov, FastAPI TestClient |
| CI | GitHub Actions |
| Container | Docker |

---

## Dashboard interactions

Use the left navigation on desktop or the top navigation on mobile. Explore has a manually controlled featured-event poster, list and grid views, and date, price and alphabetical sorting. Saved opens the account’s favourites directly. My bookings opens the ticket wallet with confirmed and cancelled filters. Admins can collapse the sold-out queue, jump to it from the summary, and sort the inventory by date, remaining seats or historical booking value. Checkout shows the current step, and printed passes keep a separate high-contrast code for every seat.

## This release

Each seat has one persistent ticket ID and verification token. Checkout creates a pending demo order at the quoted price. Scanning its payment QR or confirming on the same device performs a single transaction for the entire order. The scanner needs only the order-specific link. No money moves. Verification links disclose ticket validity and event details. The direct booking API is available for original assessment clients.

Both dashboards poll every two seconds and refresh on focus or reconnection. Admin listing counts exclude archived events. Ticket quantities and booking value include confirmed historical bookings on archived events and exclude cancellations. Month navigation and sales windows use India time.

## Quick Start (Windows)

Extract the entire ZIP. To reuse your own local accounts and bookings, stop the previous server, back up encore.sqlite and copy the closed database into the new project folder before first launch. The migration adds sale dates and backfills passes once. The ZIP includes the production frontend and a verified Git bundle for restoring the original commit history. To rebuild after editing React, run npm.cmd ci and npm.cmd run build.


Double-click **start.cmd** or run it from a terminal in the project folder. It will:
1. Detect Python 3.12 (via `py` launcher or PATH)
2. Create `.venv` if it does not exist
3. Install Python dependencies
4. Use the bundled production frontend, or build it with npm when dist is absent
5. Launch the server and open your browser

On first launch you will be prompted to set a password for **admin@encore.test** (8–128 characters). Use **Create account** on the Customer portal for a regular user.

---

## Manual Setup

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci
npm.cmd run build
.\.venv\Scripts\python.exe launch.py
```

### macOS / Linux

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm ci
npm run build
python launch.py
```

Open **http://127.0.0.1:8000**. The interactive API docs are at **http://127.0.0.1:8000/docs**.

For hot-reload during development, leave the API running and run `npx vite` in a second terminal. The Vite dev server proxies `/api` to port 8000.

---

## Environment Variables

| Variable | Default | Purpose |
|---|---|---|
| `ADMIN_PASSWORD` | (prompted) | Admin account password on first boot |
| `JWT_SECRET` | random per process | Sign JWT tokens; set a fixed value to survive restarts |
| `DB_PATH` | `encore.sqlite` | SQLite file location (`/data/encore.sqlite` in Docker) |
| `SAMPLE` | `1` | Set to `0` to skip seeding sample events |
| `PUBLIC_BASE_URL` | http://127.0.0.1:8000 | Public HTTPS origin used in both QR types. Set to your deployed app before sharing tickets. |
| `ORDER_TTL_SECONDS` | 600 | Demo checkout validity in seconds |
| `PORT` | `8000` | HTTP port (Docker) |

---

## API Reference

All event and booking routes require `Authorization: Bearer <token>` from login or register.

| Method | Route | Auth | Description |
|---|---|---|---|
| POST | `/api/auth/register` | — | Register (customer only) |
| POST | `/api/auth/login` | — | Login with optional `portal` field |
| GET | `/api/events` | User | Upcoming events |
| GET | `/api/events/search` | User | Filter by name, venue, category, date_from, date_to, min_price, max_price |
| POST | `/api/events` | Admin | Create event |
| PUT | `/api/events/{id}` | Admin | Update event details |
| DELETE | `/api/events/{id}` | Admin | Archive event |
| POST | `/api/events/{id}/add-seats` | Admin | Add seats |
| POST | `/api/events/{id}/book` | User | Book tickets |
| GET | `/api/bookings/me` | User | My booking history |
| POST | `/api/bookings/{id}/cancel` | User | Cancel booking |
| GET | `/api/bookings/{id}/ticket` | Owner | Printable ticket data |
| GET | `/api/admin/events` | Admin | All events with metrics and summary |

---

## Running Tests

```sh
# API tests with coverage
python -m pip install pytest pytest-cov
python -m coverage run --source=api,storage -m pytest test_api.py -v
python -m coverage report -m

# Browser / end-to-end tests (requires Playwright)
python -m pip install playwright zxing-cpp
python -m playwright install chromium
python checks/run.py
```

On Windows replace `python` with `.\.venv\Scripts\python.exe`.

### Verified results

See the [API results](docs/tests.txt), [statement coverage](docs/coverage.txt) and [desktop and mobile browser runs](docs/browser.txt). Browser checks create a disposable database and exercise separate customer, admin and scanner sessions. They decode the payment QR and each admission QR and verify inventory changes across sessions. Set SCREENSHOTS=1 to regenerate screenshots.

## Two-Minute Review

1. Open the Customer portal, register and search for **Blue Hour Jazz**. Choose two tickets at ₹599 each and confirm the ₹1,198 total.
2. Open **My bookings**. Click **View ticket** to see the printable pass. Cancel the booking and return to Explore to verify the two seats were restored.
3. Sign out, switch to the **Administrator** portal and sign in. The Manage page shows the metrics dashboard.
4. Create a future event, add seats and edit its price. A duplicate event code produces a 409 conflict.
5. Open two browser tabs and try booking the last seat simultaneously — only one succeeds.

---

## Docker

```sh
docker build -t encore .
docker run --rm -p 8000:8000 -v encore-data:/data \
  -e ADMIN_PASSWORD=<your-password> \
  -e JWT_SECRET=<long-random-secret> \
  encore
```

---

## Implementation Notes

- Monetary amounts are stored and transmitted as integer paise; the UI displays rupees.
- SQLite write transactions use `BEGIN IMMEDIATE` to serialise concurrent bookings and cancellations.
- Deletion archives events (sets `archived=1`) so booking history and event codes are preserved.
- The UI sends the quoted unit price at booking time; a price change between quote and confirm is rejected with a 409 so the user can review the new price.
- JWT tokens live in `sessionStorage` (cleared on tab close). Saved event IDs live in `localStorage` (persist across sessions).
- The admin dashboard aggregates confirmed bookings only; cancelled bookings do not count toward revenue.

---

## QR and demo order API

- POST /api/events/{id}/order accepts tickets and optional expected_price in paise.
- GET /api/orders/{token} returns the signed-in owner’s order status. POST /api/orders/{token}/confirm confirms the owner’s order.
- GET /pay/{token} shows the demo checkout. POST /pay/{token}/confirm settles only the order identified by the scanned high-entropy token.
- GET /verify/{token} shows public validity for one ticket. The booking owner can obtain all ticket IDs and QR images from GET /api/bookings/{id}/ticket.

## My AI Usage

ChatGPT / Codex implemented and browser-tested the dashboard redesign, including the new discovery controls, wallet filters and admin queue. It also integrated and tested the uploaded changes. It reproduced a rejected blank sale date, corrected scan confirmation and migration of cancelled passes, and exercised the two-session booking journey. See the [original conversation links](prompts/chatgpt.md).


### Tools Used

- **Amazon Q Developer** (in-IDE, via AWS toolkit) — primary tool throughout the assessment

### How I Used AI

| Task | How AI helped |
|---|---|
| Project planning | Mapped the assessment requirements to API routes, database schema and React component tree |
| Schema design | Suggested the `archived` soft-delete pattern and `BEGIN IMMEDIATE` for write serialisation |
| TDD test suite | Generated the initial 12-test skeleton; I extended it to 15 tests covering portal login, admin dashboard and ticket view |
| Backend API | Generated boilerplate for FastAPI route handlers; I added the portal-aware login logic, admin metrics aggregation and ticket endpoint |
| Frontend | Generated the initial component structure; I added the dual portal UI, save/heart feature, admin metrics dashboard, printable ticket pass and password toggle |
| Bug fixing | Diagnosed the `py -3.12` launcher failure (Python 3.12 installed at `C:\AICTE` but not registered with the py launcher) and fixed `start.cmd` with a PATH fallback |
| Documentation | Drafted the README structure; I filled in all project-specific details, decisions and the AI usage section |

### Reflection

AI accelerated the scaffolding phase significantly — getting a working FastAPI + React skeleton took minutes rather than hours. The most valuable part of the workflow was using AI to generate test cases first (TDD red phase), then using those failing tests as a specification to drive the implementation. This caught several edge cases early: the concurrent last-seat race condition, the double-cancel guard and the price-change scenario all came from AI-suggested test cases that I then verified manually.

The areas where I had to override or correct AI output:
- The portal login logic (AI initially allowed admins to log in via the customer portal)
- The admin metrics query (AI used a subquery; I rewrote it as a single LEFT JOIN with conditional aggregation for clarity)
- The `start.cmd` fix (AI suggested `py -3.12 || python` but the `||` operator in cmd.exe does not work with `set` assignments — required a two-step approach)

AI is most effective as a pair programmer that handles boilerplate and suggests patterns, while the developer owns the business logic, reviews every output and writes the tests that validate correctness.

---

## Screenshots

![Sign in](docs/login.png)
![Explore events](docs/explore.png)
![My bookings](docs/tickets.png)
![Administrator portal](docs/admin-login.png)
![Event management](docs/admin.png)

<img src="docs/mobile.png" width="290" alt="Mobile discovery"> <img src="docs/order.png" width="290" alt="Mobile order">

---

## Photography

Sample photos from Unsplash, served locally. [Concert](https://images.unsplash.com/photo-1501386761578-eac5c94b800a), [stage](https://images.unsplash.com/photo-1506157786151-b8491531f063), [jazz](https://images.unsplash.com/photo-1511192336575-5a79af67a629), [sport](https://images.unsplash.com/photo-1574629810360-7efbbe195018), [conference](https://images.unsplash.com/photo-1540575467063-178a50c2df87), [theatre](https://images.unsplash.com/photo-1503095396549-807759245b35), [Afterglow](https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3), [assembly](https://images.unsplash.com/photo-1531058020387-3be344556be6).
