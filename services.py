# services.py
# Everything the bot is allowed to say about the hotel's services.
# Only data, no logic. Prices are in DA (Algerian dinars).

CHECK_IN_TIME = "14:00"
CHECK_OUT_TIME = "12:00"

# price: a number in DA (0 means free and included)
# unit: "per person per night", "per night", "per trip" or "included"
# The unit tells database.py how to calculate the total of a stay.
SERVICES = [
    {"name": "Breakfast", "price": 1500, "unit": "per person per night", "details": "Buffet, 7:00 to 10:30"},
    {"name": "Wi-Fi", "price": 0, "unit": "included", "details": "Whole hotel"},
    {"name": "Airport shuttle", "price": 4000, "unit": "per trip", "details": "On request, 24h notice"},
    {"name": "Parking", "price": 800, "unit": "per night", "details": "Secured, limited spots"},
    {"name": "Swimming pool", "price": 0, "unit": "included", "details": "Open 9:00 to 20:00"},
]
