import os
import socket
import psutil

# Authentication Configuration
# Set to a non-empty string to require a password on the phone interface
PASSWORD = "000000"

# Networking Defaults
PORT = 5000

def get_local_ip() -> str:
    """
    Scans network interfaces to find the true local LAN IPv4 address,
    ignoring common virtual or VPN adapters.
    """
    ignored_keywords = ['nord', 'vpn', 'lynx', 'tap', 'virtual', 'loopback', 'host-only']
    fallback_ip = "127.0.0.1"
    
    try:
        interfaces = psutil.net_if_addrs()
        for interface_name, addresses in interfaces.items():
            # Skip known virtual/VPN interfaces based on name
            if any(kw in interface_name.lower() for kw in ignored_keywords):
                continue
                
            for addr in addresses:
                if addr.family == socket.AF_INET:
                    ip = addr.address
                    # Filter for local LAN subnets
                    if ip.startswith("192.168.") or ip.startswith("10.") or ip.startswith("172."):
                        # Exclude docker/virtual bridge defaults if possible
                        if not ip.endswith(".1"):
                            return ip
                        fallback_ip = ip
                        
        # Standard fallback if interface scanning yields nothing specific
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        extracted_ip = s.getsockname()[0]
        s.close()
        return extracted_ip
    except Exception:
        return fallback_ip

LOCAL_IP = get_local_ip()
