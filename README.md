# YT Phone Remote

YT Phone Remote converts any smartphone web browser into a wireless trackpad and media control deck for your Windows PC. It allows seamless, gesture-based control over YouTube Shorts, Netflix, or general Windows applications via a responsive local network interface.

## Core Features
- **Dynamic Interface Target Discovery**: Auto-detects local LAN interfaces while skipping virtual structures or VPN network paths.
- **Instant Deployment**: Generates an automated connection QR code inside the `static/` workspace on initialization.
- **WebSocket Backend Control**: Fluid, immediate execution with native key mappings (Arrows, Spacebar, Media controls).
- **Direct Local Audio Loopback Stream**: Real-time Windows desktop sound monitoring streamed over low-latency pipelines right to your handset browser.
- **Device Telemetry**: Real-time monitoring of latency pings, battery states, and client counts.

---

## Technical Architecture Overview
The system isolates network configuration routines, uses high-frequency Windows keypress emulators (`PyAutoGUI`), routes events over active real-time socket workers (`Flask-Sock` + `Gevent-WebSocket`), and utilizes low-level loopback audio capture through WASAPI interfaces.

---

## Installation Guide

### Prerequisites
- Windows 10 or Windows 11 OS.
- Python 3.11 or higher installed on your system path.

### 1. Clone or Extract Content
Create and switch into the project's root folder structure:
then do 
py -m pip install -r requirements.txt
#### start
python server.py