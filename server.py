import os
import signal
import sys
from flask import Flask, render_template, Response, stream_with_context, jsonify
from flask_sock import Sock
import qrcode
from config import LOCAL_IP, PORT, PASSWORD
from audio import AudioStreamer
from websocket_handler import RemoteWebSocketHandler

app = Flask(__name__)
# Keep WebSockets configurations light with low read-out boundaries
sock = Sock(app)

# Core subsystems instantiate here
audio_streamer = AudioStreamer()
ws_handler = RemoteWebSocketHandler()

def generate_qr():
    """Generates a hardware connection target QR graphic matching target runtime IP."""
    target_url = f"http://{LOCAL_IP}:{PORT}"
    qr_dir = os.path.join(app.root_path, 'static')
    os.makedirs(qr_dir, exist_ok=True)
    qr_path = os.path.join(qr_dir, 'qr.png')
    
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(target_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(qr_path)
    
    print("\n" + "="*55)
    print(f" YT Phone Remote Engine running successfully!")
    print(f" Connect your phone manually at: {target_url}")
    print(f" Or scan the QR code located in the 'static' folder.")
    print("="*55 + "\n")

@app.route('/')
def index():
    # Pass structural conditions to UI renderer to setup lock screens conditionally
    require_password = "true" if PASSWORD else "false"
    return render_template('index.html', server_ip=LOCAL_IP, require_password=require_password)

@app.route('/audio_stream')
def audio_stream():
    """Yields an endless chunks sequence of Windows loopback capture encoded as RAW PCM."""
    q = audio_streamer.subscribe()
    
    def generate():
        try:
            # Yield minimal dummy bytes to initialize browser audio stream container parsers
            yield b'' 
            while True:
                chunk = q.get()
                if chunk is None:
                    break
                yield chunk
        except GeneratorExit:
            pass
        finally:
            audio_streamer.unsubscribe(q)

    # Return standard multi-media stream types; browsers consume raw high-rate chunks efficiently via tags
    return Response(stream_with_context(generate()), mimetype='audio/wav')

@sock.route('/ws')
def ws_endpoint(ws):
    session_id = ws_handler.register_session(ws)
    try:
        while True:
            message = ws.receive(timeout=15)
            if message is None:
                break
            ws_handler.process_message(ws, message, session_id)
    except Exception:
        pass
    finally:
        ws_handler.unregister_session(session_id)

def shutdown_handler(sig, frame):
    print("\n[Server Shutdown] Signal captured. Cleaning background process resources...")
    audio_streamer.stop()
    sys.exit(0)

if __name__ == '__main__':
    # Intercept exit hooks to terminate device handlers gracefully
    signal.signal(signal.SIGINT, shutdown_handler)
    signal.signal(signal.SIGTERM, shutdown_handler)
    
    # Initialize background audio engine before launching server
    audio_streamer.start()
    generate_qr()
    
    # Fire server using production-ready gevent engine handling sync/ws layers concurrently
    from gevent import pywsgi
    from geventwebsocket.handler import WebSocketHandler
    
    server = pywsgi.WSGIServer(('0.0.0.0', PORT), app, handler_class=WebSocketHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        shutdown_handler(None, None)