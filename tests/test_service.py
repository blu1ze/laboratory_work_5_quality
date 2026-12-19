"""Доменные тесты book_room (юнит-уровень, без базы и без Docker).

Какие границы покрыты. Существующее бронирование: 10:00-11:00.
Интервалы считаются полуоткрытыми [start, end), поэтому касание границ не конфликт.

| Интервал      | Случай                                     | Результат   |
|---------------|--------------------------------------------|-------------|
| 09:00-10:00   | примыкает слева (конец == начало)          | бронь есть  |
| 11:00-12:00   | примыкает справа (начало == конец)         | бронь есть  |
| 10:30-11:30   | частичное пересечение справа               | ValueError  |
| 09:30-10:30   | частичное пересечение слева                | ValueError  |
| 10:00-11:00   | точное совпадение                          | ValueError  |
| 09:00-12:00   | новый интервал накрывает существующий      | ValueError  |
| 10:15-10:45   | новый интервал внутри существующего        | ValueError  |

Дополнительно: несуществующая комната (LookupError), start >= end (ValueError).
В негативных случаях список бронирований сравнивается до и после вызова.
"""

from datetime import datetime

import pytest

from app.models import Booking
from app.service import book_room

pytestmark = pytest.mark.unit


def at(hour: int, minute: int = 0) -> datetime:
    return datetime(2030, 1, 15, hour, minute)


def test_book_room_success_adds_booking(fake_rooms, fake_bookings):
    booking = book_room(1, "Анна", at(10), at(11), fake_rooms, fake_bookings)

    assert fake_bookings.added == [booking]
    assert booking.room_id == 1
    assert booking.organizer == "Анна"
    assert (booking.start_time, booking.end_time) == (at(10), at(11))


def test_book_room_unknown_room_raises_lookup_error(fake_rooms, fake_bookings):
    before = list(fake_bookings.added)

    with pytest.raises(LookupError):
        book_room(999, "Анна", at(10), at(11), fake_rooms, fake_bookings)

    assert fake_bookings.added == before


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (at(11), at(10)),  # начало позже конца
        (at(10), at(10)),  # нулевая длительность
    ],
)
def test_book_room_start_not_before_end_raises_value_error(start, end, fake_rooms, fake_bookings):
    before = list(fake_bookings.added)

    with pytest.raises(ValueError):
        book_room(1, "Анна", start, end, fake_rooms, fake_bookings)

    assert fake_bookings.added == before


@pytest.fixture
def booked_10_to_11(fake_bookings) -> Booking:
    existing = Booking(
        id=100, room_id=1, organizer="Борис", start_time=at(10), end_time=at(11)
    )
    fake_bookings.added.append(existing)
    return existing


@pytest.mark.parametrize(
    ("start", "end"),
    [
        pytest.param(at(9), at(10), id="adjacent-left"),
        pytest.param(at(11), at(12), id="adjacent-right"),
    ],
)
def test_adjacent_intervals_are_allowed(start, end, booked_10_to_11, fake_rooms, fake_bookings):
    booking = book_room(1, "Анна", start, end, fake_rooms, fake_bookings)

    assert fake_bookings.added == [booked_10_to_11, booking]


@pytest.mark.parametrize(
    ("start", "end"),
    [
        pytest.param(at(10, 30), at(11, 30), id="partial-right"),
        pytest.param(at(9, 30), at(10, 30), id="partial-left"),
        pytest.param(at(10), at(11), id="exact-match"),
        pytest.param(at(9), at(12), id="covers-existing"),
        pytest.param(at(10, 15), at(10, 45), id="inside-existing"),
    ],
)
def test_overlapping_intervals_are_rejected(start, end, booked_10_to_11, fake_rooms, fake_bookings):
    before = list(fake_bookings.added)

    with pytest.raises(ValueError):
        book_room(1, "Анна", start, end, fake_rooms, fake_bookings)

    assert fake_bookings.added == before
