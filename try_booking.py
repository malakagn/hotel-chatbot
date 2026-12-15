# try_booking.py
# A manual test of booking and room assignment. It needs no internet and no AI.
# It books several rooms for the same dates and checks that:
#   - each guest gets the cheapest room that is still free
#   - a room that is taken can't be booked again
#   - a booking with an empty name is refused
# WARNING: it WRITES real bookings in hotel.db. Delete hotel.db before running it
# (so the results are the same every time) and again afterwards.

from datetime import date, timedelta

from database import init_db, assign_room, find_available_rooms


# Returns the date n days from today, as text in the format YYYY-MM-DD.
# Relative dates keep the test valid as time passes.
def day(n):
    return (date.today() + timedelta(days=n)).isoformat()


init_db()

# Expected: Ali gets the cheapest room for 2 guests, Double 201.
# The total is 24000.0 (2 nights at 12000 DA).
print("1.", assign_room("Ali", day(5), day(7), guests=2))
# Expected: 201 is taken, so Sara gets the next cheapest room, Double 202
print("2.", assign_room("Sara", day(5), day(7), guests=2))
# Expected: 4 rooms left. Rooms for 2 or more guests are 3 Doubles, 2 Family and
# 1 Suite, which makes 6, minus the 2 rooms just booked.
print("3.", len(find_available_rooms(day(5), day(7), guests=2)), "rooms left for 2 guests")

# Book the only Suite for Omar. We don't print this one.
assign_room("Omar", day(5), day(7), room_type="Suite")
# Expected: an error, because the only Suite is now taken for these dates
try:
    assign_room("Lina", day(5), day(7), room_type="Suite")
except ValueError as error:
    print("4. Caught:", error)

# Expected: an error, because a name with only spaces is not a real name
try:
    assign_room("   ", day(8), day(9))
except ValueError as error:
    print("5. Caught:", error)