from flask import Blueprint, render_template, request, redirect, url_for, session
from datetime import datetime, date

from services.inquiry_service import (
    get_reservation_by_customer,
    get_reservation_by_id,
    update_reservation,
    delete_reservation,
)
from services.reservation_service import get_cars, has_conflicting_reservation

inquiry_bp = Blueprint("inquiry", __name__, url_prefix="/inquiry")


def _get_session_data():
    return session.setdefault("inquiry", {})


def _get_reservation_from_session():
    auth_data = _get_session_data()
    reservation_id = auth_data.get("reservation_id")
    if not reservation_id:
        return None
    return get_reservation_by_id(reservation_id)


def _get_edit_data():
    inquiry_data = _get_session_data()
    return inquiry_data.setdefault("edit", {})


@inquiry_bp.route("/auth", methods=["GET", "POST"])
def auth():
    error = None
    auth_data = _get_session_data()

    if request.method == "GET":
        return render_template("inquiry/auth.html", auth_data=auth_data, error=error)

    if request.method == "POST":
        auth_data["last_name"] = request.form.get("last_name", "").strip()
        auth_data["first_name"] = request.form.get("first_name", "").strip()
        auth_data["phone"] = request.form.get("phone", "").strip()
        session.modified = True

        reservation = get_reservation_by_customer(
            last_name=auth_data["last_name"],
            first_name=auth_data["first_name"],
            phone=auth_data["phone"],
        )

        if reservation:
            auth_data["reservation_id"] = reservation.id
            auth_data.pop("edit", None)
            session.modified = True
            return redirect(url_for("inquiry.detail"))
        else:
            error = "入力された情報に一致する予約が見つかりませんでした。"
            return render_template("inquiry/auth.html", auth_data=auth_data, error=error)


@inquiry_bp.route("/detail")
def detail():
    reservation = _get_reservation_from_session()
    return render_template("inquiry/detail.html", reservation=reservation)


@inquiry_bp.route("/edit/select", methods=["GET", "POST"])
def edit_select():
    reservation = _get_reservation_from_session()
    if not reservation:
        return redirect(url_for("inquiry.auth"))

    edit_data = _get_edit_data()

    if request.method == "GET":
        if not edit_data:
            edit_data["car_id"] = str(reservation.car_id)
            edit_data["reservation_date"] = reservation.reservation_date.strftime("%Y-%m-%d")
            edit_data["reservation_time"] = reservation.reservation_time
        cars = get_cars()
        return render_template("inquiry/select.html", cars=cars, data=edit_data)
    
    edit_data["car_id"] = request.form.get("car_id")
    edit_data["reservation_date"] = request.form.get("reservation_date")
    edit_data["reservation_time"] = request.form.get("reservation_time")
    
    selected_date = datetime.fromisoformat(request.form.get("reservation_date")).date()
    if selected_date < date.today():
        cars = get_cars()
        session.modified = True
        return render_template("inquiry/select.html", cars=cars, data=edit_data, error="過去の日付は選択できません。")
    
    car_id = request.form.get("car_id")
    reservation_time = request.form.get("reservation_time")
    if has_conflicting_reservation(int(car_id), selected_date, reservation_time, exclude_reservation_id=reservation.id):
        cars = get_cars()
        session.modified = True
        return render_template("inquiry/select.html", cars=cars, data=edit_data, error="すでに予約されています。")

    session.modified = True
    return redirect(url_for("inquiry.edit_confirm"))


@inquiry_bp.route("/edit/confirm", methods=["GET", "POST"])
def edit_confirm():
    reservation = _get_reservation_from_session()
    if not reservation:
        return redirect(url_for("inquiry.auth"))

    edit_data = _get_edit_data()
    cars = get_cars()

    if request.method == "GET":
        car_id = edit_data.get("car_id")
        car_name = None
        for car in cars:
            if car.id == int(car_id):
                car_name = car.name
        return render_template("inquiry/confirm.html", reservation=reservation, data=edit_data, car_name=car_name)

    update_reservation(reservation, edit_data)
    edit_data.clear()
    return redirect(url_for("inquiry.edit_complete"))


@inquiry_bp.route("/edit/complete")
def edit_complete():
    return render_template("inquiry/complete.html", action="edit")


@inquiry_bp.route("/cancel", methods=["GET", "POST"])
def cancel():
    reservation = _get_reservation_from_session()
    if not reservation:
        return redirect(url_for("inquiry.auth"))

    error = None
    if request.method == "POST":
        confirm = request.form.get("confirm")
        if confirm != "yes":
            error = "キャンセルする場合は「はい」を選択してください。"
            return render_template("inquiry/cancel.html", reservation=reservation, error=error)

        delete_reservation(reservation)
        inquiry_data = _get_session_data()
        inquiry_data.pop("reservation_id", None)
        inquiry_data.pop("edit", None)
        session.modified = True
        return redirect(url_for("inquiry.cancel_complete"))

    return render_template("inquiry/cancel.html", reservation=reservation, error=error)


@inquiry_bp.route("/cancel/complete")
def cancel_complete():
    return render_template("inquiry/complete.html", action="cancel")
