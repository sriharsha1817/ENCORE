from datetime import datetime, timedelta, timezone


def _month_start(base: datetime, months_ahead: int) -> datetime:
    """Return the 1st of the month that is `months_ahead` calendar months from base."""
    month = base.month - 1 + months_ahead
    year = base.year + month // 12
    month = month % 12 + 1
    return base.replace(year=year, month=month, day=1, hour=18, minute=30, second=0, microsecond=0)


# (code, name, venue, category, price_rs, seats, picture,
#  event_day_offset_from_month_start, sale_opens_days_before_event | None)
SHOWS = [
    # ── Month +0 (current month) — already on sale ───────────────────────────
    ("ENC-101", "Blue Hour Jazz",        "The Piano Room, Hyderabad",    "Music",      599,  60,  "jazz",    5,  None),
    ("ENC-102", "Behind the Curtain",    "Ravindra Bharathi, Hyderabad", "Theatre",    350,  85,  "theatre", 12, None),
    # ── Month +1 ─────────────────────────────────────────────────────────────
    ("ENC-103", "City Cup Finals",       "Arena Park, Bengaluru",        "Sports",     450, 120,  "sport",   3,  30),
    ("ENC-104", "Afterglow",             "Hitex Grounds, Hyderabad",     "Music",      999,  42,  "dj",      10, None),
    ("ENC-105", "Design Assembly",       "Glasshouse, Mumbai",           "Conference", 1200, 30,  "art",     18, 14),
    # ── Month +2 ─────────────────────────────────────────────────────────────
    ("ENC-106", "Violet Frequency",      "Skyline Club, Pune",           "Music",      799,   0,  "stage",   6,  None),
    ("ENC-107", "Future of AI",          "Convention Hall, Chennai",     "Conference", 499,  75,  "talk",    14, 21),
    ("ENC-108", "Friends on Tour",       "Open Air Arena, Delhi",        "Music",      899, 130,  "gig",     22, None),
    # ── Month +3 ─────────────────────────────────────────────────────────────
    ("ENC-109", "Monsoon Melodies",      "Nehru Centre, Mumbai",         "Music",      650,  90,  "jazz",    8,  45),
    ("ENC-110", "Startup Summit",        "HICC, Hyderabad",              "Conference", 1500, 200, "talk",    15, 30),
    ("ENC-111", "Classical Nights",      "Chowdaiah Hall, Bengaluru",    "Music",      400,  55,  "theatre", 20, None),
    # ── Month +4 ─────────────────────────────────────────────────────────────
    ("ENC-112", "Neon Carnival",         "Mahalaxmi Racecourse, Mumbai", "Music",      1299, 500, "dj",      4,  60),
    ("ENC-113", "Art Biennale Preview",  "NGMA, New Delhi",              "Conference", 300, 150,  "art",     11, 21),
    ("ENC-114", "Pro Kabaddi Finale",    "Jawaharlal Nehru Stadium, Delhi","Sports",   550, 800,  "sport",   25, 45),
    # ── Month +5 ─────────────────────────────────────────────────────────────
    ("ENC-115", "Winter Unplugged",      "Siri Fort Auditorium, Delhi",  "Music",      750,  80,  "gig",     7,  60),
    ("ENC-116", "Tech Horizon 2026",     "Bombay Exhibition Centre",     "Conference", 2000, 300, "talk",    19, 90),
]


def populate(con):
    now = datetime.now(timezone.utc)
    base = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    existing_codes = {
        row[0]
        for row in con.execute("SELECT code FROM events").fetchall()
    }

    for (code, name, venue, category, price_rs, seats, picture,
         day_offset, sale_opens_days_before) in SHOWS:

        if code in existing_codes:
            continue  # idempotent — skip if already seeded

        # Determine which month bucket this event belongs to
        month_idx = int(code.split("-")[1]) - 101  # ENC-101→0, ENC-103→2 (month+1), etc.
        # Map codes to month offsets
        month_map = {
            "ENC-101": 0, "ENC-102": 0,
            "ENC-103": 1, "ENC-104": 1, "ENC-105": 1,
            "ENC-106": 2, "ENC-107": 2, "ENC-108": 2,
            "ENC-109": 3, "ENC-110": 3, "ENC-111": 3,
            "ENC-112": 4, "ENC-113": 4, "ENC-114": 4,
            "ENC-115": 5, "ENC-116": 5,
        }
        m_offset = month_map[code]
        month_base = _month_start(base, m_offset)
        event_dt = month_base + timedelta(days=day_offset)

        # Ensure event is in the future; if month+0 event has already passed, push to next month
        if event_dt <= now:
            event_dt = _month_start(base, m_offset + 1) + timedelta(days=day_offset)

        sale_opens_ts = None
        if sale_opens_days_before is not None:
            so = event_dt - timedelta(days=sale_opens_days_before)
            # If sale_opens is already in the past, set it to now+1h so it's open
            if so <= now:
                so = now + timedelta(hours=1)
            sale_opens_ts = int(so.timestamp())

        con.execute(
            """INSERT INTO events(code,name,venue,category,price,seats,picture,starts,sale_opens)
               VALUES(?,?,?,?,?,?,?,?,?)""",
            (code, name, venue, category, price_rs * 100, seats, picture,
             int(event_dt.timestamp()), sale_opens_ts),
        )
