# try_availability.py
# A manual test of the availability search. It needs no internet and no AI.
# It puts one fake booking in room 101, then asks find_available_rooms four
# questions and prints the answers, so we can compare them with what we expect.
# WARNING: it deletes ALL bookings in hotel.db, so delete hotel.db afterwards.

from datetime import date, timedelta
from database import init_db, get_connection, find_available_rooms


# Returns the date n days from today, as text in the format YYYY-MM-DD.
# We use relative dates so the test never breaks when real dates become past.
def day(n):
    return (date.today() + timedelta(days=n)).isoformat()


init_db()

# Start from a clean state, then book room 101 from day 10 to day 12.
# The inner SELECT finds the id of room 101, because bookings link to rooms by id.
with get_connection()as conn:
    conn.execute("DELETE FROM bookings")
    conn.execute( "INSERT INTO bookings (room_id, guest_name, check_in, check_out) ""VALUES ((SELECT id FROM rooms WHERE room_number = '101'), 'Test', ?, ?)",(day(10), day(12)),
)
    
# Expected: 7 rooms free (room 101 is blocked, because the stays overlap on day 11)
print("Overlapping stay (day 11 to 13):", len(find_available_rooms(day(11), day(13))), "rooms free")
# Expected: 8 rooms free (the guest leaves on day 12 and the new one arrives that day)
print("Back-to-back stay (day 12 to 14):", len(find_available_rooms(day(12), day(14))), "rooms free")
# Expected: 6 rooms free (the two Single rooms are too small for 2 guests)
print("2 guests (day 11 to 13):", len(find_available_rooms(day(11), day(13), guests=2)), "rooms free")
# Expected: only Suite 401, with the total price for 2 nights
print("Suites only (day 11 to 13):", find_available_rooms(day(11), day(13), room_type="suite"))


# Expected: the error message about the date format, caught and printed
try:
    find_available_rooms("24/12/2026", "26/12/2026")
except ValueError as error:
    print("Bad format caught:", error)