# try_cancel.py
# A manual test of cancellation. It needs no internet and no AI.
# WARNING: it writes in hotel.db, so delete hotel.db before and after.

from datetime import date, timedelta

from database import init_db, assign_room, cancel_booking, find_available_rooms


def day(n):
    return (date.today() + timedelta(days=n)).isoformat()


init_db()

# Book the only Suite
booking = assign_room("Ali Benali", day(5), day(7), room_type="Suite")
print("1. Booked room", booking["room_number"], "with booking number", booking["booking_id"])

# Expected: 0 suites free, since the only one is booked
print("2.", len(find_available_rooms(day(5), day(7), room_type="Suite")), "suite free")

# Expected: an error, because the name does not match
try:
    cancel_booking(booking["booking_id"], "Someone Else")
except ValueError as error:
    print("3. Caught:", error)

# Expected: the cancellation works, even with a different capitalization
print("4.", cancel_booking(booking["booking_id"], "ali benali"))

# Expected: 1 suite free again
print("5.", len(find_available_rooms(day(5), day(7), room_type="Suite")), "suite free")

# Expected: an error, because it is already cancelled
try:
    cancel_booking(booking["booking_id"], "Ali Benali")
except ValueError as error:
    print("6. Caught:", error)

# Expected: an error, because this booking number doesn't exist
try:
    cancel_booking(999, "Ali Benali")
except ValueError as error:
    print("7. Caught:", error)