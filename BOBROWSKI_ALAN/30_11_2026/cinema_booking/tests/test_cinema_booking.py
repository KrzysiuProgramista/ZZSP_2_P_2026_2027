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

# --- C. Confirmation and expiry (including boundaries) ---


def test_confirm_held_booking_one_second_before_expiry():
    system, now = make_system_with_showing()
    booking = system.reserve_seats("S1", "C1", ["A1"], now=now, hold_minutes=10)

    one_sec_before_expiry = booking.expires_at - timedelta(seconds=1)
    confirmed = system.confirm_booking(
        booking.booking_id,
        payment_reference="PAY-001",
        now=one_sec_before_expiry,
    )
    assert confirmed.status == BookingStatus.CONFIRMED
    assert confirmed.payment_reference == "PAY-001"
    assert "A1" not in system.available_seats("S1", now=one_sec_before_expiry)


@pytest.mark.parametrize("blank_ref", ["", "   "])
def test_confirm_requires_non_empty_payment_reference(blank_ref):
    system, now = make_system_with_showing()
    booking = system.reserve_seats("S1", "C1", ["A1"], now=now)
    with pytest.raises(ValidationError):
        system.confirm_booking(booking.booking_id, payment_reference=blank_ref, now=now)


def test_hold_expires_at_exact_expiry_boundary_and_releases_seat():
    system, now = make_system_with_showing()
    booking = system.reserve_seats("S1", "C1", ["A1"], now=now, hold_minutes=10)

    # Before expiry: 0 expired
    assert system.expire_holds(now=booking.expires_at - timedelta(seconds=1)) == 0
    assert booking.status == BookingStatus.HELD

    # At exact expiry boundary: expires and releases seat
    expired_count = system.expire_holds(now=booking.expires_at)
    assert expired_count == 1
    assert booking.status == BookingStatus.EXPIRED
    assert "A1" in system.available_seats("S1", now=booking.expires_at)


def test_confirm_at_or_after_expiry_fails_and_marks_expired():
    system, now = make_system_with_showing()
    booking = system.reserve_seats("S1", "C1", ["A1"], now=now, hold_minutes=10)

    after_expiry = booking.expires_at + timedelta(seconds=1)
    with pytest.raises(InvalidOperationError):
        system.confirm_booking(
            booking.booking_id,
            payment_reference="PAY-LATE",
            now=after_expiry,
        )
    assert booking.status == BookingStatus.EXPIRED
    assert "A1" in system.available_seats("S1", now=after_expiry)

# --- D. Cancellation & State transitions ---


def test_cancel_held_booking_before_screening_releases_seats():
    system, now = make_system_with_showing()
    booking = system.reserve_seats("S1", "C1", ["A1", "A2"], now=now)

    cancelled = system.cancel_booking(booking.booking_id, now=now + timedelta(minutes=2))
    assert cancelled.status == BookingStatus.CANCELLED
    assert set(system.available_seats("S1", now=now + timedelta(minutes=2))) == {
        "A1",
        "A2",
        "B1",
        "B2",
    }


def test_cancel_confirmed_booking_one_second_before_screening_starts():
    screening_start = datetime(2026, 12, 10, 20, 0, 0)
    system, now = make_system_with_showing(starts_at=screening_start)
    booking = system.reserve_seats("S1", "C1", ["B1"], now=now)
    system.confirm_booking(booking.booking_id, payment_reference="PAY-999", now=now)

    one_sec_before_start = screening_start - timedelta(seconds=1)
    cancelled = system.cancel_booking(booking.booking_id, now=one_sec_before_start)
    assert cancelled.status == BookingStatus.CANCELLED
    assert "B1" in system.available_seats("S1", now=one_sec_before_start)


@pytest.mark.parametrize("offset_seconds", [0, 1])
def test_cannot_cancel_at_or_after_screening_starts(offset_seconds):
    screening_start = datetime(2026, 12, 10, 20, 0, 0)
    system, now = make_system_with_showing(starts_at=screening_start)
    booking = system.reserve_seats("S1", "C1", ["A1"], now=now)
    system.confirm_booking(booking.booking_id, payment_reference="PAY-555", now=now)

    at_or_after_start = screening_start + timedelta(seconds=offset_seconds)
    with pytest.raises(InvalidOperationError):
        system.cancel_booking(booking.booking_id, now=at_or_after_start)
    assert booking.status == BookingStatus.CONFIRMED


def test_terminal_states_cannot_be_confirmed_or_cancelled():
    system, now = make_system_with_showing()

    # CANCELLED is terminal
    b1 = system.reserve_seats("S1", "C1", ["A1"], now=now)
    system.cancel_booking(b1.booking_id, now=now)
    with pytest.raises(InvalidOperationError):
        system.confirm_booking(b1.booking_id, payment_reference="PAY-1", now=now)
    with pytest.raises(InvalidOperationError):
        system.cancel_booking(b1.booking_id, now=now)

    # EXPIRED is terminal
    b2 = system.reserve_seats("S1", "C2", ["A2"], now=now, hold_minutes=10)
    later = b2.expires_at + timedelta(minutes=1)
    system.expire_holds(now=later)
    with pytest.raises(InvalidOperationError):
        system.confirm_booking(b2.booking_id, payment_reference="PAY-2", now=later)
    with pytest.raises(InvalidOperationError):
        system.cancel_booking(b2.booking_id, now=later)