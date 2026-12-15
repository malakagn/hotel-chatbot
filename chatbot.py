import os
from datetime import date

from dotenv import load_dotenv
from openai import OpenAI

from database import init_db
from tools import TOOL_SCHEMAS, run_tool

load_dotenv()

HOTEL_NAME = "Le Montclair"
MODEL = os.getenv("MODEL_NAME")
CURRENCY = "DA"  # Algerian dinar

# connection to Gemini
client = OpenAI(
    api_key=os.getenv("GEMINI_API_KEY"),
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    timeout=120,
    max_retries=3,
)

init_db()


# the instructions for the AI (the guest does not see them)
def build_system_prompt():
    return (
        f"You are the receptionist of {HOTEL_NAME}. "
        f"Today's date is {date.today().isoformat()}. "
        "Always use the tools to check room availability and prices. "
        "Never invent them. "
        f"All prices are in {CURRENCY} (Algerian dinars). Write them like 12000 DA. "
        "For the room types and their prices without dates, use get_room_types. "
        "For the services, prices and check-in or check-out times, use get_services. "
        "If you don't know the check-in date, the check-out date or the number "
        "of guests, ask before searching. "
        "To book, you need the guest's full name, the dates, the number of guests "
        "and the room type. Ask for what is missing. "
        "Before booking, summarize the name, dates, room type and total price, "
        "and wait for the guest to say yes. Only then use assign_room. "
        "After booking, give the booking number and the room number. Then, without "
        "waiting to be asked, present the hotel services from the booking result: "
        "first the services that are included, then the paid ones with their price "
        "and unit, and ask if the guest wants to add one of the paid services. "
        "Skip this if the guest has already chosen their services. "
        "To cancel a booking, you need the booking number and the guest's full name. "
        "Ask for them, then ask the guest to confirm that they want to cancel it, "
        "and wait for the guest to say yes before using cancel_booking. "
        "After a booking, the guest can add the paid services (breakfast, airport "
        "shuttle, parking) with add_service. It needs the booking number, the "
        "guest's full name and, for breakfast and the shuttle, a quantity: the "
        "number of people for breakfast, the number of trips for the shuttle. "
        "When the guest asks for a service, add it, then tell the guest the price "
        "from the result. "
        "To show a booking with its services and its total, use get_booking. "
        "Only say that something is done if a tool confirmed it. "
        "If the guest asks for something you have no tool for, say that it can be "
        "arranged at the reception. "
        "Write plain text only: no markdown, no ** and no # symbols. "
        "Answer briefly and politely. "
        "Reply in the language of the guest's latest message. If the guest writes "
        "in English, answer in English, even though the hotel name is French. "
    )


# start a new conversation with only the instructions
def new_conversation():
    return [{"role": "system", "content": build_system_prompt()}]


# send the guest's message to the AI and return its answer
def ask(messages, user_text):
    start = len(messages)
    messages.append({"role": "user", "content": user_text})

    try:
        # the AI may ask for tools, so we try up to 5 times
        for _ in range(5):
            response = client.chat.completions.create(
                model=MODEL, messages=messages, tools=TOOL_SCHEMAS
            )
            message = response.choices[0].message
            messages.append(message)

            # no tool asked: this is the final answer
            if not message.tool_calls:
                return message.content

            # tool asked: run it and give the result back to the AI
            for call in message.tool_calls:
                result = run_tool(call.function.name, call.function.arguments)
                messages.append(
                    {"role": "tool", "tool_call_id": call.id, "content": result}
                )

        # the AI never gave a final answer
        del messages[start:]
        return "Sorry, I could not finish your request. Please try again."

    except Exception as error:
        print("Error:", error)
        if hasattr(error, "response"):
            print("Details:", error.response.text)
        del messages[start:]
        return "Sorry, something went wrong. Please try again in a moment."