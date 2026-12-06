from datetime import datetime, timedelta
from decimal import Decimal


class Cinema:
    def __init__(self):
        self.showings = {}
        self.bookings = {}
        self.last_id = 0

    def add_showing(self, showing_id, title, starts_at, seats, prices):
        if not showing_id or not title or not seats or not prices:
            raise ValueError("Brakuje danych")
        if showing_id in self.showings:
            raise ValueError("Taki seans już jest")
        for cat in seats.values():
            if cat not in prices:
                raise ValueError("Brak ceny")
        self.showings[showing_id] = {
            "title": title,
            "starts_at": starts_at,
            "seats": seats,
            "prices": prices,
        }

    def expire_holds(self, now):
        count = 0
        for b in self.bookings.values():
            if b["status"] == "HELD" and now >= b["expires_at"]:
                b["status"] = "EXPIRED"
                count += 1
        return count

    def available_seats(self, showing_id, now):
        self.expire_holds(now)
        busy = []
        for b in self.bookings.values():
            if b["showing_id"] == showing_id and b["status"] in ("HELD", "CONFIRMED"):
                busy.extend(b["seats"])
        return [s for s in self.showings[showing_id]["seats"] if s not in busy]

    def reserve_seats(self, showing_id, customer_id, seat_ids, now, hold_minutes=10):
        if not customer_id or not seat_ids or len(seat_ids) != len(set(seat_ids)):
            raise ValueError("Zła rezerwacja")
        showing = self.showings[showing_id]
        free = self.available_seats(showing_id, now)
        for s in seat_ids:
            if s not in showing["seats"] or s not in free:
                raise ValueError("Miejsce niedostępne")
        total = sum((showing["prices"][showing["seats"][s]] for s in seat_ids), Decimal("0.00"))
        self.last_id += 1
        bid = f"B{self.last_id}"
        self.bookings[bid] = {
            "id": bid,
            "showing_id": showing_id,
            "customer_id": customer_id,
            "seats": list(seat_ids),
            "price": total,
            "status": "HELD",
            "expires_at": now + timedelta(minutes=hold_minutes),
            "pay_ref": None,
        }
        return self.bookings[bid]

    def confirm_booking(self, booking_id, payment_ref, now):
        if not payment_ref:
            raise ValueError("Brak płatności")
        self.expire_holds(now)
        b = self.bookings[booking_id]
        if b["status"] != "HELD":
            raise ValueError("Nie można potwierdzić")
        b["status"] = "CONFIRMED"
        b["pay_ref"] = payment_ref
        return b

    def cancel_booking(self, booking_id, now):
        self.expire_holds(now)
        b = self.bookings[booking_id]
        if now >= self.showings[b["showing_id"]]["starts_at"]:
            raise ValueError("Film już się zaczął")
        if b["status"] not in ("HELD", "CONFIRMED"):
            raise ValueError("Nie można anulować")
        b["status"] = "CANCELLED"
        return b
