# Hotel Chatbot

A chatbot receptionist for the hotel Le Montclair, with a web interface.
Guests can ask about rooms, prices and services, book a room, add paid
services to their booking and cancel it.

<p align="center">
  <img src="docs/screenshot-main.png" width="90%" alt="The chat page: a booking, its services and the total">
</p>

<p align="center">
  <a href="docs/screenshot-all.png">See all the test conversations</a>
</p>

## Features

- Search the rooms that are free between two dates, with the total price
- Room types, capacities and prices (in DA)
- Hotel services (included and paid), presented automatically after a booking
- Book the cheapest suitable room, after the guest confirms
- Add paid services (breakfast, airport shuttle, parking) to a booking.
  The price is calculated by the code, not by the AI
- Show a booking with its services and its total
- Cancel a booking (the booking number and the guest's name are required)
- A web page and a terminal version

## How it works

The AI never reads the database directly. When a guest asks something, the AI
asks my code to run a function (this is called function calling). The code runs
it on the real database and sends the result back, and the AI answers with that
result. This way the bot cannot invent rooms, prices or bookings.

```
Browser  ->  app.py  ->  chatbot.py  ->  Gemini (AI)
                              |
                          tools.py  ->  database.py  ->  hotel.db (SQLite)
```

| File | What it does |
|------|--------------|
| `app.py` | Web server (Flask) |
| `main.py` | The bot in the terminal |
| `chatbot.py` | Talks to the AI and runs the tools |
| `tools.py` | Describes the tools to the AI and runs them |
| `database.py` | SQLite database: rooms, bookings, services |
| `services.py` | Hotel services, prices and times |
| `templates/`, `static/` | The web page (HTML, CSS, JavaScript) |
| `test_hotel.py` | Automated tests |

## Setup

1. Create and activate a virtual environment:

```bash
python -m venv venv
venv\Scripts\activate
```

On Mac or Linux, use `source venv/bin/activate` instead.

2. Install the libraries:

```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to a new file named `.env` and put your Gemini API key
   in it. You can get a free key at https://aistudio.google.com

## Run

Web version:

```bash
python app.py
```

Then open http://127.0.0.1:5000

Terminal version:

```bash
python main.py
```

## Tests

Automated tests (they need no internet and no AI, and use a temporary
database):

```bash
python -m unittest -v
```

They check availability, booking, double booking, cancellation, services,
prices, totals and error handling.

There are also small scripts to try the features by hand:

```bash
python try_availability.py
python try_booking.py
python try_cancel.py
python try_info.py
python check_bookings.py
```

These write bookings in `hotel.db`, so delete that file before and after
running them.

## Limitations

- It runs locally in development mode (Flask `debug=True`). It is not ready for
  a public website: there is no login and no limit on how many messages a visitor
  can send, and each message uses the Gemini quota.
- The conversations are kept in the server's memory. Restarting the server
  erases them (the bookings stay in `hotel.db`).
- One room per booking, and the room is picked automatically (the cheapest one
  that fits). There is no payment and no email confirmation.
- Cancelling needs the booking number and the guest's name. It is a simple
  check, not real authentication.
- The AI can sometimes phrase things badly. The prices, dates and bookings come
  from the code, so they are reliable.

## Technologies

Python, Flask, SQLite, an OpenAI-compatible API (Google Gemini),
python-dotenv, HTML, CSS, JavaScript

Built step by step while learning, with AI assistance.
