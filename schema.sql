CREATE TABLE IF NOT EXISTS users(
 email TEXT PRIMARY KEY, salt BLOB NOT NULL, hash BLOB NOT NULL, admin INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS events(
 id INTEGER PRIMARY KEY, code TEXT UNIQUE COLLATE NOCASE, name TEXT, venue TEXT,
 category TEXT, starts INTEGER, price INTEGER CHECK(price>=0), seats INTEGER CHECK(seats>=0),
 picture TEXT, archived INTEGER DEFAULT 0, sale_opens INTEGER
);
CREATE TABLE IF NOT EXISTS bookings(
 id INTEGER PRIMARY KEY, email TEXT REFERENCES users(email), event_id INTEGER REFERENCES events(id),
 tickets INTEGER CHECK(tickets>0), total INTEGER, booked INTEGER, status TEXT DEFAULT 'confirmed'
);
CREATE TABLE IF NOT EXISTS ticket_items(
 id INTEGER PRIMARY KEY,
 booking_id INTEGER NOT NULL REFERENCES bookings(id),
 token TEXT NOT NULL UNIQUE,
 status TEXT NOT NULL DEFAULT 'valid'
);
CREATE TABLE IF NOT EXISTS orders(
 id INTEGER PRIMARY KEY,
 token TEXT NOT NULL UNIQUE,
 email TEXT NOT NULL REFERENCES users(email),
 event_id INTEGER NOT NULL REFERENCES events(id),
 tickets INTEGER NOT NULL CHECK(tickets>0),
 unit_price INTEGER NOT NULL,
 total INTEGER NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending',
 created INTEGER NOT NULL,
 expires INTEGER NOT NULL,
 booking_id INTEGER REFERENCES bookings(id)
);
