const chatBox = document.getElementById("chat-box");
const form = document.getElementById("chat-form");
const userInput = document.getElementById("user-input");
const sendButton = document.getElementById("send-button");
const chips = document.getElementById("chips");

// the server gives us this id after the first message
let conversationId = "";

// show a message in the chat box
function addMessage(text, sender) {
  const message = document.createElement("div");
  message.className = "message " + sender;
  message.textContent = text;
  chatBox.appendChild(message);
  chatBox.scrollTop = chatBox.scrollHeight;
  return message;
}

// send a message to the server and show the answer
async function sendMessage(text) {
  addMessage(text, "user");
  chips.style.display = "none";
  sendButton.disabled = true;
  const waiting = addMessage("...", "bot typing");

  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, conversation_id: conversationId }),
    });
    const data = await response.json();
    conversationId = data.conversation_id;
    waiting.textContent = data.answer;
  } catch (error) {
    waiting.textContent = "Connection problem, please try again.";
  }

  waiting.className = "message bot";
  sendButton.disabled = false;
  userInput.focus();
}

// when the guest clicks Send or presses Enter
form.addEventListener("submit", function (event) {
  event.preventDefault();

  const text = userInput.value.trim();
  if (text === "" || sendButton.disabled) {
    return;
  }

  userInput.value = "";
  sendMessage(text);
});

// when the guest clicks one of the quick buttons
document.querySelectorAll(".chip").forEach(function (chip) {
  chip.addEventListener("click", function () {
    if (!sendButton.disabled) {
      sendMessage(chip.dataset.message);
    }
  });
});