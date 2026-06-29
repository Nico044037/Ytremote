import json
import threading
import uuid


class RemoteWebSocketHandler:
    def __init__(self):
        self.sessions = {}
        self.lock = threading.Lock()

    def register_session(self, ws):
        """
        Register a newly connected websocket.
        Returns a unique session ID.
        """
        session_id = str(uuid.uuid4())

        with self.lock:
            self.sessions[session_id] = ws

        print(f"[WS] Client connected ({session_id})")
        return session_id

    def unregister_session(self, session_id):
        """
        Remove a disconnected websocket.
        """
        with self.lock:
            if session_id in self.sessions:
                del self.sessions[session_id]

        print(f"[WS] Client disconnected ({session_id})")

    def send(self, ws, data):
        try:
            if isinstance(data, dict):
                ws.send(json.dumps(data))
            else:
                ws.send(str(data))
        except Exception:
            pass

    def broadcast(self, data, exclude=None):
        if isinstance(data, dict):
            data = json.dumps(data)

        with self.lock:
            clients = list(self.sessions.values())

        for client in clients:
            if client == exclude:
                continue

            try:
                client.send(data)
            except Exception:
                pass

    def process_message(self, ws, message, session_id):
        """
        Receives messages from the phone and broadcasts them.
        Extend this function to control YouTube or your PC.
        """
        try:
            data = json.loads(message)

            print(f"[{session_id}] {data}")

            self.broadcast({
                "type": "message",
                "from": session_id,
                "payload": data
            }, exclude=ws)

        except json.JSONDecodeError:
            print(f"[{session_id}] {message}")

            self.broadcast({
                "type": "text",
                "from": session_id,
                "payload": message
            }, exclude=ws)
