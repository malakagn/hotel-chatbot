import uuid

from flask import Flask, jsonify, render_template, request

from chatbot import HOTEL_NAME, new_conversation, ask

app = Flask(__name__)

# all the conversations, one for each visitor
conversations = {}


@app.route("/")
def home():
    return render_template("index.html", hotel_name=HOTEL_NAME)


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    text = data["message"]
    conversation_id = data["conversation_id"]

    # new visitor: create an id and an empty conversation
    if conversation_id not in conversations:
        conversation_id = uuid.uuid4().hex
        conversations[conversation_id] = new_conversation()

    answer = ask(conversations[conversation_id], text)
    return jsonify({"answer": answer, "conversation_id": conversation_id})


if __name__ == "__main__":
    app.run(debug=True)