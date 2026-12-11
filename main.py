from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

app = FastAPI()
clients = {}  # websocket -> username

html = """
<!DOCTYPE html>
<html>
<body>
  <h3>Chat</h3>
  <ul id="messages"></ul>
  <input id="msg" autocomplete="off"/>
  <button onclick="send()">Send</button>
  <script>
    const username = prompt("Enter your name:") || "Guest";
    const protocol = location.protocol === "https:" ? "wss://" : "ws://";
    const ws = new WebSocket(
      protocol + location.host + "/ws?username=" + encodeURIComponent(username)
    );
    ws.onmessage = (e) => {
      const li = document.createElement("li");
      li.textContent = e.data;
      document.getElementById("messages").appendChild(li);
    };
    function send() {
      const input = document.getElementById("msg");
      if (input.value.trim() === "") return;
      ws.send(input.value);
      input.value = "";
    }
  </script>
</body>
</html>
"""

async def broadcast(message):
    for c in clients:
        await c.send_text(message)

@app.get("/")
async def home():
    return HTMLResponse(html)

@app.websocket("/ws")
async def chat(ws: WebSocket, username: str = "Guest"):
    await ws.accept()
    clients[ws] = username
    await broadcast(f"{username} joined the chat")
    try:
        while True:
            text = await ws.receive_text()
            await broadcast(f"{username}: {text}")
    except WebSocketDisconnect:
        del clients[ws]
        await broadcast(f"{username} left the chat")
