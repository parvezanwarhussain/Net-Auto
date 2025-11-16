"""
push_config.py

Purpose:
    - Load devices from devices.csv
    - Connect to each device using Netmiko
    - Push a small set of configuration commands
    - Show the output of the changes

Use this ONLY in lab / sandbox environments.
"""

import csv

from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoAuthenticationException, NetmikoTimeoutException

INVENTORY_FILE = "devices.csv"

# Example configuration to push
# You can edit these commands for your lab
CONFIG_COMMANDS = [
    "ip name-server 8.8.8.8",
    "ip name-server 8.8.4.4",
    "ip domain-name lab.local",
    "banner motd ^CManaged by Python automation (LAB ONLY)^C",
]


def load_devices(csv_file):
    """
    Load device details from CSV into a list of dictionaries.
    """
    devices = []

    with open(csv_file, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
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


def push_config_to_device(device):
    """
    Connect to a single device and push CONFIG_COMMANDS.
    """
    hostname = device["hostname"]
    ip = device["host"]

    print(f"\n=== Connecting to {hostname} ({ip}) ===")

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

    # Use send_config_set for configuration mode
    print(f"Sending configuration commands to {hostname} ...")
    try:
        output = conn.send_config_set(CONFIG_COMMANDS)
        print(output)
        print(f"[OK] Configuration applied to {hostname}")
    except Exception as e:
        print(f"[ERROR] Failed to push config to {hostname}: {e}")
    finally:
        conn.disconnect()


def main():
    devices = load_devices(INVENTORY_FILE)

    if not devices:
        print("[ERROR] No devices in inventory.")
        return

    print(f"Devices loaded: {len(devices)}")
    confirm = input("Are you sure you want to push config to ALL devices? (yes/no): ").strip().lower()

    if confirm != "yes":
        print("Aborting without changes.")
        return

    for dev in devices:
        push_config_to_device(dev)


if __name__ == "__main__":
    main()
