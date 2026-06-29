import threading
import time
from queue import Queue
import pyaudio

class AudioStreamer:
    """
    Captures Windows desktop audio loopback and provisions internal 
    queues for chunked low-latency streaming.
    """
    def __init__(self, format=pyaudio.paInt16, channels=2, rate=44100, chunk=1024):
        self.format = format
        self.channels = channels
        self.rate = rate
        self.chunk = chunk
        self.p = pyaudio.PyAudio()
        self.running = False
        self.subscribers = []
        self.lock = threading.Lock()
        self.thread = None

    def _find_loopback_device(self):
        """Finds the Windows WASAPI Loopback device index."""
        try:
            device_info = self.p.get_default_wasapi_loopback_toggle()
            return device_info['index']
        except AttributeError:
            # Fallback parsing loopback devices manually
            for i in range(self.p.get_device_count()):
                dev = self.p.get_device_info_by_index(i)
                if 'loopback' in dev['name'].lower() or 'what u hear' in dev['name'].lower():
                    return i
        return None

    def _capture_loop(self):
        device_idx = self._find_loopback_device()
        
        try:
            # Open stream using Windows WASAPI loopback capabilities
            stream = self.p.open(
                format=self.format,
                channels=self.channels,
                rate=self.rate,
                input=True,
                input_device_index=device_idx,
                frames_per_buffer=self.chunk
            )
        except Exception as e:
            print(f"[Audio Error] Failed to open audio device loopback: {e}")
            self.running = False
            return

        while self.running:
            try:
                data = stream.read(self.chunk, exception_on_overflow=False)
                if data:
                    with self.lock:
                        for q in self.subscribers:
                            if not q.full():
                                q.put(data)
            except Exception:
                time.sleep(0.01)

        stream.stop_stream()
        stream.close()

    def start(self):
        with self.lock:
            if not self.running:
                self.running = True
                self.thread = threading.Thread(target=self._capture_loop, daemon=True)
                self.thread.start()
                print("[Audio] Loopback audio capture sequence initialized.")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
        self.p.terminate()
        print("[Audio] Audio infrastructure safely torn down.")

    def subscribe(self) -> Queue:
        with self.lock:
            q = Queue(maxsize=50)
            self.subscribers.append(q)
            return q

    def unsubscribe(self, q: Queue):
        with self.lock:
            if q in self.subscribers:
                self.subscribers.remove(q)