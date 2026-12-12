
# Chat App

![Chat app screenshots](screenshots/start.png)
![Chat app screenshots](screenshots/stranger.png)
![Chat app screenshots](screenshots/grouup.png)

A real-time group chat and chat with stranger built with Python (FastAPI) and WebSockets.

## Features

- Real-time messaging between multiple users
- Usernames for each person
- Join and leave notices

## Tech Stack

- Python, FastAPI, WebSockets
- HTML and JavaScript frontend
- Uvicorn server

## How to Run

1. Clone the repo:
   git clone https://github.com/Mallikarjunaba/chat-app.git
2. Install dependencies:
   pip install fastapi "uvicorn[standard]"
3. Start the server:
   python -m uvicorn main:app --reload
4. Open http://localhost:8000 in two browser tabs and chat.

## What I Learned

- How WebSockets keep a live connection between browser and server
- How to broadcast messages to all connected users
- Using Git and GitHub for version control

## Planned Features

- Group chat room with message history
- One-on-one chat with random strangers, with a Next button
- Typing indicator
- Usernames and join/leave notices