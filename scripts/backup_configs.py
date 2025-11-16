"""
backup_configs.py

Purpose:
    - Read a list of devices from devices.csv
    - Connect to each device using Netmiko (SSH)
    - Run 'show running-config'
    - Save the output into a timestamped file in the 'backups' folder

This script is safe to run in a lab environment.
"""

import csv
import os
from datetime import datetime

from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoAuthenticationException, NetmikoTimeoutException

# Name of the CSV inventory file
INVENTORY_FILE = "devices.csv"

# Folder where backups will be stored
BACKUP_DIR = "backups"


def load_devices(csv_file):
    """
    Read devices from CSV and return a list of device dictionaries.

    Each row in CSV should contain:
        hostname, ip, username, password, device_type, port
    """
    devices = []

    with open(csv_file, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Build the device dict in the format Netmiko expects
            device = {
                "hostname": row["hostname"].strip(),
                "device_type": row["device_type"].strip(),
                "host": row["ip"].strip(),
                "username": row["username"].strip(),
                "password": row["password"].strip(),
                "port": int(row["port"]),
            }
            devices.append(device)

    return devices


def backup_device(device):
    """
    Connect to a single device and back up its running-config.
    """
    hostname = device["hostname"]
    ip = device["host"]

    print(f"\n=== Backing up {hostname} ({ip}) ===")

    # Try to connect using Netmiko
    try:
        conn = ConnectHandler(
            device_type=device["device_type"],
            host=device["host"],
            username=device["username"],
            password=device["password"],
            port=device["port"],
        )
    except NetmikoAuthenticationException:
        print(f"[ERROR] Authentication failed for {hostname}")
        return
    except NetmikoTimeoutException:
        print(f"[ERROR] Timeout while connecting to {hostname}")
        return
    except Exception as e:
        print(f"[ERROR] Unexpected error connecting to {hostname}: {e}")
        return

    # Once connected, run the command
    try:
        output = conn.send_command("show running-config")
    except Exception as e:
        print(f"[ERROR] Failed to get running-config from {hostname}: {e}")
        conn.disconnect()
        return
    finally:
        # Always disconnect at the end
        conn.disconnect()

    # Make sure backup directory exists
    os.makedirs(BACKUP_DIR, exist_ok=True)

    # Use timestamp in file name to avoid overwriting
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    filename = f"{hostname}_running-config_{timestamp}.cfg"
    filepath = os.path.join(BACKUP_DIR, filename)

    # Save output to file
    try:
        with open(filepath, "w") as f:
            f.write(output)
        print(f"[OK] Saved backup to {filepath}")
    except Exception as e:
        print(f"[ERROR] Could not write backup file for {hostname}: {e}")


def main():
    print(f"Loading devices from {INVENTORY_FILE} ...")
    devices = load_devices(INVENTORY_FILE)

    if not devices:
        print("[ERROR] No devices found in inventory.")
        return

    # Backup each device one by one
    for dev in devices:
        backup_device(dev)


if __name__ == "__main__":
    main()
