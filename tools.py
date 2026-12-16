import json
import sqlite3

from database import (
    find_available_rooms,
    assign_room,
    get_room_types,
    cancel_booking,
    add_service,
    get_booking,
)
from services import SERVICES, CHECK_IN_TIME, CHECK_OUT_TIME

# the information needed to book a room (the AI must ask the guest for all of it)
BOOKING_FIELDS = ["guest_name", "check_in", "check_out", "guests", "room_type"]

# the paid services, taken from services.py (the free ones can't be ordered)
PAID_SERVICES = [s["name"] for s in SERVICES if s["price"] > 0]

# The description of our tools. The AI reads this to know what it can ask for.
TOOL_SCHEMAS = [
    # 1. look for free rooms
    {
        "type": "function",
        "function": {
            "name": "search_available_rooms",
            "description": "Find the rooms that are free between two dates",
            "parameters": {
                "type": "object",
                "properties": {
                    "check_in": {"type": "string", "description": "YYYY-MM-DD"},
                    "check_out": {"type": "string", "description": "YYYY-MM-DD"},
                    "guests": {"type": "integer", "description": "Number of guests"},
                    "room_type": {
                        "type": "string",
                        "enum": ["Single", "Double", "Family", "Suite"],
                    },
                },
                "required": ["check_in", "check_out"],
            },
        },
    },
    # 2. book a room
    {
        "type": "function",
        "function": {
            "name": "assign_room",
            "description": (
                "Book the cheapest free room for a guest. Only use it after the "
                "guest has confirmed the name, the dates and the room type."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "guest_name": {"type": "string", "description": "Full name"},
                    "check_in": {"type": "string", "description": "YYYY-MM-DD"},
                    "check_out": {"type": "string", "description": "YYYY-MM-DD"},
                    "guests": {"type": "integer", "description": "Number of guests"},
                    "room_type": {
                        "type": "string",
                        "enum": ["Single", "Double", "Family", "Suite"],
                    },
                },
                # everything the bot must ask the guest before booking
                "required": ["guest_name", "check_in", "check_out", "guests", "room_type"],
            },
        },
    },
    # 3. room types and prices (no dates needed)
    {
        "type": "function",
        "function": {
            "name": "get_room_types",
            "description": "List the room types with their price per night and capacity",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    # 4. services, prices and times
    {
        "type": "function",
        "function": {
            "name": "get_services",
            "description": "List the hotel services with their prices and units, and the check-in and check-out times",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    # 5. cancel a booking
    {
        "type": "function",
        "function": {
            "name": "cancel_booking",
            "description": (
                "Cancel a booking. Needs the booking number and the guest's full name. "
                "Only use it after the guest has confirmed the cancellation."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "booking_id": {"type": "integer", "description": "Booking number"},
                    "guest_name": {"type": "string", "description": "Full name"},
                },
                "required": ["booking_id", "guest_name"],
            },
        },
    },
    # 6. add a paid service to a booking
    {
        "type": "function",
        "function": {
            "name": "add_service",
            "description": (
                "Add a paid service to an existing booking. Needs the booking number "
                "and the guest's full name. Use it when the guest asks for the service. "
                "Ordering the same service again replaces the previous order."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "booking_id": {"type": "integer", "description": "Booking number"},
                    "guest_name": {"type": "string", "description": "Full name"},
                    "service_name": {"type": "string", "enum": PAID_SERVICES},
                    "quantity": {
                        "type": "integer",
                        "description": "Number of people for breakfast, number of trips for the airport shuttle. Not needed for parking.",
                    },
                },
                "required": ["booking_id", "guest_name", "service_name"],
            },
        },
    },
    # 7. show a booking with its services and total
    {
        "type": "function",
        "function": {
            "name": "get_booking",
            "description": (
                "Show a booking with its room, its services and the total to pay. "
                "Needs the booking number and the guest's full name."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "booking_id": {"type": "integer", "description": "Booking number"},
                    "guest_name": {"type": "string", "description": "Full name"},
                },
                "required": ["booking_id", "guest_name"],
            },
        },
    },
]


# Runs the tool the AI asked for and returns the result as text.
def run_tool(name, arguments_json):
    try:
        arguments = json.loads(arguments_json or "{}")

        if name == "search_available_rooms":
            result = find_available_rooms(**arguments)
        elif name == "assign_room":
            # refuse to book if something is missing, so the code never guesses
            missing = [field for field in BOOKING_FIELDS if not arguments.get(field)]
            if missing:
                result = {"error": "Missing information: " + ", ".join(missing) + ". Ask the guest for it."}
            else:
                result = assign_room(**arguments)
                # after a booking, also give the services, so the bot can present them
                result["services"] = SERVICES
        elif name == "cancel_booking":
            result = cancel_booking(**arguments)
        elif name == "add_service":
            result = add_service(**arguments)
        elif name == "get_booking":
            result = get_booking(**arguments)
        elif name == "get_room_types":
            result = get_room_types()
        elif name == "get_services":
            result = {
                "services": SERVICES,
                "check_in_time": CHECK_IN_TIME,
                "check_out_time": CHECK_OUT_TIME,
            }
        else:
            result = {"error": f"Unknown tool: {name}"}

    except (ValueError, TypeError) as error:
        result = {"error": str(error)}
    except sqlite3.Error:
        # a problem with the database itself (file locked, table missing...)
        result = {"error": "The database is not available right now. Please try again."}

    return json.dumps(result)
