import time
import json
import random
from datetime import datetime

# -----------------------------
# Configuration
# -----------------------------
DELAY = 4  # seconds per step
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
class EIR:
    def __init__(self):
        self.blacklist = set()

    def check(self, imsi):
        if imsi in self.blacklist:
            log_event(f"EIR: IMSI={imsi} is blacklisted!")
            return False
        log_event(f"EIR: IMSI={imsi} is allowed")
        return True

class AUC:
    def generate_triplet(self, ki):
        rand = random.randint(100000, 999999)
        sres = (ki * rand) % 1000000
        kc = (ki + rand) % 1000000
        return rand, sres, kc

class HLR:
    def __init__(self):
        self.subscribers = {}  # phone -> {'imsi', 'ki', 'location'}

    def register_subscriber(self, phone, imsi, ki):
        self.subscribers[phone] = {'imsi': imsi, 'ki': ki, 'location': None}
        log_event(f"HLR: Registered {phone} with IMSI={imsi} and Ki")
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
    def __init__(self, name, hlr, auc, eir):
        self.name = name
        self.hlr = hlr
        self.auc = auc
        self.eir = eir
        self.subscribers = {}  # phone -> status
        self.tmsi_map = {}     # phone -> tmsi

    def assign_tmsi(self, phone):
        tmsi = random.randint(1000, 9999)
        self.tmsi_map[phone] = tmsi
        log_event(f"VLR: Assigned temporary TMSI={tmsi} to {phone}")
        time.sleep(DELAY)
        return tmsi

    def register_subscriber(self, phone):
        log_event(f"VLR:{self.name}: Checking subscriber {phone}")
        time.sleep(DELAY)
        location = self.hlr.query_location(phone)

        # Check EIR
        if phone not in self.hlr.subscribers:
            log_event(f"VLR:{self.name}: {phone} not found in HLR. Cannot register.")
            return False
        imsi = self.hlr.subscribers[phone]['imsi']
        if not self.eir.check(imsi):
            log_event(f"Call aborted: {phone} blocked by EIR")
            return False

        # Authenticate via AUC
        ki = self.hlr.subscribers[phone]['ki']
        rand, expected_sres, kc = self.auc.generate_triplet(ki)
        log_event(f"AUC: Generated challenge RAND={rand}")
        time.sleep(DELAY)
        log_event(f"MSC/VLR: Sending RAND={rand} to mobile {phone}")
        time.sleep(DELAY)

        # Mobile calculates SRES
        mobile_sres = (ki * rand) % 1000000
        log_event(f"Mobile {phone}: Calculates SRES={mobile_sres} and sends back")
        time.sleep(DELAY)

        # MSC/VLR verifies SRES
        log_event(f"MSC/VLR: Expected SRES={expected_sres}, Received SRES={mobile_sres}")
        time.sleep(DELAY)
        if expected_sres == mobile_sres:
            log_event(f"VLR:{self.name}: {phone} authenticated successfully!")
            self.subscribers[phone] = 'registered'
            self.hlr.update_location(phone, self.name)
            tmsi = self.assign_tmsi(phone)
            return True
        else:
            log_event(f"VLR:{self.name}: {phone} failed authentication")
            return False

# -----------------------------
# Radio & Paging
# -----------------------------
def page_mobile(bsc_name, bts_name, dest_phone, tmsi):
    log_event(f"BSC {bsc_name}: Instructing BTS {bts_name} to page mobile {dest_phone}")
    time.sleep(DELAY)
    log_event(f"BTS {bts_name}: Broadcasting page on RACH/BCCH for TMSI={tmsi}")
    time.sleep(DELAY)
    log_event(f"Mobile {dest_phone}: Receives page, responds on RACH/SDCCH")
    time.sleep(DELAY)

# -----------------------------
# MSC
# -----------------------------
class MSC:
    def __init__(self, name, vlr, hlr):
        self.name = name
        self.vlr = vlr
        self.hlr = hlr

    def call(self, origin_phone, dest_phone):
        log_event(f"MSC: Starting call from {origin_phone} to {dest_phone}")
        time.sleep(DELAY)

        # Step 1: Originating Mobile → BTS → BSC → MSC
        log_event(f"Radio: Mobile {origin_phone} sends RACH request")
        time.sleep(DELAY)
        log_event(f"Radio: BTS broadcasts BCCH")
        time.sleep(DELAY)
        log_event(f"Radio: Mobile {origin_phone} switches to SDCCH")
        time.sleep(DELAY)
        log_event("BTS → BSC → MSC signaling forwarded")
        time.sleep(DELAY)

        # Authenticate origin
        if origin_phone not in self.vlr.subscribers:
            log_event(f"Originating Mobile {origin_phone} not authenticated. Registering via VLR/HLR")
            if not self.vlr.register_subscriber(origin_phone):
                log_event("Call aborted: Originating mobile failed authentication\n")
                return
        origin_tmsi = self.vlr.tmsi_map[origin_phone]
        log_event(f"Originating Mobile {origin_phone} successfully authenticated (TMSI={origin_tmsi})\n")

        # Authenticate destination
        if dest_phone not in self.vlr.subscribers:
            log_event(f"Destination Mobile {dest_phone} not found locally. Registering via VLR/HLR")
            if not self.vlr.register_subscriber(dest_phone):
                log_event("Call aborted: Destination failed authentication\n")
                return
        dest_tmsi = self.vlr.tmsi_map[dest_phone]

        # Paging flow
        page_mobile("BSC1", "BTS1", dest_phone, dest_tmsi)

        # TCH assignment
        log_event(f"TCH assigned: {origin_phone} ↔ {dest_phone}, call ongoing\n")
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
        ki = int(input("Enter Ki for this phone (integer): "))
        hlr.register_subscriber(phone, imsi, ki)
    print("Subscriber registration finished.\n")

def make_call(msc):
    origin_phone = input("Enter originating phone number: ")
    dest_phone = input("Enter destination phone number: ")
    msc.call(origin_phone, dest_phone)

# -----------------------------
# Main Program
# -----------------------------
def main():
    print("=== Mini GSM + SS7 Simulation with IMSI/TMSI, Paging & Authentication ===\n")
    hlr = HLR()
    eir = EIR()
    auc = AUC()
    vlr1 = VLR("VLR1", hlr, auc, eir)
    msc1 = MSC("MSC1", vlr1, hlr)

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
