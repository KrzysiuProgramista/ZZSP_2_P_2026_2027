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

# --- B. Seat reservation & Money ---


def test_reserve_single_seat_creates_held_booking_and_default_expiry():
    system, now = make_system_with_showing()
    booking = system.reserve_seats(
        showing_id="S1",
        customer_id="C1",
        seat_ids=["A1"],
        now=now,
    )
    assert booking.status == BookingStatus.HELD
    assert booking.customer_id == "C1"
    assert booking.seat_ids == ["A1"]
    assert booking.total == Decimal("25.00")
    assert isinstance(booking.total, Decimal)
    assert booking.expires_at == now + timedelta(minutes=10)
    assert "A1" not in system.available_seats("S1", now=now)


def test_reserve_multiple_seats_calculates_category_total():
    system, now = make_system_with_showing()
    booking = system.reserve_seats(
        showing_id="S1",
        customer_id="C2",
        seat_ids=["A1", "B1", "B2"],
        now=now,
        hold_minutes=15,
    )
    assert booking.total == Decimal("25.00") + Decimal("35.00") + Decimal("35.00")
    assert booking.total == Decimal("95.00")
    assert booking.expires_at == now + timedelta(minutes=15)
    assert set(system.available_seats("S1", now=now)) == {"A2"}


def test_reserve_all_seats_leaves_none_available():
    system, now = make_system_with_showing()
    system.reserve_seats("S1", "C1", ["A1", "A2", "B1", "B2"], now=now)
    assert system.available_seats("S1", now=now) == []


@pytest.mark.parametrize(
    ("customer_id", "seat_ids"),
    [
        ("", ["A1"]),
        ("   ", ["A1"]),
        ("C1", []),
        ("C1", ["A1", "A1"]),
        ("C1", ["Z9"]),
    ],
)
def test_reject_invalid_reservation_requests(customer_id, seat_ids):
    system, now = make_system_with_showing()
    with pytest.raises(ValidationError):
        system.reserve_seats(
            showing_id="S1",
            customer_id=customer_id,
            seat_ids=seat_ids,
            now=now,
        )


def test_reserve_unknown_showing_raises():
    system, now = make_system_with_showing()
    with pytest.raises(NotFoundError):
        system.reserve_seats("UNKNOWN", "C1", ["A1"], now=now)


def test_reservation_is_atomic_when_one_seat_is_unavailable():
    system, now = make_system_with_showing()
    system.reserve_seats("S1", "C1", ["B1"], now=now)

    with pytest.raises(SeatUnavailableError):
        system.reserve_seats("S1", "C2", ["A1", "A2", "B1"], now=now)

    # Neither A1 nor A2 should have been held by C2
    assert set(system.available_seats("S1", now=now)) == {"A1", "A2", "B2"}


def test_prevent_double_booking_across_customers():
    system, now = make_system_with_showing()
    system.reserve_seats("S1", "C1", ["A1"], now=now)

    with pytest.raises(SeatUnavailableError):
        system.reserve_seats("S1", "C2", ["A1"], now=now)