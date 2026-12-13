# Encore — Event Ticket Booking System

**Incubyte internship assessment · Sri Harsha Bommineni**

Encore lets a customer find a live event, book several seats in one order and receive a separate verifiable ticket for each attendee. The administrator’s box office tracks availability, confirmed ticket quantities and booking value as customers book and cancel.

[Open the live application](https://encore-js98.onrender.com) · [Explore the interactive API documentation](https://encore-js98.onrender.com/docs)

## Try the customer journey

1. Open **Customer → New here? Create account**. Choose an event marked **On sale** with at least two seats. Prices are displayed in rupees and event times in India Standard Time.
2. Select two tickets and continue to payment. Check the quantity, unit price and total. Choose **Confirm payment on this device** to complete the simulated checkout on one screen. The payment QR offers the same demo confirmation on a second device.
3. Open **My bookings → View ticket**. Switch between the two tickets. Each has its own readable ID and admission QR. **Print all tickets** produces a separate page for each attendee.
4. Cancel the booking before the event begins. The booking stays visible in the wallet, both admission links show cancelled status and the two seats return to inventory.

For a local admin walkthrough, start the project as described below. Choose **Administrator**, enter `admin@encore.test` and use the password set during local startup. The customer registration form creates customer accounts only.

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
| Testing | Python unittest, FastAPI TestClient, coverage.py, Playwright Chromium, zxing-cpp |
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


Prerequisites: Python 3.12. Install Node.js 22 or 24 with npm when building from a Git checkout or modifying the frontend.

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
python -m pip install coverage
python -m coverage run --source=api,storage -m unittest -v
python -m coverage report -m

# Browser / end-to-end tests (requires Playwright)
python -m pip install playwright zxing-cpp
python -m playwright install chromium
python checks/run.py
```

On Windows replace `python` with `.\.venv\Scripts\python.exe`.

### Verified results

| Check | Recorded result |
|---|---|
| Backend suite | 28 tests passed, including concurrent last-seat requests, repeated payment confirmation and migration of legacy tickets |
| API and storage statement coverage | 95% across 348 statements |
| Browser journey | Passed at 1360 px desktop and 390 px mobile viewport widths |
| Print verification | Two rendered PDF pages decoded to two distinct admission URLs |

These figures describe the packaged release tested in isolated environments. The live deployment was separately checked for homepage rendering, OpenAPI availability and authentication on the events endpoint.

See the [API results](docs/tests.txt), [statement coverage](docs/coverage.txt) and [desktop and mobile browser runs](docs/browser.txt). Browser checks create a disposable database and exercise separate customer, admin and scanner sessions. They decode the payment QR and each admission QR and verify inventory changes across sessions. Set SCREENSHOTS=1 to regenerate screenshots.

## Admin walkthrough

1. In **Manage → Create event**, create an event with two seats and a future start time. Leave the optional sale opening blank for immediate sales.
2. Open a separate browser profile or private window, sign in as a customer and book both seats. Watch the admin window update its confirmed ticket count, booking value and sold-out queue.
3. Cancel from the customer wallet. Check that the event leaves the sold-out queue and its two seats become available again.
4. Edit the ticket price, add seats or archive the event. Existing bookings retain their original totals. Archived listings disappear from discovery while their booking history remains accessible.

---

## Docker

```sh
# Set ADMIN_PASSWORD and JWT_SECRET in your shell before first launch.
docker build -t encore .
docker run --rm -p 8000:8000 -v encore-data:/data -e ADMIN_PASSWORD -e JWT_SECRET encore
```

---

## Project structure and data model

| Location | Responsibility |
|---|---|
| `src/main.jsx`, `src/style.css`, `src/studio.css` | React screens, interactions, responsive layout and print styling |
| `api.py` | Authentication, release and inventory rules, checkout, QR verification and admin queries |
| `storage.py`, `schema.sql`, `seed.py` | SQLite connections, schema and sample event creation |
| `launch.py`, `start.cmd` | Local startup and first-time admin setup |
| `test_api.py`, `checks/` | API regression tests and isolated browser verification |
| `docs/`, `prompts/` | Screenshots, measured test results and AI session records |

A **user** owns bookings. An **event** holds its schedule, ticket price and available seat count. An **order** records a time-limited checkout quote. Successful confirmation creates one **booking** and one **ticket item** per seat. The public admission link looks up the ticket through an opaque token and shows its current validity without exposing the customer’s email.

For a hosted instance, mount durable storage at the configured database path and set `PUBLIC_BASE_URL` to the externally reachable HTTPS origin before issuing QR links. The deployed Encore origin is `https://encore-js98.onrender.com`. A phone opening a localhost URL connects to the phone itself.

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

I used **ChatGPT with Codex** and **Amazon Q Developer** while developing this assessment. AI contributed to implementation, debugging, testing and documentation.

| Tool | How I used it |
|---|---|
| ChatGPT / Codex | Interpreted the assessment and recruitment FAQ, developed the React and FastAPI workflows, revised the dashboard design, integrated changes from my local project, generated automated tests and ran the desktop and mobile booking journeys. It also helped prepare this README and the submission package. |
| Amazon Q Developer | Assisted in my local IDE with Windows environment and launcher issues, project setup and application changes. The project includes the session material from that workflow. |

I ran Encore locally in VS Code, reviewed the customer experience and requested changes after using it. In particular, the original sign-in screen made admin access hard to discover. That feedback led to distinct customer and administrator entrances. I also requested individual admission QRs and a separate demo payment step so a reviewer could follow a booking from selection to verification.

**Reflection.** AI helped me iterate quickly, but seeing a QR image on screen was insufficient to establish that checkout worked. During integration, the scanned payment page failed confirmation, and older cancelled bookings could receive valid passes during migration. Reproducing those cases, adding regression tests and decoding the actual printed codes gave me concrete evidence for the final behaviour.

AI session material is in the repository’s root `prompts/` directory. [ChatGPT session links](prompts/chatgpt.md) · [Amazon Q session material](prompts/README.md)

## Screenshots

![Sign in](docs/login.png)
![Explore events](docs/explore.png)
![My bookings](docs/tickets.png)
![Individual admission ticket and verification QR](docs/ticket.png)
![Administrator portal](docs/admin-login.png)
![Event management](docs/admin.png)

<img src="docs/mobile.png" width="290" alt="Mobile discovery"> <img src="docs/order.png" width="290" alt="Mobile order">

---

## Photography

Sample photos from Unsplash, served locally. [Concert](https://images.unsplash.com/photo-1501386761578-eac5c94b800a), [stage](https://images.unsplash.com/photo-1506157786151-b8491531f063), [jazz](https://images.unsplash.com/photo-1511192336575-5a79af67a629), [sport](https://images.unsplash.com/photo-1574629810360-7efbbe195018), [conference](https://images.unsplash.com/photo-1540575467063-178a50c2df87), [theatre](https://images.unsplash.com/photo-1503095396549-807759245b35), [Afterglow](https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3), [assembly](https://images.unsplash.com/photo-1531058020387-3be344556be6).
