# database.py
# Everything that touches the database lives here: the tables, the rooms,
# the availability search, the bookings and the services.
# The AI never reads the database directly. It asks for data through the
# functions in this file (via tools.py).

import sqlite3
from datetime import datetime, date

from services import SERVICES

# The database is one single file, created automatically in the project folder.
DB_FILE = "hotel.db"

# Sample rooms inserted the first time the program runs.
# Each room is: (room number, type, price per night in DA, capacity)
SEED_ROOMS = [
    ("101", "Single", 8000, 1),
    ("102", "Single", 8000, 1),
    ("201", "Double", 12000, 2),
    ("202", "Double", 12000, 2),
    ("203", "Double", 12000, 2),
    ("301", "Family", 18000, 4),
    ("302", "Family", 18000, 4),
    ("401", "Suite", 30000, 4),
]


# Opens the database file and returns the connection.
# row_factory lets us read a column by its name (row["room_type"])
# instead of its position (row[1]).
def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


# Creates the tables if they don't exist yet, and adds the sample rooms
# if the rooms table is empty. It is safe to call every time the program starts.
def init_db():
    # "with" saves (commits) the changes automatically when the block ends
    with get_connection() as conn:
        # One row per room
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS rooms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_number TEXT NOT NULL UNIQUE,
                room_type TEXT NOT NULL,
                price_per_night REAL NOT NULL,
                capacity INTEGER NOT NULL
            )
            """
        )
        # One row per reservation. Dates are stored as text in the format
        # YYYY-MM-DD, which can be compared correctly as plain text.
        # A cancelled booking keeps its row, with the status 'cancelled'.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id INTEGER NOT NULL REFERENCES rooms(id),
                guest_name TEXT NOT NULL,
                check_in TEXT NOT NULL,
                check_out TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'confirmed'
            )
            """
        )
        # One row per service ordered for a booking.
        # price is the total of this line, saved when the guest orders it.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS booking_services (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_id INTEGER NOT NULL REFERENCES bookings(id),
                service_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                price REAL NOT NULL
            )
            """
        )
        # Only add the sample rooms once, so restarting never creates duplicates
        count = conn.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
        if count == 0:
            # The ? are placeholders, filled safely with the values from SEED_ROOMS
            conn.executemany(
                "INSERT INTO rooms (room_number, room_type, price_per_night, capacity) "
                "VALUES (?, ?, ?, ?)",
                SEED_ROOMS,
            )


# Turns the two date texts into real dates and refuses wrong ones.
# Returns (check_in date, check_out date).
def validate_dates(check_in, check_out):
    try:
        # strptime reads a text using a format: %Y year, %m month, %d day
        d_in = datetime.strptime(check_in, "%Y-%m-%d").date()
        d_out = datetime.strptime(check_out, "%Y-%m-%d").date()
    except ValueError:
        # Our own clear message: the AI reads it and explains it to the guest
        raise ValueError("Dates must use the format YYYY-MM-DD, for example 2026-12-27.")

    if d_in < date.today():
        raise ValueError("Check-in date cannot be in the past.")
    if d_out <= d_in:
        raise ValueError("Check-out must be after check-in.")

    return d_in, d_out


# Number of nights between two dates written as YYYY-MM-DD
def count_nights(check_in, check_out):
    d_in = datetime.strptime(check_in, "%Y-%m-%d").date()
    d_out = datetime.strptime(check_out, "%Y-%m-%d").date()
    return (d_out - d_in).days


# Finds a booking (with its room) and checks that the name matches.
# Used when a guest cancels, adds a service or asks to see a booking.
def load_booking(conn, booking_id, guest_name):
    booking = conn.execute(
        "SELECT bookings.*, rooms.room_number, rooms.room_type, rooms.price_per_night "
        "FROM bookings JOIN rooms ON rooms.id = bookings.room_id "
        "WHERE bookings.id = ?",
        (booking_id,),
    ).fetchone()

    if booking is None:
        raise ValueError(f"No booking found with number {booking_id}.")
    # Compare the names in lowercase, so "ali benali" matches "Ali Benali"
    if booking["guest_name"].strip().lower() != guest_name.strip().lower():
        raise ValueError("The name does not match this booking.")
    return booking


# Returns the rooms that are free for ALL the nights between check_in and
# check_out, cheapest first, with the total price of the stay.
# guests and room_type are optional filters.
def find_available_rooms(check_in, check_out, guests=1, room_type=None):
    d_in, d_out = validate_dates(check_in, check_out)
    nights = (d_out - d_in).days

    # A room is blocked if a confirmed booking overlaps the stay:
    #   existing check_in < wanted check_out  AND  existing check_out > wanted check_in
    # The comparisons are strict, so a guest leaving on the 12th does not block
    # a guest arriving on the 12th.
    query = """
        SELECT * FROM rooms
        WHERE capacity >= ?
          AND id NOT IN (
              SELECT room_id FROM bookings
              WHERE status = 'confirmed' AND check_in < ? AND check_out > ?
          )
    """
    # The values for the three ? above, in the same order
    params = [guests, check_out, check_in]

    # Optional filter: LOWER makes "suite" and "Suite" the same
    if room_type:
        query += " AND LOWER(room_type) = LOWER(?)"
        params.append(room_type)

    query += " ORDER BY price_per_night, room_number"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()

    # Plain dictionaries are easy to send to the AI.
    # The total price is calculated here so the AI never has to do math.
    return [
        {
            "room_number": row["room_number"],
            "room_type": row["room_type"],
            "capacity": row["capacity"],
            "price_per_night": row["price_per_night"],
            "total_price": row["price_per_night"] * nights,
        }
        for row in rows
    ]


# Saves a booking for one specific room and returns a summary of it.
# Raises an error if the room doesn't exist or is already taken.
def book_room(room_number, guest_name, check_in, check_out):
    d_in, d_out = validate_dates(check_in, check_out)
    nights = (d_out - d_in).days

    if guest_name.strip() == "":
        raise ValueError("The guest name is required.")

    with get_connection() as conn:
        room = conn.execute(
            "SELECT * FROM rooms WHERE room_number = ?", (room_number,)
        ).fetchone()
        # fetchone() gives None when no room has this number
        if room is None:
            raise ValueError(f"Room {room_number} does not exist.")

        # Check again that the room is free, right before saving. Another booking
        # could have taken it since the guest was shown the list.
        taken = conn.execute(
            "SELECT id FROM bookings "
            "WHERE room_id = ? AND status = 'confirmed' "
            "AND check_in < ? AND check_out > ?",
            (room["id"], check_out, check_in),
        ).fetchone()
        if taken:
            raise ValueError(f"Room {room_number} is not available for these dates.")

        # Save the booking. id is automatic and status defaults to 'confirmed'.
        cursor = conn.execute(
            "INSERT INTO bookings (room_id, guest_name, check_in, check_out) "
            "VALUES (?, ?, ?, ?)",
            (room["id"], guest_name.strip(), check_in, check_out),
        )

    # lastrowid is the id of the booking we just created: the booking number
    return {
        "booking_id": cursor.lastrowid,
        "guest_name": guest_name.strip(),
        "room_number": room_number,
        "room_type": room["room_type"],
        "check_in": check_in,
        "check_out": check_out,
        "nights": nights,
        "total_price": room["price_per_night"] * nights,
    }


# Picks the cheapest free room that fits the guest and books it.
# The guest doesn't need to know room numbers. The AI uses this function to book.
def assign_room(guest_name, check_in, check_out, guests=1, room_type=None):
    rooms = find_available_rooms(check_in, check_out, guests, room_type)
    if len(rooms) == 0:
        raise ValueError("No room is available for these dates.")

    # The list is sorted by price, so the first room is the cheapest
    cheapest = rooms[0]
    return book_room(cheapest["room_number"], guest_name, check_in, check_out)


# Lists each room type with its lowest price, its capacity and how many rooms
# of that type exist. No dates needed.
def get_room_types():
    with get_connection() as conn:
        # GROUP BY puts all rooms of the same type in one group, so we get one
        # result line per type instead of one per room
        rows = conn.execute(
            "SELECT room_type, MIN(price_per_night) AS price, "
            "MAX(capacity) AS capacity, COUNT(*) AS total_rooms "
            "FROM rooms GROUP BY room_type ORDER BY price"
        ).fetchall()
    return [dict(row) for row in rows]


# Cancels a booking. The guest must give the booking number AND the name used
# for the booking, so nobody can cancel someone else's booking.
# The row is not deleted: its status becomes 'cancelled', and the room is free again.
def cancel_booking(booking_id, guest_name):
    with get_connection() as conn:
        booking = load_booking(conn, booking_id, guest_name)
        if booking["status"] == "cancelled":
            raise ValueError("This booking is already cancelled.")

        conn.execute(
            "UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,)
        )

    return {
        "booking_id": booking_id,
        "guest_name": booking["guest_name"],
        "room_number": booking["room_number"],
        "check_in": booking["check_in"],
        "check_out": booking["check_out"],
        "status": "cancelled",
    }


# Price of a service for a stay. The unit decides how it is calculated.
def service_cost(service, nights, quantity):
    if service["unit"] == "per person per night":
        return service["price"] * quantity * nights
    if service["unit"] == "per night":
        return service["price"] * nights
    return service["price"] * quantity  # per trip


# Adds a paid service (breakfast, parking...) to a booking.
# quantity = number of people for breakfast, number of trips for the shuttle.
# If the service was already added, the new order replaces the old one,
# so the guest is never charged twice.
def add_service(booking_id, guest_name, service_name, quantity=1):
    # Look for the service in the list of services.py
    service = None
    for s in SERVICES:
        if s["name"].lower() == service_name.strip().lower():
            service = s

    if service is None:
        paid = [s["name"] for s in SERVICES if s["price"] > 0]
        raise ValueError(f"This service is not available. Choose from: {', '.join(paid)}.")
    if service["price"] == 0:
        raise ValueError(f"{service['name']} is free and already included.")
    if quantity < 1:
        raise ValueError("The quantity must be at least 1.")

    with get_connection() as conn:
        booking = load_booking(conn, booking_id, guest_name)
        if booking["status"] == "cancelled":
            raise ValueError("This booking is cancelled.")

        nights = count_nights(booking["check_in"], booking["check_out"])
        price = service_cost(service, nights, quantity)

        # Remove the old order of the same service, then save the new one
        conn.execute(
            "DELETE FROM booking_services WHERE booking_id = ? AND service_name = ?",
            (booking_id, service["name"]),
        )
        conn.execute(
            "INSERT INTO booking_services (booking_id, service_name, quantity, price) "
            "VALUES (?, ?, ?, ?)",
            (booking_id, service["name"], quantity, price),
        )

    return {
        "booking_id": booking_id,
        "service": service["name"],
        "quantity": quantity,
        "nights": nights,
        "price": price,
    }


# Shows a booking with its services and the total to pay.
def get_booking(booking_id, guest_name):
    with get_connection() as conn:
        booking = load_booking(conn, booking_id, guest_name)
        rows = conn.execute(
            "SELECT service_name, quantity, price FROM booking_services "
            "WHERE booking_id = ?",
            (booking_id,),
        ).fetchall()

    nights = count_nights(booking["check_in"], booking["check_out"])
    room_total = booking["price_per_night"] * nights
    services = [dict(row) for row in rows]
    services_total = sum(s["price"] for s in services)

    return {
        "booking_id": booking_id,
        "guest_name": booking["guest_name"],
        "status": booking["status"],
        "room_number": booking["room_number"],
        "room_type": booking["room_type"],
        "check_in": booking["check_in"],
        "check_out": booking["check_out"],
        "nights": nights,
        "room_total": room_total,
        "services": services,
        "services_total": services_total,
        "grand_total": room_total + services_total,
    }
