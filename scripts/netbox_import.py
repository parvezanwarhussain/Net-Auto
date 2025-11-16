"""
netbox_import.py

Purpose:
    - Connect to a NetBox API
    - Query devices (for example: Cisco devices that are active)
    - Write them to devices.csv in the same format as used by your scripts

Note:
    - You need 'pynetbox' installed:
        pip install pynetbox
"""

import csv

import pynetbox

# === EDIT THESE FOR YOUR LAB ===
NETBOX_URL = "http://netbox.local"      # Example: "https://netbox.example.com"
NETBOX_TOKEN = "YOUR_NETBOX_TOKEN_HERE"  # Get this from NetBox UI
OUTPUT_CSV = "devices.csv"

# Optional filters for NetBox query
MANUFACTURER_NAME = "Cisco"  # Change or set to None
DEVICE_ROLE = None           # Example: "core-switch", or leave None


def main():
    """
    Query NetBox and write result to devices.csv
    """
    # Create API object
    nb = pynetbox.api(NETBOX_URL, token=NETBOX_TOKEN)

    # Build filter dictionary
    filters = {"status": "active"}  # Only active devices

    if MANUFACTURER_NAME:
        filters["manufacturer"] = MANUFACTURER_NAME

    if DEVICE_ROLE:
        filters["role"] = DEVICE_ROLE

    print(f"Querying NetBox with filters: {filters}")

    # Query devices
    devices = nb.dcim.devices.filter(**filters)

    if not devices:
        print("No devices returned from NetBox.")
        return

    # Open CSV for writing (overwrite existing file)
    with open(OUTPUT_CSV, "w", newline="") as f:
        fieldnames = ["hostname", "ip", "username", "password", "device_type", "port"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for dev in devices:
            # Device must have a primary IP set
            if not dev.primary_ip:
                continue

            # primary_ip.address looks like "10.10.20.48/24"
            ip = str(dev.primary_ip.address.split("/")[0])

            # For associate level, we hard-code username/password/device_type
            # In a real environment, you'd pull these from secrets or custom fields
            row = {
                "hostname": dev.name,
                "ip": ip,
                "username": "developer",      # placeholder
                "password": "C1sco12345",     # placeholder
                "device_type": "cisco_ios",   # could map from platform.slug
                "port": 22,
            }

            writer.writerow(row)
            print(f"Added {dev.name} ({ip})")

    print(f"\n[OK] Written devices to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
