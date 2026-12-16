# test_hotel.py
# Automated tests for the hotel logic. They need no internet and no AI.
# Run them with:  python -m unittest -v
# Every test uses its own temporary database, so hotel.db is never touched.

import json
import sqlite3
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import database
from tools import run_tool


# the date n days from today, as text YYYY-MM-DD
def day(n):
    return (date.today() + timedelta(days=n)).isoformat()


class HotelTests(unittest.TestCase):
    def setUp(self):
        # a new empty database for each test
        self.folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        database.DB_FILE = Path(self.folder.name) / "test.db"
        database.init_db()

    def tearDown(self):
        self.folder.cleanup()

    # ----- availability -----
    def test_all_rooms_are_free_at_the_start(self):
        self.assertEqual(len(database.find_available_rooms(day(5), day(7))), 8)

    def test_booked_room_is_blocked_when_stays_overlap(self):
        database.book_room("101", "Ali", day(10), day(12))
        rooms = database.find_available_rooms(day(11), day(13))
        numbers = [room["room_number"] for room in rooms]
        self.assertNotIn("101", numbers)
        self.assertEqual(len(rooms), 7)

    def test_same_day_changeover_is_allowed(self):
        database.book_room("101", "Ali", day(10), day(12))
        rooms = database.find_available_rooms(day(12), day(14))
        self.assertEqual(len(rooms), 8)

    def test_number_of_guests_filters_the_rooms(self):
        # the two Single rooms are too small for 2 guests
        self.assertEqual(len(database.find_available_rooms(day(5), day(7), guests=2)), 6)

    # ----- booking -----
    def test_assign_room_gives_the_cheapest_room_first(self):
        first = database.assign_room("Ali", day(5), day(7), guests=2)
        second = database.assign_room("Sara", day(5), day(7), guests=2)
        self.assertEqual(first["room_number"], "201")
        self.assertEqual(first["total_price"], 24000)
        self.assertEqual(second["room_number"], "202")

    def test_a_room_cannot_be_booked_twice(self):
        database.assign_room("Ali", day(5), day(7), room_type="Suite")
        with self.assertRaises(ValueError):
            database.assign_room("Lina", day(5), day(7), room_type="Suite")

    def test_invalid_dates_are_refused(self):
        with self.assertRaises(ValueError):
            database.find_available_rooms("24/12/2026", "26/12/2026")
        with self.assertRaises(ValueError):
            database.find_available_rooms(day(-2), day(3))
        with self.assertRaises(ValueError):
            database.find_available_rooms(day(5), day(3))

    def test_empty_guest_name_is_refused(self):
        with self.assertRaises(ValueError):
            database.assign_room("   ", day(5), day(7))

    # ----- cancellation -----
    def test_cancelling_frees_the_room(self):
        booking = database.assign_room("Ali Benali", day(5), day(7), room_type="Suite")
        self.assertEqual(len(database.find_available_rooms(day(5), day(7), room_type="Suite")), 0)
        result = database.cancel_booking(booking["booking_id"], "ali benali")
        self.assertEqual(result["status"], "cancelled")
        self.assertEqual(len(database.find_available_rooms(day(5), day(7), room_type="Suite")), 1)

    def test_cancel_with_wrong_name_twice_or_unknown_number_is_refused(self):
        booking = database.assign_room("Ali Benali", day(5), day(7))
        number = booking["booking_id"]
        with self.assertRaises(ValueError):
            database.cancel_booking(number, "Someone Else")
        database.cancel_booking(number, "Ali Benali")
        with self.assertRaises(ValueError):
            database.cancel_booking(number, "Ali Benali")
        with self.assertRaises(ValueError):
            database.cancel_booking(999, "Ali Benali")

    # ----- services -----
    def book_three_nights(self):
        booking = database.assign_room("Malak", day(5), day(8), guests=2, room_type="Double")
        return booking["booking_id"]

    def test_service_prices_follow_their_unit(self):
        number = self.book_three_nights()
        # breakfast: 1500 x 2 people x 3 nights
        self.assertEqual(database.add_service(number, "Malak", "Breakfast", 2)["price"], 9000)
        # parking: 800 x 3 nights
        self.assertEqual(database.add_service(number, "Malak", "parking")["price"], 2400)
        # shuttle: 4000 x 2 trips
        self.assertEqual(database.add_service(number, "Malak", "Airport shuttle", 2)["price"], 8000)

    def test_ordering_a_service_again_replaces_the_old_order(self):
        number = self.book_three_nights()
        database.add_service(number, "Malak", "Breakfast", 2)
        database.add_service(number, "Malak", "Breakfast", 1)
        booking = database.get_booking(number, "Malak")
        self.assertEqual(len(booking["services"]), 1)
        self.assertEqual(booking["services_total"], 4500)

    def test_bad_service_orders_are_refused(self):
        number = self.book_three_nights()
        with self.assertRaises(ValueError):
            database.add_service(number, "Malak", "Wi-Fi")  # free
        with self.assertRaises(ValueError):
            database.add_service(number, "Malak", "Spa")  # does not exist
        with self.assertRaises(ValueError):
            database.add_service(number, "Malak", "Breakfast", 0)
        with self.assertRaises(ValueError):
            database.add_service(number, "Someone Else", "Parking")
        with self.assertRaises(ValueError):
            database.add_service(999, "Malak", "Parking")

    def test_booking_summary_has_the_right_totals(self):
        number = self.book_three_nights()
        database.add_service(number, "Malak", "Breakfast", 2)
        database.add_service(number, "Malak", "Parking")
        booking = database.get_booking(number, "Malak")
        self.assertEqual(booking["room_total"], 36000)
        self.assertEqual(booking["services_total"], 11400)
        self.assertEqual(booking["grand_total"], 47400)

    def test_services_cannot_be_added_to_a_cancelled_booking(self):
        number = self.book_three_nights()
        database.cancel_booking(number, "Malak")
        with self.assertRaises(ValueError):
            database.add_service(number, "Malak", "Parking")

    # ----- tools (what the AI calls) -----
    def test_tools_return_an_error_message_instead_of_crashing(self):
        bad_date = json.loads(run_tool("search_available_rooms", json.dumps({"check_in": "tomorrow", "check_out": day(3)})))
        self.assertIn("error", bad_date)
        missing = json.loads(run_tool("assign_room", json.dumps({"guest_name": "Ali"})))
        self.assertIn("error", missing)
        unknown = json.loads(run_tool("fly_to_the_moon", "{}"))
        self.assertIn("error", unknown)

    def test_booking_is_refused_when_information_is_missing(self):
        # the AI forgot the number of guests and the room type
        arguments = {"guest_name": "Ali", "check_in": day(5), "check_out": day(7)}
        result = json.loads(run_tool("assign_room", json.dumps(arguments)))
        self.assertIn("guests", result["error"])
        self.assertIn("room_type", result["error"])
        # and nothing was booked
        self.assertEqual(len(database.find_available_rooms(day(5), day(7))), 8)

    def test_booking_with_all_the_information_works(self):
        arguments = {"guest_name": "Ali", "check_in": day(5), "check_out": day(7),
                     "guests": 2, "room_type": "Double"}
        result = json.loads(run_tool("assign_room", json.dumps(arguments)))
        self.assertEqual(result["room_number"], "201")
        self.assertEqual(len(result["services"]), 5)

    def test_a_database_failure_is_reported_politely(self):
        original = database.get_connection

        def broken():
            raise sqlite3.OperationalError("database is locked")

        database.get_connection = broken
        try:
            result = json.loads(run_tool("get_room_types", "{}"))
        finally:
            database.get_connection = original
        self.assertIn("not available", result["error"])


if __name__ == "__main__":
    unittest.main()
