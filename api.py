import hashlib, secrets, os, sqlite3, time, io, base64
from contextlib import contextmanager, asynccontextmanager
from pathlib import Path

import jwt
import qrcode
from html import escape
from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, StringConstraints
from typing import Annotated, Literal

from storage import database

KEY = os.getenv("JWT_SECRET") or secrets.token_hex(32)
BASE_URL = os.getenv("PUBLIC_BASE_URL", os.getenv("BASE_URL", "http://127.0.0.1:8000")).rstrip("/")
ORDER_TTL = int(os.getenv("ORDER_TTL_SECONDS", "600"))  # 10 minutes


# ── Helpers ───────────────────────────────────────────────────────────────────

def digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1)

def make_token():
    return secrets.token_urlsafe(24)

def qr_data_uri(data: str) -> str:
    img = qrcode.make(data)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

def verify_url(token: str) -> str:
    return f"{BASE_URL}/verify/{token}"

def pay_url(token: str) -> str:
    return f"{BASE_URL}/pay/{token}"

def create_ticket_items(con, booking_id: int, count: int):
    for _ in range(count):
        con.execute(
            "INSERT INTO ticket_items(booking_id, token) VALUES(?,?)",
            (booking_id, make_token()),
        )

def backfill_tickets(con):
    for row in con.execute("""
        SELECT b.id, b.tickets-count(t.id) AS missing
        FROM bookings b LEFT JOIN ticket_items t ON t.booking_id=b.id
        GROUP BY b.id HAVING missing>0
    """).fetchall():
        create_ticket_items(con, row["id"], row["missing"])
    con.execute("""UPDATE ticket_items SET status='cancelled'
        WHERE status!='cancelled' AND booking_id IN
        (SELECT id FROM bookings WHERE status='cancelled')""")


# ── Startup ───────────────────────────────────────────────────────────────────

def initialize(password=None, sample=True):
    with database() as con:
        con.executescript(Path("schema.sql").read_text())
    with database(True) as con:
        columns={row["name"] for row in con.execute("PRAGMA table_info(events)")}
        if "sale_opens" not in columns:
            con.execute("ALTER TABLE events ADD COLUMN sale_opens INTEGER")
        if password and not con.execute("SELECT 1 FROM users WHERE admin=1").fetchone():
            salt = secrets.token_bytes(16)
            con.execute(
                "INSERT INTO users VALUES(?,?,?,1)",
                ("admin@encore.test", salt, digest(password, salt)),
            )
        if sample and con.execute("PRAGMA user_version").fetchone()[0] < 2:
            from seed import populate
            populate(con)
            con.execute("PRAGMA user_version=2")
        backfill_tickets(con)


@asynccontextmanager
async def lifespan(app):
    initialize(os.getenv("ADMIN_PASSWORD"), os.getenv("SAMPLE", "1") == "1")
    yield


app = FastAPI(title="Encore", lifespan=lifespan)


# ── Auth ──────────────────────────────────────────────────────────────────────

class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: str = Field(min_length=8, max_length=128)
    portal: Literal["customer", "admin"] = "customer"


def session(email, admin):
    token = jwt.encode(
        {"sub": email, "exp": int(time.time()) + 28800}, KEY, algorithm="HS256"
    )
    return dict(token=token, email=email, admin=bool(admin))


@app.post("/api/auth/register")
def register(data: Credentials):
    if data.portal == "admin":
        raise HTTPException(403, "Admin accounts cannot be self-registered")
    email = data.email.lower()
    salt = secrets.token_bytes(16)
    hashed = digest(data.password, salt)
    with database(True) as con:
        try:
            con.execute("INSERT INTO users VALUES(?,?,?,0)", (email, salt, hashed))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Email already registered")
    return session(email, False)


@app.post("/api/auth/login")
def login(data: Credentials):
    with database() as con:
        user = con.execute(
            "SELECT * FROM users WHERE email=?", (data.email.lower(),)
        ).fetchone()
    if not user or not secrets.compare_digest(
        digest(data.password, user["salt"]), user["hash"]
    ):
        raise HTTPException(401, "Incorrect email or password")
    if data.portal == "admin" and not user["admin"]:
        raise HTTPException(403, "Admin access required")
    if data.portal == "customer" and user["admin"]:
        raise HTTPException(403, "Please use the Administrator portal")
    return session(user["email"], user["admin"])


