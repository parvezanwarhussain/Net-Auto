"""
backup_and_diff.py

Purpose:
    - For each device:
        1. Pull 'show running-config'
        2. Save new backup file in 'backups' folder
        3. Compare with the previous backup file for that device
        4. If there are differences, save a diff file in 'diffs' folder

This helps you see what changed in the configuration over time.
"""

import csv
import os
import glob
from datetime import datetime
import difflib

from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoAuthenticationException, NetmikoTimeoutException

INVENTORY_FILE = "devices.csv"
BACKUP_DIR = "backups"
DIFF_DIR = "diffs"


def load_devices(csv_file):
    """
    Load devices from CSV.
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


def get_latest_backup(hostname):
    """
    Find the most recent backup file for a given hostname.

    It looks for files matching:
        backups/<hostname>_running-config_*.cfg

    Returns:
        Path to latest file (string) or None if none exist.
    """
    pattern = os.path.join(BACKUP_DIR, f"{hostname}_running-config_*.cfg")
    files = sorted(glob.glob(pattern))

    if not files:
        return None

    # Sorted list: last item is latest by name (timestamp in name)
    return files[-1]


def backup_and_compare(device):
    """
    Back up running-config and compare with previous backup.
    """
    hostname = device["hostname"]
    ip = device["host"]

    print(f"\n=== {hostname} ({ip}) ===")

    # Connect to device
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

    # Get running-config
    try:
        running_config = conn.send_command("show running-config")
    except Exception as e:
        print(f"[ERROR] Failed to pull running-config from {hostname}: {e}")
        conn.disconnect()
        return
    finally:
        conn.disconnect()

    # Ensure directories exist
    os.makedirs(BACKUP_DIR, exist_ok=True)
    os.makedirs(DIFF_DIR, exist_ok=True)

    # Create new backup file
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    new_file = os.path.join(BACKUP_DIR, f"{hostname}_running-config_{timestamp}.cfg")

    with open(new_file, "w") as f:
        f.write(running_config)

    print(f"[OK] New backup saved to {new_file}")

    # Find previous backup (if any)
    old_file = get_latest_backup(hostname)

    # If there was a previous file and it's not the same one we just created
    if old_file and old_file != new_file:
        print(f"Comparing with previous backup: {old_file}")

        with open(old_file) as f_old, open(new_file) as f_new:
            old_lines = f_old.readlines()
            new_lines = f_new.readlines()

        # Use difflib to generate a unified diff
        diff = list(
            difflib.unified_diff(
                old_lines,
                new_lines,
                fromfile=old_file,
                tofile=new_file,
            )
        )

        if diff:
            diff_file = os.path.join(DIFF_DIR, f"{hostname}_diff_{timestamp}.txt")
            with open(diff_file, "w") as f_diff:
                f_diff.writelines(diff)
            print(f"[CHANGE] Config drift detected. Diff saved to {diff_file}")
        else:
            print("[NO CHANGE] No differences between configs.")
    else:
        print("[INFO] No previous backup found to compare against.")


def main():
    devices = load_devices(INVENTORY_FILE)

    if not devices:
        print("[ERROR] No devices in inventory.")
        return

    for dev in devices:
        backup_and_compare(dev)


if __name__ == "__main__":
    main()
