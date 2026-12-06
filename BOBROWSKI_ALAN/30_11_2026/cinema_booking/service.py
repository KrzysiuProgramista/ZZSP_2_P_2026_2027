from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
from uuid import uuid4


class BookingStatus(str, Enum):
    HELD = "HELD"
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


class CinemaBookingError(Exception):
    """Base error for cinema booking domain errors."""


class ValidationError(CinemaBookingError):
    """Raised when input data or request arguments are invalid."""


class NotFoundError(CinemaBookingError):
    """Raised when a referenced showing or booking does not exist."""


class SeatUnavailableError(CinemaBookingError):
    """Raised when one or more requested seats are not available."""


class InvalidOperationError(CinemaBookingError):
    """Raised when an operation violates state transition or time rules."""


@dataclass
class Showing:
    showing_id: str
    title: str
    starts_at: datetime
    seats: dict[str, str]
    prices: dict[str, Decimal]


@dataclass
class Booking:
    booking_id: str
    showing_id: str
    customer_id: str
    seat_ids: list[str]
    total: Decimal
    status: BookingStatus
    created_at: datetime
    expires_at: datetime
    payment_reference: str | None = field(default=None)


class CinemaBookingSystem:
    def __init__(self) -> None:
        self._showings: dict[str, Showing] = {}
        self._bookings: dict[str, Booking] = {}

    def add_showing(
        self,
        showing_id: str,
        title: str,
        starts_at: datetime,
        seats: dict[str, str],
        prices: dict[str, Decimal],
    ) -> Showing:
        if not showing_id or not showing_id.strip():
            raise ValidationError("Showing ID must be non-empty.")
        if showing_id in self._showings:
            raise ValidationError(f"Showing '{showing_id}' already exists.")
        if not title or not title.strip():
            raise ValidationError("Film title must be non-empty.")
        if not seats:
            raise ValidationError("Seat map must not be empty.")
        if not prices:
            raise ValidationError("Category prices must not be empty.")

        for category, price in prices.items():
            if not isinstance(price, Decimal) or price <= Decimal("0.00"):
                raise ValidationError(f"Invalid price for category '{category}'.")

        for seat_id, category in seats.items():
            if not seat_id or not seat_id.strip():
                raise ValidationError("Seat ID must be non-empty.")
            if category not in prices:
                raise ValidationError(
                    f"Seat '{seat_id}' has category '{category}' without a configured price."
                )

        showing = Showing(
            showing_id=showing_id,
            title=title.strip(),
            starts_at=starts_at,
            seats=dict(seats),
            prices=dict(prices),
        )
        self._showings[showing_id] = showing
        return showing

    def expire_holds(self, now: datetime) -> int:
        expired_count = 0
        for booking in self._bookings.values():
            if booking.status == BookingStatus.HELD and now >= booking.expires_at:
                booking.status = BookingStatus.EXPIRED
                expired_count += 1
        return expired_count

    def available_seats(self, showing_id: str, now: datetime) -> list[str]:
        showing = self._get_showing(showing_id)
        self.expire_holds(now)

        unavailable: set[str] = set()
        for booking in self._bookings.values():
            if booking.showing_id == showing_id and booking.status in {
                BookingStatus.HELD,
                BookingStatus.CONFIRMED,
            }:
                unavailable.update(booking.seat_ids)

        return [seat_id for seat_id in showing.seats if seat_id not in unavailable]

    def reserve_seats(
        self,
        showing_id: str,
        customer_id: str,
        seat_ids: list[str],
        now: datetime,
        hold_minutes: int = 10,
    ) -> Booking:
        showing = self._get_showing(showing_id)
        if not customer_id or not customer_id.strip():
            raise ValidationError("Customer ID must be non-empty.")
        if not seat_ids:
            raise ValidationError("At least one seat must be requested.")
        if len(set(seat_ids)) != len(seat_ids):
            raise ValidationError("Duplicate seat IDs in a single request are not allowed.")
        if hold_minutes <= 0:
            raise ValidationError("Hold duration must be positive.")

        for seat_id in seat_ids:
            if seat_id not in showing.seats:
                raise ValidationError(f"Seat '{seat_id}' does not exist in showing '{showing_id}'.")

        currently_available = set(self.available_seats(showing_id, now))
        for seat_id in seat_ids:
            if seat_id not in currently_available:
                raise SeatUnavailableError(f"Seat '{seat_id}' is not available.")

        total = sum(
            (showing.prices[showing.seats[seat_id]] for seat_id in seat_ids),
            start=Decimal("0.00"),
        )
        booking = Booking(
            booking_id=str(uuid4()),
            showing_id=showing_id,
            customer_id=customer_id.strip(),
            seat_ids=list(seat_ids),
            total=total,
            status=BookingStatus.HELD,
            created_at=now,
            expires_at=now + timedelta(minutes=hold_minutes),
        )
        self._bookings[booking.booking_id] = booking
        return booking

    def confirm_booking(
        self,
        booking_id: str,
        payment_reference: str,
        now: datetime,
    ) -> Booking:
        booking = self._get_booking(booking_id)
        if not payment_reference or not payment_reference.strip():
            raise ValidationError("Payment reference must be non-empty.")

        self.expire_holds(now)

        if booking.status == BookingStatus.EXPIRED:
            raise InvalidOperationError("Cannot confirm an expired booking.")
        if booking.status == BookingStatus.CANCELLED:
            raise InvalidOperationError("Cannot confirm a cancelled booking.")
        if booking.status == BookingStatus.CONFIRMED:
            raise InvalidOperationError("Booking is already confirmed.")

        if now >= booking.expires_at:
            booking.status = BookingStatus.EXPIRED
            raise InvalidOperationError("Hold has expired and cannot be confirmed.")

        booking.status = BookingStatus.CONFIRMED
        booking.payment_reference = payment_reference.strip()
        return booking

    def cancel_booking(self, booking_id: str, now: datetime) -> Booking:
        booking = self._get_booking(booking_id)
        showing = self._get_showing(booking.showing_id)

        self.expire_holds(now)

        if booking.status in {BookingStatus.CANCELLED, BookingStatus.EXPIRED}:
            raise InvalidOperationError(
                f"Booking in terminal state '{booking.status.value}' cannot be cancelled."
            )
        if now >= showing.starts_at:
            raise InvalidOperationError("Cannot cancel a booking at or after screening start.")

        booking.status = BookingStatus.CANCELLED
        return booking

    def _get_showing(self, showing_id: str) -> Showing:
        if showing_id not in self._showings:
            raise NotFoundError(f"Showing '{showing_id}' not found.")
        return self._showings[showing_id]

    def _get_booking(self, booking_id: str) -> Booking:
        if booking_id not in self._bookings:
            raise NotFoundError(f"Booking '{booking_id}' not found.")
        return self._bookings[booking_id]