def current(authorization: str = Header("")):
    try:
        if authorization.startswith("Bearer "):
            email = jwt.decode(authorization[7:], KEY, algorithms=["HS256"])["sub"]
            with database() as con:
                row = con.execute(
                    "SELECT email,admin FROM users WHERE email=?", (email,)
                ).fetchone()
                if row:
                    return row
    except jwt.InvalidTokenError:
        pass
    raise HTTPException(401, "Please sign in again")


def administrator(user=Depends(current)):
    if not user["admin"]:
        raise HTTPException(403, "Admin access required")


# ── Booking history ───────────────────────────────────────────────────────────

@app.get("/api/bookings/me")
def history(user=Depends(current)):
    with database() as con:
        return [
            dict(row)
            for row in con.execute(
                """SELECT b.*, e.name,e.venue,e.starts,e.picture,e.code,e.category
                   FROM bookings b JOIN events e ON b.event_id=e.id
                   WHERE b.email=? ORDER BY b.id DESC""",
                (user["email"],),
            )
        ]


# ── Individual ticket view ────────────────────────────────────────────────────

@app.get("/api/bookings/{id}/ticket")
def ticket_list(id: int, user=Depends(current)):
    with database() as con:
        booking = con.execute(
            """SELECT b.*,e.name,e.venue,e.starts,e.picture,e.code,e.category,e.price
               FROM bookings b JOIN events e ON b.event_id=e.id WHERE b.id=?""",
            (id,),
        ).fetchone()
        if not booking:
            raise HTTPException(404, "Booking not found")
        if booking["email"] != user["email"]:
            raise HTTPException(403, "Access denied")
        items = con.execute(
            "SELECT id, token, status FROM ticket_items WHERE booking_id=? ORDER BY id",
            (id,),
        ).fetchall()
    result = []
    for i, t in enumerate(items):
        url = verify_url(t["token"])
        result.append({
            "ticket_id": t["id"],
            "index": i + 1,
            "token": t["token"],
            "status": t["status"],
            "verify_url": url,
            "qr": qr_data_uri(url),
        })
    return {**dict(booking), "ticket_items": result}


# ── Ticket verification page ──────────────────────────────────────────────────

@app.get("/verify/{token}", response_class=HTMLResponse)
def verify(token: str):
    with database() as con:
        row = con.execute(
            """SELECT t.id, t.status, e.name, e.venue, e.starts, e.code
               FROM ticket_items t
               JOIN bookings b ON t.booking_id=b.id
               JOIN events e ON b.event_id=e.id
               WHERE t.token=?""",
            (token,),
        ).fetchone()
    if not row:
        return HTMLResponse(_verify_page("Unknown", "Ticket not found.", False), status_code=404)
    from datetime import datetime, timezone
    dt = datetime.fromtimestamp(row["starts"], tz=timezone(timedelta(hours=5,minutes=30))).strftime("%d %b %Y, %I:%M %p IST")
    valid = row["status"] == "valid"
    return HTMLResponse(_verify_page(
        f"TKT-{row['id']:06d}",
        f"{row['name']} · {row['venue']} · {dt}",
        valid,
        "VALID" if valid else "CANCELLED",
        row["code"],
    ))


def _verify_page(ref, detail, valid, status="NOT FOUND", code=""):
    detail, code = escape(detail), escape(code)
    color = "#16a34a" if valid else "#dc2626"
    icon = "✓" if valid else "✗"
    return f"""<!doctype html><html lang="en"><head>
<meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Encore · Verify Ticket</title>
<style>*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,sans-serif;background:#f7f5f0;display:flex;
     align-items:center;justify-content:center;min-height:100dvh;padding:24px}}
.card{{background:#fff;border-radius:24px;padding:36px 28px;max-width:380px;
       width:100%;box-shadow:0 8px 40px #0002;text-align:center}}
.badge{{display:inline-flex;align-items:center;justify-content:center;
        width:72px;height:72px;border-radius:50%;font-size:36px;
        background:{color}22;color:{color};margin-bottom:20px}}
h1{{font-size:26px;font-weight:800;letter-spacing:-1px;margin-bottom:6px}}
.status{{font-size:12px;font-weight:800;letter-spacing:2px;color:{color};margin-bottom:20px}}
.ref{{font-family:monospace;font-size:17px;font-weight:700;background:#f0ede6;
      border-radius:10px;padding:10px 16px;display:inline-block;margin-bottom:16px}}
.detail{{font-size:14px;color:#6b6860;line-height:1.6}}
.brand{{margin-top:28px;font-size:13px;color:#aaa}}
.brand strong{{color:#ff602e;font-weight:900;letter-spacing:-1px}}</style><link rel="stylesheet" href="/scanner.css">
</head><body><div class="card">
<div class="badge">{icon}</div>
<h1>Ticket {status}</h1>
<div class="status">{status}</div>
<div class="ref">{ref}</div>
<p class="detail">{detail}</p>
{"<p style='font-size:12px;color:#aaa;margin-top:12px'>Event: " + code + "</p>" if code else ""}
<p class="brand">Verified by <strong>encore</strong></p>
</div></body></html>"""


