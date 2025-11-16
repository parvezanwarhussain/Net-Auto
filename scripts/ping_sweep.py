"""
ping_sweep.py

Purpose:
    - Read devices from devices.csv
    - Ping each device IP using the OS 'ping' command
    - Show whether each device is reachable (UP) or not (DOWN)

This version is written for Windows (uses 'ping -n').
"""

import csv
import subprocess

INVENTORY_FILE = "devices.csv"


def ping_host(ip):
    """
    Ping a single IP address.

    Returns:
        True  -> if ping successful
        False -> if ping fails or error occurs
    """
    # For Windows:
    #   -n 2   -> send 2 echo requests
    #   -w 500 -> 500ms timeout for each reply
    cmd = ["ping", "-n", "2", "-w", "500", ip]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        # returncode 0 normally means "success"
        if result.returncode == 0:
            return True
        return False
    except Exception as e:
        print(f"[ERROR] Failed to ping {ip}: {e}")
        return False


def main():
    devices = []

    # Load devices from CSV
    with open(INVENTORY_FILE, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            devices.append(
                {
                    "hostname": row["hostname"].strip(),
                    "ip": row["ip"].strip(),
                }
            )

    if not devices:
        print("[ERROR] No devices in inventory.")
        return

    print(f"Pinging {len(devices)} device(s)...\n")

    # Ping each device
    for dev in devices:
        hostname = dev["hostname"]
        ip = dev["ip"]
        reachable = ping_host(ip)
        status = "UP" if reachable else "DOWN"
        print(f"{hostname:20} {ip:15} -> {status}")


if __name__ == "__main__":
    main()
