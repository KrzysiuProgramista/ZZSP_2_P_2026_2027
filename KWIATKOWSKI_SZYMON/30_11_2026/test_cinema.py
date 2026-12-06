from datetime import datetime, timedelta
from decimal import Decimal
import pytest
from cinema import Cinema


def test_add_showing():
    t0 = datetime(2026, 12, 10, 12, 0)
    c = Cinema()
    c.add_showing("S1", "Bajka", t0 + timedelta(hours=2), {"A1": "STD"}, {"STD": Decimal("20.00")})
    assert "S1" in c.showings

def test_available_seats():
    t0 = datetime(2026, 12, 10, 12, 0)
    c = Cinema()
    c.add_showing("S1", "Bajka", t0 + timedelta(hours=2), {"A1": "STD", "B1": "VIP"}, {"STD": Decimal("20.00"), "VIP": Decimal("30.00")})
    assert c.available_seats("S1", t0) == ["A1", "B1"]

def test_reserve_seats_and_price():
    t0 = datetime(2026, 12, 10, 12, 0)
    c = Cinema()
    c.add_showing("S1", "Bajka", t0 + timedelta(hours=2), {"A1": "STD", "B1": "VIP"}, {"STD": Decimal("20.00"), "VIP": Decimal("30.00")})
    b = c.reserve_seats("S1", "U1", ["A1", "B1"], now=t0)
    assert b["status"] == "HELD"
    assert b["price"] == Decimal("50.00")
    assert c.available_seats("S1", t0) == []

def test_hold_expires():
    t0 = datetime(2026, 12, 10, 12, 0)
    c = Cinema()
    c.add_showing("S1", "Bajka", t0 + timedelta(hours=2), {"A1": "STD"}, {"STD": Decimal("20.00")})
    b = c.reserve_seats("S1", "U1", ["A1"], now=t0, hold_minutes=10)
    assert c.expire_holds(t0 + timedelta(minutes=10)) == 1
    assert b["status"] == "EXPIRED"
    assert c.available_seats("S1", t0 + timedelta(minutes=10)) == ["A1"]

def test_confirm_booking():
    t0 = datetime(2026, 12, 10, 12, 0)
    c = Cinema()
    c.add_showing("S1", "Bajka", t0 + timedelta(hours=2), {"A1": "STD"}, {"STD": Decimal("20.00")})
    b = c.reserve_seats("S1", "U1", ["A1"], now=t0, hold_minutes=10)
    c.confirm_booking(b["id"], "PAY1", now=t0 + timedelta(minutes=2))
    assert b["status"] == "CONFIRMED"
    with pytest.raises(ValueError):
        c.confirm_booking(b["id"], "PAY2", now=t0 + timedelta(minutes=15))

def test_cancel_booking():
    t0 = datetime(2026, 12, 10, 12, 0)
    start = t0 + timedelta(hours=1)
    c = Cinema()
    c.add_showing("S1", "Bajka", start, {"A1": "STD"}, {"STD": Decimal("20.00")})
    b = c.reserve_seats("S1", "U1", ["A1"], now=t0)
    c.cancel_booking(b["id"], now=t0 + timedelta(minutes=10))
    assert b["status"] == "CANCELLED"
    assert c.available_seats("S1", t0) == ["A1"]

    b2 = c.reserve_seats("S1", "U2", ["A1"], now=t0)
    with pytest.raises(ValueError):
        c.cancel_booking(b2["id"], now=start)