# ── Order flow (checkout with simulated payment) ──────────────────────────────

def check_purchase(event,tickets,expected_price,now):
    if event["starts"] <= now:
        raise HTTPException(409, "Booking closed")
    if event["sale_opens"] and event["sale_opens"] > now:
        raise HTTPException(409, "Ticket sales have not opened yet")
    if tickets > event["seats"]:
        raise HTTPException(409, f"Only {event['seats']} tickets left")
    if expected_price is not None and expected_price != event["price"]:
        raise HTTPException(409, "Price changed. Close and reopen to review the new price.")


class OrderRequest(BaseModel):
    tickets: Annotated[int, Field(strict=True, gt=0, le=1000000)]
    expected_price: int | None = None


@app.post("/api/events/{id}/order")
def create_order(id: int, req: OrderRequest, user=Depends(current)):
    """Create a pending order and return a payment QR. Does NOT deduct seats."""
    with database(True) as con:
        event=find_event(con,id)
        now=int(time.time())
        check_purchase(event,req.tickets,req.expected_price,now)
        token=make_token()
        expires=now+ORDER_TTL
        total=req.tickets*event["price"]
        con.execute(
            """INSERT INTO orders(token,email,event_id,tickets,unit_price,total,created,expires)
               VALUES(?,?,?,?,?,?,?,?)""",
            (token, user["email"], id, req.tickets, event["price"], total,
             int(time.time()), expires),
        )

    pay_link = pay_url(token)
    return {
        "order_token": token,
        "expires": expires,
        "total": total,
        "tickets": req.tickets,
        "unit_price": event["price"],
        "pay_url": pay_link,
        "pay_qr": qr_data_uri(pay_link),
    }


@app.post("/api/orders/{token}/confirm")
def confirm_order(token: str, user=Depends(current)):
    return settle_order(token,user["email"])


@app.post("/pay/{token}/confirm")
def confirm_scanned_demo(token: str):
    # Possession of the order-specific token authorises this demo action only.
    return settle_order(token)


def issue_booking(con, email, event, tickets, total):
    """Issue passes under the caller's validated inventory write transaction."""
    con.execute("UPDATE events SET seats=seats-? WHERE id=?", (tickets,event["id"]))
    booking = con.execute(
        "INSERT INTO bookings(email,event_id,tickets,total,booked) VALUES(?,?,?,?,?)",
        (email,event["id"],tickets,total,int(time.time())),
    )
    create_ticket_items(con,booking.lastrowid,tickets)
    return booking.lastrowid


def settle_order(token,owner=None):
    with database(True) as con:
        order = con.execute(
            "SELECT * FROM orders WHERE token=?", (token,)
        ).fetchone()
        if not order:
            raise HTTPException(404, "Order not found")
        if owner is not None and order["email"] != owner:
            raise HTTPException(403, "Access denied")

        # Idempotent: already confirmed
        if order["status"] == "confirmed" and order["booking_id"]:
            booking = con.execute(
                "SELECT * FROM bookings WHERE id=?", (order["booking_id"],)
            ).fetchone()
            return {"id": order["booking_id"], "total": booking["total"], "already_confirmed": True}

        if order["status"] == "cancelled":
            raise HTTPException(409, "This order was cancelled")
        if order["status"] != "pending":
            raise HTTPException(409, "Order cannot be confirmed")
        if int(time.time()) >= order["expires"]:
            raise HTTPException(409, "Order expired. Please start a new booking.")

        # Re-validate event
        event = con.execute(
            "SELECT * FROM events WHERE id=? AND archived=0", (order["event_id"],)
        ).fetchone()
        if not event:
            raise HTTPException(409, "Event no longer available")
        check_purchase(event,order["tickets"],order["unit_price"],int(time.time()))

        bid = issue_booking(con, order["email"], event, order["tickets"], order["total"])
        con.execute(
            "UPDATE orders SET status='confirmed', booking_id=? WHERE token=?",
            (bid, token),
        )
        return {"id": bid, "total": order["total"]}


