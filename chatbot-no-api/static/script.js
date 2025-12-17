const chatBox = document.getElementById("chat-box");
const input = document.getElementById("user-input");
const voiceToggle = document.getElementById("voiceToggle");

let voiceEnabled = true;

// Load history on start
fetch("/history")
  .then(res => res.json())
  .then(data => {
    data.forEach(([u, b]) => {
      addMessage(u, "user-message");
      addMessage(b, "bot-message");
    });
  });

voiceToggle.addEventListener("change", () => {
  voiceEnabled = voiceToggle.checked;
});

function addMessage(text, cls) {
  const div = document.createElement("div");
  div.className = cls;
  div.innerText = text;
  chatBox.appendChild(div);
  chatBox.scrollTop = chatBox.scrollHeight;
}

function speak(text) {
  if (!voiceEnabled) return;
  const u = new SpeechSynthesisUtterance(text);
  u.lang = "en-US";
  window.speechSynthesis.speak(u);
}

function sendMessage() {
  const text = input.value.trim();
  if (!text) return;

  addMessage(text, "user-message");
  input.value = "";

  fetch("/chat", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({message: text})
  })
  .then(res => res.json())
  .then(data => {
    addMessage(data.reply, "bot-message");
    speak(data.reply);
  });
}

function startVoice() {
  if (!("webkitSpeechRecognition" in window)) {
    alert("Voice not supported");
    return;
  }

  const rec = new webkitSpeechRecognition();
  rec.lang = "en-US";
  rec.start();

  rec.onresult = e => {
    input.value = e.results[0][0].transcript;
    sendMessage();
  };
}
