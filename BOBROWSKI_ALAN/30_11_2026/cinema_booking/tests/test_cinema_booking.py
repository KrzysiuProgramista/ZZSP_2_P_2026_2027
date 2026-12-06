from datetime import datetime, timedelta
from decimal import Decimal
import pytest

from cinema_booking import (
    BookingStatus,
    CinemaBookingSystem,
    InvalidOperationError,
    NotFoundError,
    SeatUnavailableError,
    ValidationError,
)


def make_system_with_showing(
    starts_at: datetime | None = None,
) -> tuple[CinemaBookingSystem, datetime]:
    base_now = datetime(2026, 12, 10, 18, 0, 0)
    screening_time = starts_at or datetime(2026, 12, 10, 20, 0, 0)
    system = CinemaBookingSystem()
    system.add_showing(
        showing_id="S1",
        title="Arrival",
        starts_at=screening_time,
        seats={
            "A1": "STANDARD",
            "A2": "STANDARD",
            "B1": "PREMIUM",
            "B2": "PREMIUM",
        },
        prices={
            "STANDARD": Decimal("25.00"),
            "PREMIUM": Decimal("35.00"),
        },
    )
    return system, base_now


# --- A. Showing management ---


def test_create_showing_and_list_all_seats_available():
    system, now = make_system_with_showing()
    available = system.available_seats("S1", now=now)
    assert set(available) == {"A1", "A2", "B1", "B2"}


def test_reject_duplicate_showing_id():
    system, now = make_system_with_showing()
    with pytest.raises(ValidationError):
        system.add_showing(
            showing_id="S1",
            title="Duplicate Film",
            starts_at=now + timedelta(hours=3),
            seats={"A1": "STANDARD"},
            prices={"STANDARD": Decimal("20.00")},
        )


@pytest.mark.parametrize(
    ("title", "seats", "prices"),
    [
        ("", {"A1": "STANDARD"}, {"STANDARD": Decimal("20.00")}),
        ("   ", {"A1": "STANDARD"}, {"STANDARD": Decimal("20.00")}),
        ("Valid Title", {}, {"STANDARD": Decimal("20.00")}),
        ("Valid Title", {"A1": "VIP"}, {"STANDARD": Decimal("20.00")}),
        ("Valid Title", {"A1": "STANDARD"}, {}),
        ("Valid Title", {"A1": "STANDARD"}, {"STANDARD": Decimal("0.00")}),
        ("Valid Title", {"A1": "STANDARD"}, {"STANDARD": Decimal("-5.00")}),
    ],
)
def test_reject_invalid_showing_configurations(title, seats, prices):
    system = CinemaBookingSystem()
    now = datetime(2026, 12, 10, 18, 0, 0)
    with pytest.raises(ValidationError):
        system.add_showing(
            showing_id="S_BAD",
            title=title,
            starts_at=now + timedelta(hours=2),
            seats=seats,
            prices=prices,
        )


def test_available_seats_unknown_showing_raises():
    system, now = make_system_with_showing()
    with pytest.raises(NotFoundError):
        system.available_seats("NO_SUCH_SHOWING", now=now)