from datetime import datetime

from extensions import db
from models.reservation import Reservation


def get_reservation_by_customer(last_name: str, first_name: str, phone: str):
    if not last_name or not first_name or not phone:
        return None

    return (
        Reservation.query
        .filter_by(
            last_name=last_name.strip(),
            first_name=first_name.strip(),
            phone=phone.strip(),
        )
        .first()
    )


def get_reservation_by_id(reservation_id: int):
    return Reservation.query.get(reservation_id)


def update_reservation(reservation: Reservation, data: dict) -> Reservation:
    reservation.car_id = int(data["car_id"])
    reservation.reservation_date = datetime.strptime(data["reservation_date"], "%Y-%m-%d").date()
    reservation.reservation_time = data["reservation_time"]
    db.session.commit()
    return reservation


def delete_reservation(reservation: Reservation) -> None:
    if reservation is None:
        return

    db.session.delete(reservation)
    db.session.commit()
