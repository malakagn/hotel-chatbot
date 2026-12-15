# check_bookings.py
# Prints every booking saved in hotel.db, with the room number.
# Useful to check what the bot really saved after a conversation.
# It only reads data, so it is safe to run at any time.

from database import get_connection

with get_connection() as conn:
    # The bookings table only stores the room's internal id. JOIN links each
    # booking to its room, so we can show the room number (like 201) instead.
    # Each line of the query ends with a space inside the quotes, so the words
    # don't stick together when Python joins the two strings.
    rows = conn.execute(
        "SELECT bookings.id, rooms.room_number, guest_name, check_in, check_out, status "
        "FROM bookings JOIN rooms ON rooms.id = bookings.room_id"
    ).fetchall()

# One printed line per booking: booking number, room, guest, dates, status
for row in rows:
    print(row["id"], row["room_number"], row["guest_name"], row["check_in"], row["check_out"], row["status"])

print(len(rows), "bookings")