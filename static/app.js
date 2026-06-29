(function () {
    let ws = null;
    let wsUrl = `ws://${window.location.host}/ws`;
    let isReconnecting = false;
    let pingIntervalId = null;
    
    // Touch Vector Variables
    let touchStartY = 0;
    let touchStartX = 0;
    const SWIPE_THRESHOLD = 50; // Required distance in px to trigger an execution

    // Audio State Context 
    let audioContext = null;
    let audioSource = null;
    let isListening = false;

    // UI Cache Definitions
    const touchPad = document.getElementById('touch-pad');
    const statusIndicator = document.getElementById('connection-status');
    const pingDisplay = document.getElementById('telemetry-ping');
    const deviceDisplay = document.getElementById('telemetry-devices');
    const batteryDisplay = document.getElementById('telemetry-battery');
    const authOverlay = document.getElementById('auth-overlay');
    const passwordInput = document.getElementById('password-input');
    const authBtn = document.getElementById('auth-btn');
    const authError = document.getElementById('auth-error');
    const listenBtn = document.getElementById('btn-listen');

    // 1. Initializer Pipeline Routine
    function init() {
        if (REQUIRE_PASSWORD) {
            authOverlay.classList.remove('hidden');
            authBtn.addEventListener('click', handleAuthSubmit);
        } else {
            connectWebSocket();
        }
        setupGestures();
        setupHardwareButtons();
        monitorBattery();
    }

    // 2. Authentication Protocol Hook
    function handleAuthSubmit() {
        const pwd = passwordInput.value;
        if (!pwd) return;
        connectWebSocket(pwd);
    }

    // 3. Robust WebSockets Gateway Architecture
    function connectWebSocket(pwd = "") {
        ws = new WebSocket(wsUrl);

        ws.onopen = function () {
            isReconnecting = false;
            statusIndicator.textContent = "Connected";
            statusIndicator.className = "status-indicator online";
            
            // Auto-send credentials frame if password parameter is active
            if (REQUIRE_PASSWORD || pwd) {
                const targetPwd = pwd ? pwd : passwordInput.value;
                ws.send(jsonFrame("auth", { password: targetPwd }));
            }
            
            startPingLoop();
        };

        ws.onmessage = function (event) {
            try {
                const data = JSON.parse(event.data);
                
                if (data.type === "auth_status") {
                    if (data.success) {
                        authOverlay.classList.add('hidden');
                    } else {
                        authError.textContent = data.error || "Authentication failed.";
                        ws.close();
                    }
                } else if (data.type === "pong") {
                    const latency = Math.round(performance.now() - data.client_time);
                    pingDisplay.textContent = latency;
                    if (data.devices !== undefined) deviceDisplay.textContent = data.devices;
                } else if (data.type === "ack") {
                    triggerVibration();
                }
            } catch (err) {}
        };

        ws.onclose = function () {
            statusIndicator.textContent = "Disconnected";
            statusIndicator.className = "status-indicator offline";
            stopPingLoop();
            attemptReconnection(pwd);
        };

        ws.onerror = function () {
            ws.close();
        };
    }

    function attemptReconnection(pwd) {
        if (isReconnecting) return;
        isReconnecting = true;
        setTimeout(() => {
            connectWebSocket(pwd);
        }, 2000); // Attempt reconnection every 2 seconds
    }

    function sendAction(actionName) {
        if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(jsonFrame("action", { action: actionName }));
        }
    }

    function startPingLoop() {
        stopPingLoop();
        pingIntervalId = setInterval(() => {
            if (ws && ws.readyState === WebSocket.OPEN) {
                ws.send(jsonFrame("ping", { timestamp: performance.now() }));
            }
        }, 3000);
    }

    function stopPingLoop() {
        if (pingIntervalId) clearInterval(pingIntervalId);
    }

    function jsonFrame(type, payload = {}) {
        return JSON.stringify({ type: type, ...payload });
    }

    // 4. Physical Native Touch Gesture Detection
    function setupGestures() {
        touchPad.addEventListener('touchstart', function (e) {
            touchStartY = e.touches[0].clientY;
            touchStartX = e.touches[0].clientX;
        }, { passive: true });

        touchPad.addEventListener('touchend', function (e) {
            if (!e.changedTouches || e.changedTouches.length === 0) return;
            
            const deltaY = e.changedTouches[0].clientY - touchStartY;
            const deltaX = e.changedTouches[0].clientX - touchStartX;

            // Enforce vertical movement dominance to isolate intentional swipes from stray taps
            if (Math.abs(deltaY) > Math.abs(deltaX)) {
                if (Math.abs(deltaY) > SWIPE_THRESHOLD) {
                    if (deltaY < 0) {
                        sendAction("swipe_down"); // Swipe Up -> Next Video
                    } else {
                        sendAction("swipe_up");   // Swipe Down -> Previous Video
                    }
                    return;
                }
            }

            // Fallback to standard tap interaction if delta limits are unreached
            if (Math.abs(deltaY) < 10 && Math.abs(deltaX) < 10) {
                sendAction("tap");
            }
        }, { passive: true });
    }

    // 5. Explicit Layout Interface Input Handlers
    function setupHardwareButtons() {
        const buttonMappings = {
            'btn-vol-down': 'volume_down',
            'btn-vol-up': 'volume_up',
            'btn-mute': 'mute',
            'btn-fullscreen': 'fullscreen',
            'btn-exit-fs': 'exit_fullscreen'
        };

        Object.entries(buttonMappings).forEach(([elementId, action]) => {
            document.getElementById(elementId).addEventListener('click', () => sendAction(action));
        });

        listenBtn.addEventListener('click', toggleAudioStreaming);
    }

    // 6. Audio Routing Pipeline
    function toggleAudioStreaming() {
        if (isListening) {
            terminateAudioPipeline();
        } else {
            initializeAudioPipeline();
        }
    }

    function initializeAudioPipeline() {
        listenBtn.textContent = "Connecting Audio...";
        
        // Native Web Audio graph instantiation
        audioContext = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 44100 });
        
        const audioTag = document.getElementById('live-audio-player');
        audioTag.src = `/audio_stream?t=${Date.now()}`; // Bypass potential browser asset caching rules
        audioTag.crossOrigin = "anonymous";
        
        audioSource = audioContext.createMediaElementSource(audioTag);
        audioSource.connect(audioContext.destination);
        
        audioTag.play()
            .then(() => {
                isListening = true;
                listenBtn.textContent = "Mute Live Stream";
                listenBtn.classList.add('active-mode');
            })
            .catch(err => {
                listenBtn.textContent = "Audio Stream Failed";
                terminateAudioPipeline();
            });
    }

    function terminateAudioPipeline() {
        const audioTag = document.getElementById('live-audio-player');
        audioTag.pause();
        audioTag.src = "";
        
        if (audioSource) {
            audioSource.disconnect();
            audioSource = null;
        }
        if (audioContext) {
            audioContext.close();
            audioContext = null;
        }
        
        isListening = false;
        listenBtn.textContent = "Listen Live";
        listenBtn.classList.remove('active-mode');
    }

    // 7. Core Device Native Features Access
    function triggerVibration() {
        if (navigator.vibrate) {
            navigator.vibrate(25);
        }
    }

    // 8. Battery Management API
    function monitorBattery() {
        if (navigator.getBattery) {
            navigator.getBattery().then(function (battery) {
                function updateBatteryDisplay() {
                    batteryDisplay.textContent = Math.round(battery.level * 100) + "%";
                }
                updateBatteryDisplay();
                battery.addEventListener('levelchange', updateBatteryDisplay);
            });
        }
    }

    window.addEventListener('load', init);
})();