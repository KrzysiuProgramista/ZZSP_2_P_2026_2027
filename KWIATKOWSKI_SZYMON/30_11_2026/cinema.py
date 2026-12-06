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