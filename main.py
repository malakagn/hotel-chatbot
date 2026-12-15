from chatbot import HOTEL_NAME, new_conversation, ask

# this is the guest's conversation memory
messages = new_conversation()

print(f"Welcome to {HOTEL_NAME}! Type 'quit' to leave.\n")

while True:
    user_text = input("You: ").strip()

    if user_text.lower() in ("quit", "exit"):
        break
    if user_text == "":
        continue

    print("Bot:", ask(messages, user_text), "\n")