@app.get("/api/orders/{token}")
def get_order(token: str, user=Depends(current)):
    """Poll order status."""
    with database() as con:
        order = con.execute(
            """SELECT o.*, e.name, e.venue, e.starts, e.picture, e.code, e.category
               FROM orders o JOIN events e ON o.event_id=e.id
               WHERE o.token=?""",
            (token,),
        ).fetchone()
    if not order:
        raise HTTPException(404, "Order not found")
    if order["email"] != user["email"]:
        raise HTTPException(403, "Access denied")
    now = int(time.time())
    status = order["status"]
    if status == "pending" and now >= order["expires"]:
        status = "expired"
    return {**dict(order), "status": status, "seconds_left": max(0, order["expires"] - now)}


# ── Demo payment page ─────────────────────────────────────────────────────────

@app.get("/pay/{token}", response_class=HTMLResponse)
def payment_page(token: str):
    """
    Mobile-friendly simulated payment page.
    Collects no money. Provides an explicit confirm action.
    """
    with database() as con:
        order = con.execute(
            """SELECT o.*, e.name, e.venue, e.starts, e.code, e.category
               FROM orders o JOIN events e ON o.event_id=e.id
               WHERE o.token=?""",
            (token,),
        ).fetchone()

    if not order:
        return HTMLResponse(_pay_page_error("Order not found."), status_code=404)

    now = int(time.time())
    if order["status"] == "confirmed":
        return HTMLResponse(_pay_page_done(order))
    if order["status"] in ("cancelled", "expired") or now >= order["expires"]:
        return HTMLResponse(_pay_page_error("This payment link has expired."), status_code=410)

    from datetime import datetime, timezone
    dt = datetime.fromtimestamp(order["starts"], tz=timezone(timedelta(hours=5,minutes=30))).strftime("%d %b %Y, %I:%M %p IST")
    seconds_left = max(0, order["expires"] - now)
    total_rs = order["total"] / 100
    unit_rs = order["unit_price"] / 100

    return HTMLResponse(_pay_page_form(token, order, dt, seconds_left, total_rs, unit_rs))


