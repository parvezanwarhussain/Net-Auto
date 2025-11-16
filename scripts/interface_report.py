"""
interface_report.py

Purpose:
    - Connect to each device in devices.csv
    - Run:
        * 'show interfaces'
        * 'show interfaces | include line protocol|input rate|output rate'
    - Save:
        * Full interface details
        * Short utilisation summary

Reports are saved in the 'reports' folder.
"""

import csv
import os

from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoAuthenticationException, NetmikoTimeoutException

INVENTORY_FILE = "devices.csv"
REPORT_DIR = "reports"


def load_devices(csv_file):
    """
    Load device list from CSV.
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


def collect_interface_report(device):
    """
    Connect to a device and gather interface information.
    """
    hostname = device["hostname"]
    ip = device["host"]

    print(f"\n=== Collecting interface report from {hostname} ({ip}) ===")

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

    try:
        # Full interface details (large command)
        full_output = conn.send_command("show interfaces")

        # Filtered view for quick utilisation check
        # We include:
        #   - lines with "line protocol"
        #   - lines with "input rate"
        #   - lines with "output rate"
        util_output = conn.send_command("show interfaces | include line protocol|input rate|output rate")
    except Exception as e:
        print(f"[ERROR] Failed to collect interface data from {hostname}: {e}")
        conn.disconnect()
        return
    finally:
        conn.disconnect()

    # Make sure report directory exists
    os.makedirs(REPORT_DIR, exist_ok=True)

    # File names for this device
    full_file = os.path.join(REPORT_DIR, f"{hostname}_interfaces_full.txt")
    util_file = os.path.join(REPORT_DIR, f"{hostname}_interfaces_util.txt")

    # Write full output
    with open(full_file, "w") as f:
        f.write(full_output)

    # Write summarised utilisation output
    with open(util_file, "w") as f:
        f.write(util_output)

    print(f"[OK] Saved full interface report to {full_file}")
    print(f"[OK] Saved utilisation summary to {util_file}")


def main():
    devices = load_devices(INVENTORY_FILE)

    if not devices:
        print("[ERROR] No devices in inventory.")
        return

    for dev in devices:
        collect_interface_report(dev)


if __name__ == "__main__":
    main()
