from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any
from database import get_connection, init_db
from pydantic import BaseModel
import pymysql

app = FastAPI(title="Transport Booking Management System API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    init_db()


def fetch_all(query, args=None):
    conn = get_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database Connection Error")
    with conn.cursor() as cursor:
        cursor.execute(query, args)
        return cursor.fetchall()


def execute_query(query, args=None):
    conn = get_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database Connection Error")
    with conn.cursor() as cursor:
        cursor.execute(query, args)
        conn.commit()
        return cursor.lastrowid


class VehicleInput(BaseModel):
    registration_no: str
    model: str
    capacity: int
    status: str = "Active"


@app.get("/api/vehicles")
def get_vehicles():
    return fetch_all("SELECT * FROM Vehicle")


@app.post("/api/vehicles")
def add_vehicle(v: VehicleInput):
    try:
        vid = execute_query(
            "INSERT INTO Vehicle (registration_no, model, capacity, status) VALUES (%s, %s, %s, %s)",
            (v.registration_no, v.model, v.capacity, v.status),
        )
        return {"message": "Vehicle added successfully", "vehicle_id": vid}
    except pymysql.MySQLError as e:
        raise HTTPException(status_code=400, detail=str(e))


class PassengerInput(BaseModel):
    name: str
    phone: str
    email: str


@app.get("/api/passengers")
def get_passengers():
    return fetch_all("SELECT * FROM Passenger")


@app.post("/api/passengers")
def add_passenger(p: PassengerInput):
    try:
        pid = execute_query(
            "INSERT INTO Passenger (name, phone, email) VALUES (%s, %s, %s)",
            (p.name, p.phone, p.email),
        )
        return {"message": "Passenger added successfully", "passenger_id": pid}
    except pymysql.MySQLError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/drivers")
def get_drivers():
    return fetch_all("SELECT * FROM Driver")


class DriverInput(BaseModel):
    name: str
    license_no: str
    phone: str
    experience: int


@app.post("/api/drivers")
def add_driver(d: DriverInput):
    try:
        did = execute_query(
            "INSERT INTO Driver (name, license_no, phone, experience) VALUES (%s, %s, %s, %s)",
            (d.name, d.license_no, d.phone, d.experience),
        )
        return {"message": "Driver added successfully", "driver_id": did}
    except pymysql.MySQLError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/routes")
def get_routes():
    return fetch_all("SELECT * FROM Route")


class RouteInput(BaseModel):
    source: str
    destination: str
    distance: float


@app.post("/api/routes")
def add_route(r: RouteInput):
    try:
        rid = execute_query(
            "INSERT INTO Route (source, destination, distance) VALUES (%s, %s, %s)",
            (r.source, r.destination, r.distance),
        )
        return {"message": "Route added successfully", "route_id": rid}
    except pymysql.MySQLError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/schedules")
def get_schedules():
    return fetch_all(
        """
        SELECT s.*, r.source, r.destination, v.model, d.name as driver_name
        FROM Schedule s
        LEFT JOIN Route r ON s.route_id = r.route_id
        LEFT JOIN Vehicle v ON s.vehicle_id = v.vehicle_id
        LEFT JOIN Driver d ON s.driver_id = d.driver_id
    """
    )


class ScheduleInput(BaseModel):
    route_id: int
    vehicle_id: int
    driver_id: int
    departure_time: str
    arrival_time: str


@app.post("/api/schedules")
def add_schedule(s: ScheduleInput):
    try:
        sid = execute_query(
            "INSERT INTO Schedule (route_id, vehicle_id, driver_id, departure_time, arrival_time) VALUES (%s, %s, %s, %s, %s)",
            (s.route_id, s.vehicle_id, s.driver_id, s.departure_time, s.arrival_time),
        )
        return {"message": "Schedule added successfully", "schedule_id": sid}
    except pymysql.MySQLError as e:
        raise HTTPException(status_code=400, detail=str(e))


class BookingInput(BaseModel):
    passenger_id: int
    schedule_id: int
    seat_no: int
    booking_date: str


@app.get("/api/bookings")
def get_bookings():
    return fetch_all(
        """
        SELECT b.*, p.name as passenger_name, r.source, r.destination 
        FROM Booking b
        JOIN Passenger p ON b.passenger_id = p.passenger_id
        JOIN Schedule s ON b.schedule_id = s.schedule_id
        JOIN Route r ON s.route_id = r.route_id
    """
    )


@app.post("/api/bookings")
def add_booking(b: BookingInput):
    try:
        bid = execute_query(
            "INSERT INTO Booking (passenger_id, schedule_id, seat_no, booking_date) VALUES (%s, %s, %s, %s)",
            (b.passenger_id, b.schedule_id, b.seat_no, b.booking_date),
        )
        return {"message": "Booking added successfully", "booking_id": bid}
    except pymysql.MySQLError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/dashboard-stats")
def get_dashboard_stats():
    # Example aggregate functions requested in project logic
    revenue = fetch_all("SELECT SUM(amount) as total FROM Payment")
    avg_capacity = fetch_all("SELECT AVG(capacity) as avg_cap FROM Vehicle")
    max_payment = fetch_all("SELECT MAX(amount) as max_pay FROM Payment")

    total_vehicles = fetch_all("SELECT COUNT(*) as count FROM Vehicle")
    total_bookings = fetch_all("SELECT COUNT(*) as count FROM Booking")
    total_passengers = fetch_all("SELECT COUNT(*) as count FROM Passenger")

    return {
        "revenue": revenue[0]["total"] if revenue and revenue[0]["total"] else 0,
        "avg_capacity": (
            avg_capacity[0]["avg_cap"]
            if avg_capacity and avg_capacity[0]["avg_cap"]
            else 0
        ),
        "max_payment": (
            max_payment[0]["max_pay"]
            if max_payment and max_payment[0]["max_pay"]
            else 0
        ),
        "total_vehicles": total_vehicles[0]["count"],
        "total_bookings": total_bookings[0]["count"],
        "total_passengers": total_passengers[0]["count"],
    }


# CHAPTER 5: TRANSACTIONS & CONCURRENCY CONTROL EXAMPLES


@app.post("/api/transactions/booking-update/{booking_id}")
def transaction_booking_update(booking_id: int):
    """Transaction 1 (Booking Update) with Savepoint"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("START TRANSACTION")
            # First Update
            cursor.execute(
                "UPDATE Booking SET seat_no = 10 WHERE booking_id = %s", (booking_id,)
            )
            cursor.execute("SAVEPOINT sp1")
            # Intentional invalid update to demonstrate savepoint
            cursor.execute(
                "UPDATE Booking SET seat_no = -5 WHERE booking_id = %s", (booking_id,)
            )
            cursor.execute("ROLLBACK TO sp1")
            # Final valid update
            cursor.execute(
                "UPDATE Booking SET seat_no = 11 WHERE booking_id = %s", (booking_id,)
            )
            conn.commit()
        return {
            "message": "Transaction 1 success: Seat updated successfully to 11 via Savepoint."
        }
    except pymysql.MySQLError as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@app.post("/api/transactions/payment-update/{payment_id}")
def transaction_payment_update(payment_id: int):
    """Transaction 2 (Payment Update) with Savepoint"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("START TRANSACTION")
            cursor.execute(
                "UPDATE Payment SET amount = 1300 WHERE payment_id = %s", (payment_id,)
            )
            cursor.execute("SAVEPOINT sp2")
            cursor.execute(
                "UPDATE Payment SET amount = -100 WHERE payment_id = %s", (payment_id,)
            )
            cursor.execute("ROLLBACK TO sp2")
            conn.commit()
        return {
            "message": "Transaction 2 success: Payment updated to 1300 via Savepoint."
        }
    except pymysql.MySQLError as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@app.post("/api/transactions/driver-update/{driver_id}")
def transaction_driver_update(driver_id: int):
    """Transaction 3 (Driver Update)"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("START TRANSACTION")
            cursor.execute(
                "UPDATE Driver SET experience = 9 WHERE driver_id = %s", (driver_id,)
            )
            conn.commit()
        return {"message": "Transaction 3 success: Driver experience updated"}
    except pymysql.MySQLError as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@app.post("/api/transactions/vehicle-status/{vehicle_id}")
def transaction_vehicle_status(vehicle_id: int):
    """Transaction 4 (Vehicle Status) with Rollback"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("START TRANSACTION")
            cursor.execute(
                "UPDATE Vehicle SET status = 'Under Maintenance' WHERE vehicle_id = %s",
                (vehicle_id,),
            )
            # Rolling back intentionally to represent the example
            conn.rollback()
        return {"message": "Transaction 4 evaluated: No change (rollback applied)"}
    except pymysql.MySQLError as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@app.post("/api/transactions/passenger-update/{passenger_id}")
def transaction_passenger_update(passenger_id: int):
    """Transaction 5 (Passenger Update)"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("START TRANSACTION")
            cursor.execute(
                "UPDATE Passenger SET phone = '9999999999' WHERE passenger_id = %s",
                (passenger_id,),
            )
            conn.commit()
        return {"message": "Transaction 5 success: Passenger phone updated"}
    except pymysql.MySQLError as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@app.post("/api/concurrency/row-lock/{booking_id}")
def concurrency_row_lock(booking_id: int):
    """Row-Level Locking - SELECT ... FOR UPDATE"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("START TRANSACTION")
            # Lock the row exclusively
            cursor.execute(
                "SELECT * FROM Booking WHERE booking_id = %s FOR UPDATE", (booking_id,)
            )
            # Update the row safely
            cursor.execute(
                "UPDATE Booking SET seat_no = 20 WHERE booking_id = %s", (booking_id,)
            )
            conn.commit()
        return {
            "message": f"Row-level locking success: Only booking_id {booking_id} was locked, seat updated to 20"
        }
    except pymysql.MySQLError as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@app.post("/api/concurrency/table-lock/{booking_id}")
def concurrency_table_lock(booking_id: int):
    """Table-Level Locking - LOCK TABLES"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("LOCK TABLES Booking WRITE")
            cursor.execute(
                "UPDATE Booking SET seat_no = 25 WHERE booking_id = %s", (booking_id,)
            )
            cursor.execute("UNLOCK TABLES")
        return {
            "message": "Table-level locking success: Entire Booking table was locked, seat updated to 25"
        }
    except pymysql.MySQLError as e:
        # Emergency unlock ensuring system doesn't permanently lock
        with conn.cursor() as cursor:
            cursor.execute("UNLOCK TABLES")
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()