def _pay_page_form(token, order, dt, seconds_left, total_rs, unit_rs):
    confirm_url = f"/pay/{token}/confirm"
    return f"""<!doctype html><html lang="en"><head>
<meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Encore · Demo Payment</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
     background:#f7f5f0;display:flex;align-items:center;justify-content:center;
     min-height:100dvh;padding:20px}}
.card{{background:#fff;border-radius:24px;padding:32px 26px;max-width:400px;
       width:100%;box-shadow:0 8px 40px #0002}}
.demo-banner{{background:#fef9c3;border:1.5px solid #fde047;border-radius:12px;
              padding:10px 14px;font-size:13px;font-weight:600;color:#854d0e;
              margin-bottom:22px;display:flex;align-items:center;gap:8px}}
h1{{font-size:22px;font-weight:800;letter-spacing:-0.5px;margin-bottom:4px}}
.event-name{{font-size:18px;font-weight:700;margin:14px 0 4px}}
.meta{{font-size:13px;color:#6b6860;margin-bottom:16px}}
.summary{{background:#f7f5f0;border-radius:14px;padding:16px;margin-bottom:20px}}
.row{{display:flex;justify-content:space-between;font-size:14px;padding:4px 0}}
.row.total{{font-size:18px;font-weight:800;border-top:1.5px dashed #dad8d1;
            margin-top:8px;padding-top:12px}}
.timer{{text-align:center;font-size:13px;color:#6b6860;margin-bottom:18px}}
.timer span{{font-weight:700;color:#dc2626}}
.btn{{display:block;width:100%;padding:16px;border-radius:14px;border:none;
      font-size:16px;font-weight:700;cursor:pointer;text-align:center;
      font-family:inherit;transition:.15s}}
.btn-pay{{background:#16a34a;color:#fff;margin-bottom:10px}}
.btn-pay:hover{{background:#15803d}}
.btn-cancel{{background:#f0ede6;color:#6b6860}}
.btn-cancel:hover{{background:#e5e0d8}}
.brand{{text-align:center;margin-top:20px;font-size:12px;color:#aaa}}
.brand strong{{color:#ff602e;font-weight:900}}
#msg{{display:none;text-align:center;padding:14px;border-radius:12px;
      font-weight:600;margin-top:14px}}
</style><link rel="stylesheet" href="/scanner.css"></head><body>
<div class="card">
  <div class="demo-banner">⚠ DEMO — No real money will be charged</div>
  <h1>Complete payment</h1>
  <div class="event-name">{escape(order['name'])}</div>
  <div class="meta">{dt} · {escape(order['venue'])}</div>
  <div class="summary">
    <div class="row"><span>Tickets</span><span>{order['tickets']} × ₹{unit_rs:,.2f}</span></div>
    <div class="row"><span>Event code</span><span>{escape(order['code'])}</span></div>
    <div class="row total"><span>Total</span><span>₹{total_rs:,.2f}</span></div>
  </div>
  <div class="timer">Expires in <span id="t">{seconds_left}</span>s</div>
  <button class="btn btn-pay" onclick="pay()">✓ Confirm demo payment — ₹{total_rs:,.2f}</button>
  <button class="btn btn-cancel" onclick="window.close()">Cancel</button>
  <div id="msg"></div>
  <p class="brand">Powered by <strong>encore</strong> · Demo mode</p>
</div>
<script>
let s={seconds_left};
const t=document.getElementById('t');
const iv=setInterval(()=>{{s--;t.textContent=s;if(s<=0){{clearInterval(iv);location.reload();}}}},1000);
async function pay(){{
  const btn=document.querySelector('.btn-pay');
  btn.disabled=true;btn.textContent='Processing…';
  try{{
    const r=await fetch('{confirm_url}',{{method:'POST',headers:{{'Content-Type':'application/json'}}}});
    const d=await r.json();
    if(r.ok||d.already_confirmed){{
      clearInterval(iv);
      document.querySelector('.card').innerHTML=`
        <div style="text-align:center;padding:20px">
          <div style="font-size:56px;margin-bottom:16px">🎉</div>
          <h1 style="font-size:24px;margin-bottom:8px">Payment confirmed!</h1>
          <p style="color:#6b6860;margin-bottom:20px">Your booking is confirmed. Return to Encore to view your tickets.</p>
          <p style="font-size:12px;color:#aaa">Booking #${{String(d.id).padStart(5,'0')}}</p>
          <p class="brand" style="margin-top:16px;font-size:12px;color:#aaa">Powered by <strong style="color:#ff602e;font-weight:900">encore</strong></p>
        </div>`;
    }}else{{
      const msg=document.getElementById('msg');
      msg.style.display='block';msg.style.background='#fee2e2';msg.style.color='#dc2626';
      msg.textContent=d.detail||'Payment failed. Please try again.';
      btn.disabled=false;btn.textContent='✓ Confirm demo payment — ₹{total_rs:,.2f}';
    }}
  }}catch(e){{
    document.getElementById('msg').style.display='block';
    document.getElementById('msg').textContent='Network error. Please try again.';
    btn.disabled=false;btn.textContent='✓ Confirm demo payment — ₹{total_rs:,.2f}';
  }}
}}
</script></body></html>"""


def _pay_page_done(order):
    return f"""<!doctype html><html lang="en"><head>
<meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Encore · Payment Complete</title>
<style>*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,sans-serif;background:#f7f5f0;display:flex;
     align-items:center;justify-content:center;min-height:100dvh;padding:24px}}
.card{{background:#fff;border-radius:24px;padding:40px 28px;max-width:380px;
       width:100%;box-shadow:0 8px 40px #0002;text-align:center}}
.brand{{margin-top:24px;font-size:12px;color:#aaa}}
.brand strong{{color:#ff602e;font-weight:900}}</style><link rel="stylesheet" href="/scanner.css"></head>
<body><div class="card">
<div style="font-size:56px;margin-bottom:16px">✅</div>
<h1 style="font-size:24px;font-weight:800;margin-bottom:8px">Already confirmed</h1>
<p style="color:#6b6860">This order has already been paid. Return to Encore to view your tickets.</p>
<p class="brand">Powered by <strong>encore</strong></p>
</div></body></html>"""


