"""Интеграционный тест book_room на реальной базе PostgreSQL.

Сценарий: в тестовую транзакцию добавляется комната, затем book_room вызывается
с настоящими RoomRepository и BookingRepository. После этого запись читается
из таблицы bookings обычным запросом и сверяются room_id, start_time и end_time.
Тест не оставляет следов: фикстура db_session откатывает транзакцию.

Нужны поднятый стек (docker compose up -d --wait) и переменная TEST_DATABASE_URL.
"""

from datetime import datetime

import pytest

from app.models import Booking, Room
from app.repositories import BookingRepository, RoomRepository
from app.service import book_room

pytestmark = pytest.mark.integration


def test_book_room_persists_booking_in_database(db_session):
    room = Room(name="Тестовая комната", capacity=4)
    db_session.add(room)
    db_session.flush()  # получаем id, не фиксируя транзакцию

    start = datetime(2030, 1, 15, 10, 0)
    end = datetime(2030, 1, 15, 11, 0)

    book_room(
        room.id,
        "Анна",
        start,
        end,
        RoomRepository(db_session),
        BookingRepository(db_session),
    )

    stored = db_session.query(Booking).filter(Booking.room_id == room.id).all()

    assert len(stored) == 1
    assert stored[0].room_id == room.id
    assert stored[0].start_time == start
    assert stored[0].end_time == end
