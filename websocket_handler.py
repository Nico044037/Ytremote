import asyncio
import websockets
import json

# Keep track of connected clients
connected_clients = set()

async def handle_client(websocket):
    """
    Handles the lifecycle of a single WebSocket connection.
    """
    print(f"New client connected: {websocket.remote_address}")
    connected_clients.add(websocket)
    
    try:
        # Listen for messages from this client
        async for message in websocket:
            print(f"Received message: {message}")
            
            try:
                # Assuming data is sent as JSON
                data = json.loads(message)
                
                # Example: Broadcast the received data to all other connected clients
                response = json.dumps({"status": "success", "payload": data})
                
                # Send to everyone except the sender
                await asyncio.gather(
                    *[client.send(response) for client in connected_clients if client != websocket]
                )
                
            except json.JSONDecodeError:
                # Handle raw text if it's not JSON
                await websocket.send(json.dumps({"error": "Invalid JSON format"}))

    except websockets.exceptions.ConnectionClosed as e:
        print(f"Client disconnected: {websocket.remote_address} (Code: {e.code})")
    finally:
        # Unregister the client when they disconnect
        connected_clients.remove(websocket)

async def main():
    # Start the server on localhost port 8765
    async with websockets.serve(handle_client, "localhost", 8765):
        print("WebSocket server running on ws://localhost:8765")
        await asyncio.Future()  # Keep server running indefinitely

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nServer shut down gracefully.")
