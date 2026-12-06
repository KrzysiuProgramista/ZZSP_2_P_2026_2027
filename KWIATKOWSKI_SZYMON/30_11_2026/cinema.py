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
