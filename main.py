import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

app = FastAPI()
group_clients = {}  # websocket -> username (group mode)
history = []        # last 50 group messages
waiting = []        # strangers waiting for a partner
partners = {}       # websocket -> partner websocket
names = {}          # websocket -> username (stranger mode)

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
      background: linear-gradient(90deg, #ff4d8d, #c9184a); color: white;
      padding: 14px; font-size: 20px; display: flex;
      justify-content: space-between; align-items: center;
    }
    #start {
      flex: 1; display: flex; flex-direction: column; align-items: center;
      justify-content: center; gap: 14px; padding: 20px; text-align: center;
    }
    #start h2 { margin: 0; color: #a0124a; }
    #name {
      width: 100%; max-width: 320px; padding: 12px 16px; font-size: 16px;
      border: 2px solid #ff8fb8; border-radius: 22px; outline: none;
    }
    #err { color: #c9184a; font-size: 14px; min-height: 18px; margin: 0; }
    .choice { width: 100%; max-width: 320px; padding: 14px; font-size: 17px; }
    #chat { display: none; flex: 1; flex-direction: column; min-height: 0; }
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
    #typing { min-height: 24px; padding: 0 14px 4px; font-size: 13px; font-style: italic; color: #a0124a; }
    .dots i {
      display: inline-block; width: 5px; height: 5px; margin-left: 3px;
      background: #c9184a; border-radius: 50%; animation: bounce 1.2s infinite;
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
    #nextBtn { display: none; padding: 6px 14px; font-size: 14px; background: white; color: #c9184a; }
  </style>
</head>
<body>
  <div id="start">
    <h2>Welcome</h2>
    <input id="name" autocomplete="off" placeholder="Enter your name"/>
    <p id="err"></p>
    <button class="choice" onclick="begin('group')">Group Chat</button>
    <button class="choice" onclick="begin('random')">Chat with a Stranger</button>
  </div>

  <div id="chat">
    <header>
      <span id="title">Chat</span>
      <button id="nextBtn" onclick="nextStranger()">Next</button>
    </header>
    <div id="messages"></div>
    <div id="typing"></div>
    <div id="inputbar">
      <input id="msg" autocomplete="off" placeholder="Type a message..."/>
      <button onclick="send()">Send</button>
    </div>
  </div>

  <script>
    let ws, username, mode;
    const box = document.getElementById("messages");
    const typingEl = document.getElementById("typing");
    const input = document.getElementById("msg");
    const typers = {};

    function begin(m) {
      const n = document.getElementById("name").value.trim();
      if (!n) {
        document.getElementById("err").textContent = "Please enter your name first";
        return;
      }
      username = n; mode = m;
      document.getElementById("start").style.display = "none";
      document.getElementById("chat").style.display = "flex";
      document.getElementById("title").textContent =
        m === "random" ? "Chat with a Stranger" : "Group Chat";
      if (m === "random") document.getElementById("nextBtn").style.display = "inline-block";

      const protocol = location.protocol === "https:" ? "wss://" : "ws://";
      ws = new WebSocket(
        protocol + location.host + "/ws?username=" + encodeURIComponent(n) + "&mode=" + m
      );
      ws.onmessage = onMessage;
    }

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

    function addSystem(text) {
      const div = document.createElement("div");
      div.className = "system";
      div.textContent = text;
      box.appendChild(div);
      box.scrollTop = box.scrollHeight;
    }

    function onMessage(e) {
      const data = JSON.parse(e.data);

      if (data.type === "typing") {
        clearTimeout(typers[data.user]);
        typers[data.user] = setTimeout(() => clearTyper(data.user), 2000);
        updateTyping();
        return;
      }
      if (data.type === "system" || data.type === "partner_left") {
        if (data.type === "partner_left") {
          Object.keys(typers).forEach(clearTyper);
        }
        addSystem(data.text);
        return;
      }

      clearTyper(data.user);
      const mine = data.mine !== undefined ? data.mine : data.user === username;
      const div = document.createElement("div");
      div.className = "bubble " + (mine ? "me" : "other");
      if (!mine) {
        const name = document.createElement("div");
        name.className = "name";
        name.textContent = data.user;
        div.appendChild(name);
      }
      const text = document.createElement("div");
      text.textContent = data.text;
      div.appendChild(text);
      box.appendChild(div);
      box.scrollTop = box.scrollHeight;
    }

    function send() {
      if (input.value.trim() === "") return;
      ws.send(JSON.stringify({ type: "message", text: input.value }));
      input.value = "";
    }

    function nextStranger() {
      box.innerHTML = "";
      Object.keys(typers).forEach(clearTyper);
      ws.send(JSON.stringify({ type: "next" }));
    }

    let lastTyping = 0;
    input.addEventListener("input", () => {
      const now = Date.now();
      if (ws && now - lastTyping > 1000) {
        ws.send(JSON.stringify({ type: "typing" }));
        lastTyping = now;
      }
    });
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") send(); });
  </script>
</body>
</html>
"""


async def send(ws, data):
    try:
        await ws.send_text(json.dumps(data))
    except Exception:
        pass


async def broadcast(data, exclude=None):
    for c in list(group_clients):
        if c is not exclude:
            await send(c, data)


async def find_partner(ws):
    while waiting:
        other = waiting.pop(0)
        if other is not ws and other in names:
            partners[ws] = other
            partners[other] = ws
            await send(ws, {"type": "system", "text": f"You are now chatting with {names[other]}. Say hi!"})
            await send(other, {"type": "system", "text": f"You are now chatting with {names[ws]}. Say hi!"})
            return
    waiting.append(ws)
    await send(ws, {"type": "system", "text": "Looking for a stranger..."})


async def leave_partner(ws):
    other = partners.pop(ws, None)
    if other:
        partners.pop(other, None)
        await send(other, {"type": "partner_left", "text": "The stranger has left. Press Next to find someone new."})
    if ws in waiting:
        waiting.remove(ws)


@app.get("/")
async def home():
    return HTMLResponse(html)


@app.websocket("/ws")
async def chat(ws: WebSocket, username: str = "Guest", mode: str = "group"):
    await ws.accept()
    if mode == "random":
        await stranger_chat(ws, username)
    else:
        await group_chat(ws, username)


async def group_chat(ws, username):
    for old in history:
        await send(ws, old)
    group_clients[ws] = username
    await broadcast({"type": "system", "text": f"{username} joined the chat"})
    try:
        while True:
            data = json.loads(await ws.receive_text())
            if data["type"] == "typing":
                await broadcast({"type": "typing", "user": username}, exclude=ws)
            else:
                msg = {"type": "message", "user": username, "text": data["text"]}
                history.append(msg)
                del history[:-50]
                await broadcast(msg)
    except WebSocketDisconnect:
        del group_clients[ws]
        await broadcast({"type": "system", "text": f"{username} left the chat"})


async def stranger_chat(ws, username):
    names[ws] = username
    await find_partner(ws)
    try:
        while True:
            data = json.loads(await ws.receive_text())
            partner = partners.get(ws)
            if data["type"] == "next":
                await leave_partner(ws)
                await find_partner(ws)
            elif partner is None:
                await send(ws, {"type": "system", "text": "You are not connected to anyone yet."})
            elif data["type"] == "typing":
                await send(partner, {"type": "typing", "user": username})
            else:
                await send(ws, {"type": "message", "user": username, "text": data["text"], "mine": True})
                await send(partner, {"type": "message", "user": username, "text": data["text"], "mine": False})
    except WebSocketDisconnect:
        await leave_partner(ws)
        names.pop(ws, None)