def _pay_page_error(msg):
    return f"""<!doctype html><html lang="en"><head>
<meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Encore · Payment Error</title>
<style>*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,sans-serif;background:#f7f5f0;display:flex;
     align-items:center;justify-content:center;min-height:100dvh;padding:24px}}
.card{{background:#fff;border-radius:24px;padding:40px 28px;max-width:380px;
       width:100%;box-shadow:0 8px 40px #0002;text-align:center}}
.brand{{margin-top:24px;font-size:12px;color:#aaa}}
.brand strong{{color:#ff602e;font-weight:900}}</style><link rel="stylesheet" href="/scanner.css"></head>
<body><div class="card">
<div style="font-size:56px;margin-bottom:16px">❌</div>
<h1 style="font-size:24px;font-weight:800;margin-bottom:8px">Payment unavailable</h1>
<p style="color:#6b6860">{msg}</p>
<p class="brand">Powered by <strong>encore</strong></p>
</div></body></html>"""


# ── Event helpers ─────────────────────────────────────────────────────────────

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Quantity = Annotated[int, Field(strict=True, gt=0, le=1000000)]


class Details(BaseModel):
    name: Label
    venue: Label
    code: Label
    category: Label
    starts: AwareDatetime
    sale_opens: AwareDatetime | None = None
    price: int = Field(strict=True, ge=0, le=100000000)
    picture: str = Field(default="gig", pattern="^(gig|art|stage|theatre|talk|dj|jazz|sport)$")

    def values_for_db(self):
        d = self.model_dump() | {"starts": int(self.starts.timestamp())}
        d["sale_opens"] = int(self.sale_opens.timestamp()) if self.sale_opens else None
        return d

    @property
    def sale_opens_ts(self):
        return int(self.sale_opens.timestamp()) if self.sale_opens else None


class Event(Details):
    seats: int = Field(strict=True, ge=0, le=1000000)


class Addition(BaseModel):
    seats: Quantity


def find_event(con, id):
    row = con.execute("SELECT * FROM events WHERE id=? AND archived=0", (id,)).fetchone()
    if not row:
        raise HTTPException(404, "Event unavailable")
    return dict(row)


@contextmanager
def edit():
    try:
        with database(True) as con:
            yield con
    except sqlite3.IntegrityError:
        raise HTTPException(409, "That event code is already in use")


@app.post("/api/events")
def create(data: Event, admin=Depends(administrator)):
    if data.sale_opens_ts and data.sale_opens_ts >= int(data.starts.timestamp()):
        raise HTTPException(422, "Ticket sale must open before the event starts")
    with edit() as con:
        result = con.execute(
            """INSERT INTO events(name,venue,code,category,starts,price,picture,seats,sale_opens)
               VALUES(:name,:venue,:code,:category,:starts,:price,:picture,:seats,:sale_opens)""",
            data.values_for_db(),
        )
        return find_event(con, result.lastrowid)


@app.put("/api/events/{id}")
def update(id: int, data: Details, admin=Depends(administrator)):
    if data.sale_opens_ts and data.sale_opens_ts >= int(data.starts.timestamp()):
        raise HTTPException(422, "Ticket sale must open before the event starts")
    with edit() as con:
        con.execute(
            """UPDATE events SET name=:name,venue=:venue,code=:code,category=:category,
               starts=:starts,price=:price,picture=:picture,sale_opens=:sale_opens
               WHERE id=:id AND archived=0""",
            data.values_for_db() | {"id": id},
        )
        return find_event(con, id)


@app.delete("/api/events/{id}")
def remove(id: int, admin=Depends(administrator)):
    with database(True) as con:
        find_event(con, id)
        con.execute("UPDATE events SET archived=1 WHERE id=?", (id,))
        return {"deleted": True}


@app.post("/api/events/{id}/add-seats")
def add(id: int, data: Addition, admin=Depends(administrator)):
    with database(True) as con:
        con.execute(
            "UPDATE events SET seats=seats+? WHERE id=? AND archived=0",
            (data.seats, id),
        )
        return find_event(con, id)


