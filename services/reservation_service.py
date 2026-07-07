from extensions import db
from models.car import Car
from models.reservation import Reservation
from datetime import datetime, date as date_cls


def get_cars():
	return Car.query.order_by(Car.id).all()


def has_conflicting_reservation(car_id: int, reservation_date, reservation_time: str, exclude_reservation_id: int | None = None) -> bool:
	query = Reservation.query.filter_by(
		car_id=car_id,
		reservation_date=reservation_date,
		reservation_time=reservation_time,
	)
	if exclude_reservation_id is not None:
		query = query.filter(Reservation.id != exclude_reservation_id)
	return query.first() is not None


def create_reservation(data: dict) -> Reservation:
	r = Reservation(
		car_id=int(data["car_id"]),
		reservation_date=datetime.strptime(data["reservation_date"], '%a, %d %b %Y %H:%M:%S %Z').date(),
		reservation_time=data.get("reservation_time"),
		last_name=data["last_name"],
		first_name=data["first_name"],
		phone=data["phone"],
		email=data["email"],
	)
	db.session.add(r)
	db.session.commit()
	return r

