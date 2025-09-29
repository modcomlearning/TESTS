import time
import json
from datetime import datetime

# -----------------------------
# Configuration
# -----------------------------
DELAY = 4  # seconds
LOG_FILE = "gsm_simulation_log.json"

def log_event(event):
    timestamp = datetime.now().strftime("%H:%M:%S")
    log_entry = {"timestamp": timestamp, "event": event}
    print(f"[LOG] {timestamp} - {event}")
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(log_entry) + "\n")

# -----------------------------
# Core Network Classes
# -----------------------------

class HLR:
    def __init__(self):
        self.subscribers = {}  # phone -> {'imsi', 'location'}

    def register_subscriber(self, phone, imsi):
        self.subscribers[phone] = {'imsi': imsi, 'location': None}
        log_event(f"HLR: Registered {phone} with IMSI={imsi}")
        time.sleep(DELAY)

    def query_location(self, phone):
        log_event(f"SS7: MSC queries HLR for {phone}")
        time.sleep(DELAY)
        log_event("SS7 Layer: SCCP - routing MSC → HLR")
        time.sleep(DELAY)
        log_event("SS7 Layer: TCAP - transaction for location request")
        time.sleep(DELAY)
        log_event("SS7 Layer: MAP - 'Provide Subscriber Location'")
        time.sleep(DELAY)
        if phone in self.subscribers:
            loc = self.subscribers[phone]['location']
            if loc:
                log_event(f"HLR: {phone} located at {loc}")
            else:
                log_event(f"HLR: {phone} not registered in any VLR")
            return loc
        else:
            log_event(f"HLR: {phone} not found")
            return None

    def update_location(self, phone, vlr_name):
        if phone in self.subscribers:
            self.subscribers[phone]['location'] = vlr_name
            log_event(f"HLR: Updated location of {phone} to {vlr_name}")

class VLR:
    def __init__(self, name, hlr):
        self.name = name
        self.hlr = hlr
        self.subscribers = {}  # phone -> status

    def register_subscriber(self, phone):
        log_event(f"VLR:{self.name}: {phone} not found locally, querying HLR")
        time.sleep(DELAY)
        log_event("SS7: SCCP → TCAP → MAP messages for subscriber info")
        time.sleep(DELAY)
        location = self.hlr.query_location(phone)
        if location is None or location != self.name:
            self.hlr.update_location(phone, self.name)
        self.subscribers[phone] = 'registered'
        log_event(f"VLR:{self.name}: {phone} registered")
        time.sleep(DELAY)

class MSC:
    def __init__(self, name, vlr):
        self.name = name
        self.vlr = vlr

    def call(self, origin_phone, dest_phone):
        log_event(f"MSC:{self.name} initiating call from {origin_phone} to {dest_phone}")
        time.sleep(DELAY)

        # Step 1: Originating Mobile → BTS
        log_event(f"Radio: Mobile {origin_phone} sends RACH request")
        time.sleep(DELAY)
        log_event(f"Radio: BTS broadcasts BCCH")
        time.sleep(DELAY)
        log_event(f"Radio: Mobile {origin_phone} switches to SDCCH")
        time.sleep(DELAY)
        log_event("BTS → BSC → MSC signaling forwarded")
        time.sleep(DELAY)

        # Step 2: Authenticate Originating Mobile
        if origin_phone not in self.vlr.subscribers:
            log_event(f"Originating Mobile {origin_phone} not authenticated. Registering via VLR/HLR")
            self.vlr.register_subscriber(origin_phone)
        else:
            log_event(f"Originating Mobile {origin_phone} already registered in VLR")
            time.sleep(DELAY)

        # Step 3: Locate Destination Mobile
        log_event(f"MSC: Querying VLR/HLR for {dest_phone}")
        if dest_phone not in self.vlr.subscribers:
            log_event(f"Destination Mobile {dest_phone} not found locally. Querying HLR")
            self.vlr.register_subscriber(dest_phone)
        else:
            log_event(f"Destination Mobile {dest_phone} found in VLR")
            time.sleep(DELAY)

        # Step 4: Paging and Call Setup
        log_event(f"Paging: Locate {dest_phone} on radio channels")
        time.sleep(DELAY)
        log_event("Radio: Assign Traffic Channel (TCH)")
        time.sleep(DELAY)
        log_event(f"Call Setup Complete: {origin_phone} ↔ {dest_phone}")
        log_event("TCH active, conversation ongoing\n")
        time.sleep(DELAY)

# -----------------------------
# Interactive Functions
# -----------------------------

def register_subscribers(hlr):
    print("\n=== Subscriber Registration ===")
    while True:
        phone = input("Enter phone number (or 'done' to finish): ")
        if phone.lower() == 'done':
            break
        imsi = input("Enter IMSI for this phone: ")
        hlr.register_subscriber(phone, imsi)
    print("Subscriber registration finished.\n")

def make_call(msc):
    origin_phone = input("Enter originating phone number: ")
    dest_phone = input("Enter destination phone number: ")
    msc.call(origin_phone, dest_phone)

# -----------------------------
# Main Program
# -----------------------------

def main():
    print("=== Mini GSM Network + Step-by-Step SS7 Simulation ===\n")
    hlr = HLR()
    vlr1 = VLR("VLR1", hlr)
    msc1 = MSC("MSC1", vlr1)

    register_subscribers(hlr)

    while True:
        print("Options:")
        print("1. Start Call between two mobiles")
        print("2. Exit")
        choice = input("Choose an option: ")
        if choice == '1':
            make_call(msc1)
        elif choice == '2':
            print("Exiting simulation.")
            break
        else:
            print("Invalid choice. Try again.\n")

if __name__ == "__main__":
    main()
