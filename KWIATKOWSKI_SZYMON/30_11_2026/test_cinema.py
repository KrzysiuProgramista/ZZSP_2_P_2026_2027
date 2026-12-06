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