@app.get("/api/events")
@app.get("/api/events/search")
def upcoming(
    name: str = "", venue: str = "", category: str = "",
    date_from: int = 0, date_to: int = 253402300799,
    min_price: int = 0, max_price: int = 100000000,
    user=Depends(current),
):
    with database() as con:
        rows = con.execute(
            """SELECT * FROM events WHERE archived=0 AND starts>? AND starts BETWEEN ? AND ?
               AND price BETWEEN ? AND ? AND instr(lower(name),lower(?))
               AND instr(lower(venue),lower(?))
               AND (?='' OR category=? COLLATE NOCASE) ORDER BY starts,id""",
            (time.time(), date_from, date_to, min_price, max_price,
             name.strip(), venue.strip(), category, category),
        )
        return [dict(row) for row in rows]


@app.get("/api/admin/events")
def admin_events(name: str = "", admin=Depends(administrator)):
    now = int(time.time())
    with database() as con:
        con.execute("BEGIN")
        # Global summary — independent of the name filter
        g = con.execute(
            """SELECT
                 COUNT(*) AS total_events,
                 SUM(CASE WHEN starts > ? THEN 1 ELSE 0 END) AS upcoming,
                 SUM(CASE WHEN starts > ? AND seats = 0 THEN 1 ELSE 0 END) AS sold_out
               FROM events WHERE archived=0""",
            (now, now),
        ).fetchone()
        # booking_value: all confirmed bookings ever, including those on archived events
        bv = con.execute(
            "SELECT COALESCE(SUM(total),0) AS booking_value FROM bookings WHERE status='confirmed'"
        ).fetchone()
        # confirmed_tickets: global count
        ct = con.execute(
            "SELECT COALESCE(SUM(tickets),0) AS confirmed_tickets FROM bookings WHERE status='confirmed'"
        ).fetchone()
        # Per-event list, filtered by name search
        rows = con.execute(
            """SELECT e.*,
                 COUNT(CASE WHEN b.status='confirmed' THEN 1 END) AS confirmed_bookings,
                 COALESCE(SUM(CASE WHEN b.status='confirmed' THEN b.tickets END),0) AS confirmed_tickets,
                 COALESCE(SUM(CASE WHEN b.status='confirmed' THEN b.total END),0) AS confirmed_revenue
               FROM events e LEFT JOIN bookings b ON b.event_id=e.id
               WHERE e.archived=0 AND instr(lower(e.name||e.code||e.venue),lower(?))
               GROUP BY e.id ORDER BY e.starts,e.id""",
            (name.strip(),),
        )
        events = [dict(row) for row in rows]
    return {
        "events": events,
        "summary": {
            "total_events": g["total_events"],
            "upcoming": g["upcoming"] or 0,
            "sold_out": g["sold_out"] or 0,
            "booking_value": bv["booking_value"],
            "confirmed_tickets": ct["confirmed_tickets"],
        },
    }


# ── Legacy direct booking (preserved for existing callers & tests) ────────────

class Order(BaseModel):
    expected_price: int | None = None
    tickets: Quantity


@app.post("/api/events/{id}/book")
def book(id: int, order: Order, user=Depends(current)):
    with database(True) as con:
        event = find_event(con, id)
        now = int(time.time())
        check_purchase(event,order.tickets,order.expected_price,now)
        total = order.tickets * event["price"]
        bid = issue_booking(con, user["email"], event, order.tickets, total)
        return {"id": bid, "total": total}


@app.post("/api/bookings/{id}/cancel")
def cancel(id: int, user=Depends(current)):
    with database(True) as con:
        row = con.execute(
            """SELECT b.*,e.starts FROM bookings b JOIN events e ON b.event_id=e.id
               WHERE b.id=?""",
            (id,),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Booking unavailable")
        if row["email"] != user["email"]:
            raise HTTPException(403, "Only the booking owner may cancel")
        if row["status"] != "confirmed" or row["starts"] <= time.time():
            raise HTTPException(409, "This booking can no longer be cancelled")
        con.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (id,))
        con.execute("UPDATE ticket_items SET status='cancelled' WHERE booking_id=?", (id,))
        con.execute(
            "UPDATE events SET seats=seats+? WHERE id=?",
            (row["tickets"], row["event_id"]),
        )
        return {"status": "cancelled"}


if Path("dist").exists():
    app.mount("/", StaticFiles(directory="dist", html=True))
