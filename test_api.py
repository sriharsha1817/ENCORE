import os, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
import api, storage


class TicketTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        storage.DB = folder.name + "/test.sqlite"
        api.initialize("test-pass", sample=False)
        self.client = TestClient(api.app)
        self.credentials = {"email": "fan@example.org", "password": "test-pass"}
        self.user = self.auth("/register", self.credentials)
        self.admin = self.auth(
            "/login", dict(self.credentials, email="admin@encore.test", portal="admin")
        )

    def auth(self, path, data):
        response = self.client.post("/api/auth" + path, json=data)
        self.assertEqual(response.status_code, 200, response.text)
        return {"Authorization": "Bearer " + response.json()["token"]}

    # ── Test 1: Registration & login ─────────────────────────────────────────

    def test_registration_and_login(self):
        self.auth("/login", self.credentials)
        for path, changes, status in [
            ("register", {}, 409),
            ("login", {"password": "wrong-pass"}, 401),
            ("register", {"role": "admin"}, 422),
        ]:
            result = self.client.post(
                "/api/auth/" + path, json=self.credentials | changes
            )
            self.assertEqual(result.status_code, status)

    # ── Test 2: Portal-aware login ────────────────────────────────────────────

    def test_portal_login(self):
        # Admin cannot log in via customer portal
        r = self.client.post(
            "/api/auth/login",
            json={"email": "admin@encore.test", "password": "test-pass", "portal": "customer"},
        )
        self.assertEqual(r.status_code, 403)
        # Customer cannot log in via admin portal
        r = self.client.post(
            "/api/auth/login",
            json=self.credentials | {"portal": "admin"},
        )
        self.assertEqual(r.status_code, 403)
        # Self-registration as admin is forbidden
        r = self.client.post(
            "/api/auth/register",
            json={"email": "hacker@x.com", "password": "test-pass", "portal": "admin"},
        )
        self.assertEqual(r.status_code, 403)

    # ── Test 3: Private booking history ──────────────────────────────────────

    def test_private_history(self):
        for headers in [{}, {"Authorization": "Bearer invalid"}]:
            self.assertEqual(
                self.client.get("/api/bookings/me", headers=headers).status_code, 401
            )
        self.assertEqual(
            self.client.get("/api/bookings/me", headers=self.user).json(), []
        )

    # ── Test 4: Admin permissions ─────────────────────────────────────────────

    def test_permissions(self):
        for method, path, data in [
            ("post", "", self.event()),
            ("put", "/1", self.event()),
            ("delete", "/1", None),
            ("post", "/1/add-seats", {"seats": 2}),
        ]:
            self.call(path, data, 403, method, self.user)

    # ── Test 5: Event management CRUD ────────────────────────────────────────

    def test_management(self):
        self.call("", self.event())
        self.call("", self.event(code="show"), 409)
        self.call("", self.event(code="MORE"))
        self.call("/2", self.event(), 409, "put")
        self.call("/2", self.event(code="MORE", name="New"), method="put")
        self.call("/2/add-seats", {"seats": 0}, 422)
        self.call("/2/add-seats", {"seats": 3})
        self.call("/1", method="delete")
        self.assertEqual([(r["name"], r["seats"]) for r in self.events()], [("New", 5)])

    # ── Test 6: Search & filters ──────────────────────────────────────────────

    def test_filters(self):
        self.call("", self.event())
        self.call("", self.event(code="OLD", starts="2020-01-01T12:00:00Z"))
        self.assertEqual(len(self.events()), 1)
        self.assertEqual(
            len(
                self.events(
                    "/search?name=blue&venue=park&category=concert&min_price=12550&max_price=12550&date_from=0"
                )
            ),
            1,
        )
        for query in [
            "name=rock",
            "category=sports",
            "venue=city",
            "date_to=10",
            "min_price=13000",
            "max_price=12000",
        ]:
            self.assertEqual(self.events("/search?" + query), [])

    # ── Test 7: Invalid ticket counts ────────────────────────────────────────

    def test_invalid_counts(self):
        self.call("", self.event())
        for value in [0, -1, True, 1.5, None, "2", 3]:
            self.assertIn(self.book(value).status_code, [409, 422])
            self.assertEqual(self.events()[0]["seats"], 2)
        self.assertEqual(self.mine(), [])

    # ── Test 8: Full booking lifecycle ───────────────────────────────────────

    def test_lifecycle(self):
        self.call("", self.event())
        self.assertEqual(self.book(2).status_code, 200)
        self.assertEqual(self.events()[0]["seats"], 0)
        self.call("/1", self.event(price=500), method="put")
        self.assertEqual(self.mine()[0]["total"], 25100)
        self.assertEqual(self.mine(self.admin), [])
        self.assertEqual(self.cancel(self.admin).status_code, 403)
        self.assertEqual(self.cancel().status_code, 200)
        self.assertEqual(self.cancel().status_code, 409)
        self.assertEqual(self.mine()[0]["status"], "cancelled")
        self.assertEqual(self.events()[0]["seats"], 2)

    # ── Test 9: Past event booking blocked ───────────────────────────────────

    def test_past(self):
        self.call("", self.event())
        self.book()
        self.call("/1", self.event(starts="2020-01-01T00:00:00Z"), method="put")
        self.assertEqual(self.book().status_code, 409)
        self.assertEqual(self.cancel().status_code, 409)

    # ── Test 10: Last seat race condition ─────────────────────────────────────

    def test_last_seat(self):
        self.call("", self.event(seats=1))
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda _: self.book().status_code, range(2)))
        self.assertEqual(sorted(results), [200, 409])
        self.assertEqual(len(self.mine()), 1)

    # ── Test 11: Archive preserves history ───────────────────────────────────

    def test_archive(self):
        self.call("", self.event())
        self.book()
        self.call("/1", method="delete")
        self.assertEqual(self.book().status_code, 404)
        self.assertEqual(self.mine()[0]["name"], "Blue Hour")
        self.assertEqual(self.cancel().status_code, 200)

    # ── Test 12: Price change guard ───────────────────────────────────────────

    def test_changed_quote(self):
        self.call("", self.event())
        self.call("/1", self.event(price=15000), method="put")
        self.call(
            "/1/book", {"tickets": 1, "expected_price": 12550}, 409, headers=self.user
        )
        self.assertEqual(self.events()[0]["seats"], 2)

    # ── Test 13: Concurrent cancellation ─────────────────────────────────────

    def test_concurrent_cancel(self):
        self.call("", self.event())
        self.book()
        with ThreadPoolExecutor(2) as pool:
            codes = list(pool.map(lambda _: self.cancel().status_code, range(2)))
        self.assertEqual(sorted(codes), [200, 409])
        self.assertEqual(self.events()[0]["seats"], 2)

    # ── Test 14: Admin dashboard metrics ─────────────────────────────────────

    def test_admin_dashboard(self):
        # Non-admin cannot access dashboard
        r = self.client.get("/api/admin/events", headers=self.user)
        self.assertEqual(r.status_code, 403)

        self.call("", self.event())
        self.book(2)

        r = self.client.get("/api/admin/events", headers=self.admin)
        self.assertEqual(r.status_code, 200)
        data = r.json()

        self.assertIn("summary", data)
        self.assertIn("events", data)
        summary = data["summary"]
        self.assertEqual(summary["total_events"], 1)
        self.assertEqual(summary["upcoming"], 1)
        self.assertEqual(summary["sold_out"], 1)
        self.assertEqual(summary["booking_value"], 25100)  # 2 * 12550

        event_row = data["events"][0]
        self.assertEqual(event_row["confirmed_tickets"], 2)
        self.assertEqual(event_row["confirmed_revenue"], 25100)

        # Name/code/venue search filter
        r2 = self.client.get("/api/admin/events?name=blue", headers=self.admin)
        self.assertEqual(len(r2.json()["events"]), 1)
        r3 = self.client.get("/api/admin/events?name=xyz", headers=self.admin)
        self.assertEqual(len(r3.json()["events"]), 0)

    # ── Test 15: Individual tickets created on booking ──────────────────────

    def test_individual_tickets_created(self):
        self.call("", self.event(seats=5))
        bid = self.book(3).json()["id"]

        r = self.client.get(f"/api/bookings/{bid}/ticket", headers=self.user)
        self.assertEqual(r.status_code, 200)
        data = r.json()

        # Booking-level fields present
        self.assertEqual(data["tickets"], 3)
        self.assertEqual(data["name"], "Blue Hour")
        self.assertEqual(data["status"], "confirmed")

        # Exactly 3 individual ticket items
        items = data["ticket_items"]
        self.assertEqual(len(items), 3)

        # Each ticket has unique ID, token, index, QR and verify_url
        ids = [t["ticket_id"] for t in items]
        tokens = [t["token"] for t in items]
        self.assertEqual(len(set(ids)), 3)
        self.assertEqual(len(set(tokens)), 3)
        for i, t in enumerate(items):
            self.assertEqual(t["index"], i + 1)
            self.assertEqual(t["status"], "valid")
            self.assertIn("/verify/", t["verify_url"])
            self.assertTrue(t["qr"].startswith("data:image/png;base64,"))

    # ── Test 16: Ticket access control ───────────────────────────────────────

    def test_ticket_access_control(self):
        self.call("", self.event())
        bid = self.book(1).json()["id"]

        # Admin cannot view another user's ticket
        r = self.client.get(f"/api/bookings/{bid}/ticket", headers=self.admin)
        self.assertEqual(r.status_code, 403)

        # Non-existent booking returns 404
        r2 = self.client.get("/api/bookings/9999/ticket", headers=self.user)
        self.assertEqual(r2.status_code, 404)

        # Unauthenticated request returns 401
        r3 = self.client.get(f"/api/bookings/{bid}/ticket")
        self.assertEqual(r3.status_code, 401)

    # ── Test 17: Cancel invalidates all ticket items ──────────────────────────

    def test_cancel_invalidates_tickets(self):
        self.call("", self.event(seats=5))
        bid = self.book(3).json()["id"]

        # All tickets valid before cancel
        before = self.client.get(f"/api/bookings/{bid}/ticket", headers=self.user).json()
        self.assertTrue(all(t["status"] == "valid" for t in before["ticket_items"]))

        # Cancel the booking
        self.assertEqual(self.cancel().status_code, 200)

        # All tickets now cancelled
        after = self.client.get(f"/api/bookings/{bid}/ticket", headers=self.user).json()
        self.assertTrue(all(t["status"] == "cancelled" for t in after["ticket_items"]))

        # Seats restored
        self.assertEqual(self.events()[0]["seats"], 5)

        # Cannot cancel twice
        self.assertEqual(self.cancel().status_code, 409)

    # ── Test 18: Public verify endpoint ──────────────────────────────────────

    def test_verify_endpoint(self):
        self.call("", self.event())
        bid = self.book(1).json()["id"]
        ticket_data = self.client.get(f"/api/bookings/{bid}/ticket", headers=self.user).json()
        token = ticket_data["ticket_items"][0]["token"]

        # Valid token returns 200 HTML with VALID
        r = self.client.get(f"/verify/{token}")
        self.assertEqual(r.status_code, 200)
        self.assertIn("VALID", r.text)
        self.assertIn("Blue Hour", r.text)

        # After cancel, token shows CANCELLED
        self.cancel()
        r2 = self.client.get(f"/verify/{token}")
        self.assertEqual(r2.status_code, 200)
        self.assertIn("CANCELLED", r2.text)

        # Unknown token returns 404
        r3 = self.client.get("/verify/nonexistenttoken123")
        self.assertEqual(r3.status_code, 404)

    # ── Test 19: Order creation ─────────────────────────────────────────────

    def test_order_create(self):
        self.call("", self.event())

        # Valid order returns token, QR and expiry
        r = self.client.post("/api/events/1/order",
            json={"tickets": 1, "expected_price": 12550}, headers=self.user)
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertIn("order_token", d)
        self.assertIn("pay_qr", d)
        self.assertTrue(d["pay_qr"].startswith("data:image/png;base64,"))
        self.assertEqual(d["total"], 12550)
        self.assertIn("/pay/", d["pay_url"])

        # Seats NOT deducted yet
        self.assertEqual(self.events()[0]["seats"], 2)

        # Over-seat order rejected
        r2 = self.client.post("/api/events/1/order",
            json={"tickets": 3}, headers=self.user)
        self.assertEqual(r2.status_code, 409)

    # ── Test 20: Order confirm is atomic and idempotent ───────────────────────

    def test_order_confirm(self):
        self.call("", self.event())
        token = self.client.post("/api/events/1/order",
            json={"tickets": 2}, headers=self.user).json()["order_token"]

        # Confirm deducts seats and creates booking
        r = self.client.post(f"/api/orders/{token}/confirm", headers=self.user)
        self.assertEqual(r.status_code, 200)
        bid = r.json()["id"]
        self.assertEqual(self.events()[0]["seats"], 0)

        # Idempotent: second confirm returns same booking
        r2 = self.client.post(f"/api/orders/{token}/confirm", headers=self.user)
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.json()["id"], bid)
        self.assertEqual(self.events()[0]["seats"], 0)  # seats not double-deducted

        # Booking appears in history
        self.assertEqual(len(self.mine()), 1)

    # ── Test 21: Expired order leaves inventory unchanged ─────────────────────

    def test_order_expired(self):
        import storage as _storage
        self.call("", self.event())
        token = self.client.post("/api/events/1/order",
            json={"tickets": 1}, headers=self.user).json()["order_token"]

        # Manually expire the order
        import sqlite3 as _sq
        con = _sq.connect(_storage.DB)
        con.execute("UPDATE orders SET expires=1 WHERE token=?", (token,))
        con.commit(); con.close()

        r = self.client.post(f"/api/orders/{token}/confirm", headers=self.user)
        self.assertEqual(r.status_code, 409)
        self.assertIn("expired", r.json()["detail"].lower())

        # Seats unchanged
        self.assertEqual(self.events()[0]["seats"], 2)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def event(self, **changes):
        return (
            dict(
                code="SHOW",
                name="Blue Hour",
                venue="Park",
                category="Concert",
                price=12550,
                seats=2,
                starts=(datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
            )
            | changes
        )

    def call(self, path="", data=None, status=200, method="post", headers=None):
        response = self.client.request(
            method, "/api/events" + path, json=data, headers=headers or self.admin
        )
        self.assertEqual(response.status_code, status, response.text)
        return response.json()

    def events(self, path=""):
        return self.call(path, method="get", headers=self.user)

    def book(self, n=1):
        return self.client.post(
            "/api/events/1/book", json={"tickets": n}, headers=self.user
        )

    def cancel(self, headers=None):
        return self.client.post("/api/bookings/1/cancel", headers=headers or self.user)

    def mine(self, headers=None):
        return self.client.get("/api/bookings/me", headers=headers or self.user).json()

    def test_demo_scan_and_retry(self):
        self.call("", self.event())
        order=self.call("/1/order", {"tickets":2},headers=self.user)
        path="/pay/"+order["order_token"]+"/confirm"
        with ThreadPoolExecutor(2) as pool:
            replies=list(pool.map(lambda _: self.client.post(path),range(2)))
        self.assertEqual([r.status_code for r in replies],[200,200])
        self.assertEqual(replies[0].json()["id"], replies[1].json()["id"])
        self.assertEqual(self.events()[0]["seats"],0)

    def test_sale_postponed_during_checkout(self):
        self.call("", self.event())
        order=self.call("/1/order",{"tickets":1},headers=self.user)
        self.call("/1", self.event(sale_opens=(datetime.now(timezone.utc)+timedelta(hours=5)).isoformat()),method="put")
        self.assertEqual(self.client.post("/api/orders/"+order["order_token"]+"/confirm",headers=self.user).status_code,409)
        self.assertEqual(self.events()[0]["seats"],2)

    def test_upgrade_legacy_schema_and_cancelled_passes(self):
        self.call("",self.event())
        self.book(2)
        self.cancel()
        with storage.database(True) as con:
            con.execute("DROP TABLE ticket_items")
            con.execute("ALTER TABLE events DROP COLUMN sale_opens")
        api.initialize(sample=False)
        passes=self.client.get("/api/bookings/1/ticket",headers=self.user).json()["ticket_items"]
        self.assertEqual([t["status"] for t in passes],["cancelled","cancelled"])
        api.initialize(sample=False)
        again=self.client.get("/api/bookings/1/ticket",headers=self.user).json()["ticket_items"]
        self.assertEqual(passes,again)
        self.call("",self.event(code="NEW"))

    def test_empty_report(self):
        report=self.client.get("/api/admin/events",headers=self.admin).json()["summary"]
        self.assertEqual(set(report.values()),{0})

    def test_three_seats_have_stable_individual_ids(self):
        self.call("", self.event(seats=3))
        self.book(3)
        def passes():
            return self.client.get("/api/bookings/1/ticket", headers=self.user).json()["ticket_items"]
        original=passes()
        self.assertEqual(len({t["ticket_id"] for t in original}),3)
        self.assertEqual(len({t["verify_url"] for t in original}),3)
        api.initialize(sample=False)
        self.assertEqual(original,passes())

    def test_competing_orders_cannot_oversell(self):
        self.call("",self.event(seats=1))
        tokens=[self.call("/1/order",{"tickets":1},headers=self.user)["order_token"] for _ in range(2)]
        with ThreadPoolExecutor(2) as pool:
            codes=list(pool.map(lambda token:self.client.post("/pay/"+token+"/confirm").status_code,tokens))
        self.assertEqual(sorted(codes),[200,409])
        self.assertEqual(len(self.mine()),1)
        self.assertEqual(self.events()[0]["seats"],0)

    def test_order_status_and_public_receipt(self):
        self.call("",self.event(name="Music & Art"))
        order=self.call("/1/order",{"tickets":1},headers=self.user)
        token=order["order_token"]
        path="/api/orders/"+token
        self.assertEqual(self.client.get(path,headers=self.admin).status_code,403)
        self.assertEqual(self.client.get(path,headers=self.user).json()["status"],"pending")
        self.assertIn("125.50", self.client.get("/pay/"+token).text)
        self.client.post("/pay/"+token+"/confirm")
        self.assertEqual(self.client.get(path,headers=self.user).json()["status"],"confirmed")
        self.assertIn("Already confirmed",self.client.get("/pay/"+token).text)
        ticket=self.client.get("/api/bookings/1/ticket",headers=self.user).json()["ticket_items"][0]
        verification=self.client.get("/verify/"+ticket["token"]).text
        self.assertIn("Music &amp; Art",verification)
        self.assertNotIn(self.credentials["email"],verification)
