import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

app = FastAPI()
clients = {}  # websocket -> username

html = """
<!DOCTYPE html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Chat App</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0; font-family: Arial, sans-serif;
      background: linear-gradient(135deg, #ffe0ec, #ffc2d9);
      height: 100vh; height: 100dvh; display: flex; flex-direction: column;
    }
    header {
      background: linear-gradient(90deg, #ff4d8d, #c9184a);
      color: white; padding: 14px; font-size: 20px; text-align: center;
      box-shadow: 0 2px 8px rgba(201, 24, 74, 0.4);
    }
    #messages {
      flex: 1; overflow-y: auto; padding: 12px;
      display: flex; flex-direction: column; gap: 8px;
    }
    .bubble {
      max-width: 75%; padding: 8px 12px; border-radius: 18px;
      word-wrap: break-word; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.15);
    }
    .me {
      align-self: flex-end; color: white;
      background: linear-gradient(135deg, #ff6b9d, #e0245e);
      border-bottom-right-radius: 4px;
    }
    .other {
      align-self: flex-start; background: white;
      border: 1px solid #ffb3cd; border-bottom-left-radius: 4px;
    }
    .name { font-size: 12px; font-weight: bold; color: #c9184a; margin-bottom: 2px; }
    .system {
      align-self: center; font-size: 12px; color: #a0124a;
      background: #ffd6e5; padding: 4px 12px; border-radius: 12px;
    }
    #typing {
      min-height: 24px; padding: 0 14px 4px;
      font-size: 13px; font-style: italic; color: #a0124a;
    }
    .dots i {
      display: inline-block; width: 5px; height: 5px; margin-left: 3px;
      background: #c9184a; border-radius: 50%;
      animation: bounce 1.2s infinite;
    }
    .dots i:nth-child(2) { animation-delay: 0.2s; }
    .dots i:nth-child(3) { animation-delay: 0.4s; }
    @keyframes bounce {
      0%, 60%, 100% { transform: translateY(0); opacity: 0.4; }
      30% { transform: translateY(-4px); opacity: 1; }
    }
    #inputbar { display: flex; gap: 8px; padding: 10px; background: #ffd6e5; }
    #msg {
      flex: 1; padding: 10px 14px; border: 2px solid #ff8fb8;
      border-radius: 22px; font-size: 16px; outline: none;
    }
    #msg:focus { border-color: #e0245e; }
    button {
      background: linear-gradient(135deg, #ff4d8d, #c9184a); color: white;
      border: none; border-radius: 22px; padding: 10px 18px; font-size: 16px;
    }
  </style>
</head>
<body>
  <header>Chat App</header>
  <div id="messages"></div>
  <div id="typing"></div>
  <div id="inputbar">
    <input id="msg" autocomplete="off" placeholder="Type a message..."/>
    <button onclick="send()">Send</button>
  </div>
  <script>
    const username = prompt("Enter your name:") || "Guest";
    const protocol = location.protocol === "https:" ? "wss://" : "ws://";
    const ws = new WebSocket(
      protocol + location.host + "/ws?username=" + encodeURIComponent(username)
    );
    const box = document.getElementById("messages");
    const typingEl = document.getElementById("typing");
    const input = document.getElementById("msg");
    const typers = {};  // name -> timer

    function updateTyping() {
      const names = Object.keys(typers);
      typingEl.textContent = "";
      if (names.length === 0) return;
      typingEl.textContent =
        names.length === 1 ? names[0] + " is typing" : names.join(", ") + " are typing";
      const dots = document.createElement("span");
      dots.className = "dots";
      dots.innerHTML = "<i></i><i></i><i></i>";
      typingEl.appendChild(dots);
    }

    function clearTyper(name) {
      if (typers[name]) {
        clearTimeout(typers[name]);
        delete typers[name];
        updateTyping();
      }
    }

    ws.onmessage = (e) => {
      const data = JSON.parse(e.data);

      if (data.type === "typing") {
        clearTimeout(typers[data.user]);
        typers[data.user] = setTimeout(() => clearTyper(data.user), 2000);
        updateTyping();
        return;
      }

      const div = document.createElement("div");
      if (data.type === "system") {
        div.className = "system";
        div.textContent = data.text;
      } else {
        clearTyper(data.user);
        div.className = "bubble " + (data.user === username ? "me" : "other");
        if (data.user !== username) {
          const name = document.createElement("div");
          name.className = "name";
          name.textContent = data.user;
          div.appendChild(name);
        }
        const text = document.createElement("div");
        text.textContent = data.text;
        div.appendChild(text);
      }
      box.appendChild(div);
      box.scrollTop = box.scrollHeight;
    };

    function send() {
      if (input.value.trim() === "") return;
      ws.send(JSON.stringify({ type: "message", text: input.value }));
      input.value = "";
    }

    let lastTyping = 0;
    input.addEventListener("input", () => {
      const now = Date.now();
      if (now - lastTyping > 1000) {
        ws.send(JSON.stringify({ type: "typing" }));
        lastTyping = now;
      }
    });
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") send();
    });
  </script>
</body>
</html>
"""

async def broadcast(data, exclude=None):
    for c in clients:
        if c is not exclude:
            await c.send_text(json.dumps(data))

@app.get("/")
async def home():
    return HTMLResponse(html)

@app.websocket("/ws")
async def chat(ws: WebSocket, username: str = "Guest"):
    await ws.accept()
    clients[ws] = username
    await broadcast({"type": "system", "text": f"{username} joined the chat"})
    try:
        while True:
            raw = await ws.receive_text()
            data = json.loads(raw)
            if data["type"] == "typing":
                await broadcast({"type": "typing", "user": username}, exclude=ws)
            else:
                await broadcast({"type": "message", "user": username, "text": data["text"]})
    except WebSocketDisconnect:
        del clients[ws]
        await broadcast({"type": "system", "text": f"{username} left the chat"})
