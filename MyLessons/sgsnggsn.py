import time

# -------------------------
# Core Network Nodes
# -------------------------
class HLR:
    def __init__(self):
        # phone_number: {"imsi": ..., "kc": ...}
        self.subscribers = {}

    def register(self, phone, imsi, kc):
        self.subscribers[phone] = {"imsi": imsi, "kc": kc}
        print(f"[HLR] ✅ Registered {phone} → IMSI={imsi}, Kc={kc}\n")

    def query(self, phone):
        print(f"[SIGTRAN/SCTP] HLR receives query for {phone} (SCCP → TCAP → MAP)")
        time.sleep(2)
        if phone in self.subscribers:
            details = self.subscribers[phone]
            print(f"[HLR] Found subscriber {phone}: IMSI={details['imsi']}, Kc={details['kc']}\n")
            return details
        else:
            print(f"[HLR] ❌ Subscriber {phone} not found\n")
            return None

    def show_all(self):
        print("\n--- [HLR Subscriber Database] ---")
        if not self.subscribers:
            print("No subscribers registered in HLR.\n")
        else:
            for phone, details in self.subscribers.items():
                print(f"MSISDN={phone}, IMSI={details['imsi']}, Kc={details['kc']}")
        print("---------------------------------\n")


class VLR:
    def __init__(self, hlr):
        self.hlr = hlr
        self.registered = {}  # phone_number: IMSI

    def locate(self, phone):
        print(f"[SIGTRAN/SCTP] VLR checks location for {phone} (SCCP → TCAP → MAP)")
        time.sleep(2)
        details = self.hlr.query(phone)
        if details:
            self.registered[phone] = details["imsi"]
            print(f"[VLR] Subscriber {phone} located and registered\n")
            return True
        return False


class Firewall:
    def __init__(self, trusted_nodes):
        self.trusted_nodes = trusted_nodes

    def inspect(self, src, dst, layer, msg):
        if src not in self.trusted_nodes:
            print(f"[Firewall] ❌ Blocked rogue message from {src} to {dst} ({layer}): {msg}\n")
            return False
        print(f"[Firewall] ✅ Allowed message: {src} → {dst} ({layer}): {msg}\n")
        return True


# -------------------------
# MSC + SGSN Nodes
# -------------------------
class MSC:
    def __init__(self, vlr, firewall):
        self.vlr = vlr
        self.firewall = firewall

    def setup_call(self, caller, receiver):
        print(f"\n[MSC] Call setup from {caller} → {receiver}")
        self.send_ss7("MSC", "VLR", ["SCCP", "TCAP", "MAP"], f"Locate {caller}")
        if caller not in self.vlr.registered:
            print(f"[MSC] Caller {caller} not registered. Querying VLR/HLR...")
            if not self.vlr.locate(caller):
                print("[MSC] Call failed: Caller not authenticated\n")
                return

        self.send_ss7("MSC", "VLR", ["SCCP", "TCAP", "MAP"], f"Locate {receiver}")
        if receiver not in self.vlr.registered:
            print(f"[MSC] Receiver {receiver} not registered. Paging via BSC/BTS...")
            if not self.vlr.locate(receiver):
                print("[MSC] Call failed: Receiver not available\n")
                return

        print("[MSC] Authentication and location check complete")
        time.sleep(2)
        print("[Radio] Paging receiver using BCCH/RACH/SDCCH...")
        time.sleep(2)
        print("[Radio] Assigning TCH for voice call...")
        time.sleep(2)
        print("[MSC] 📞 Call connected! TCH allocated\n")

    def send_ss7(self, src, dst, layers, msg):
        print(f"[SIGTRAN/SCTP] Sending message from {src} to {dst} through IP transport")
        for layer in layers:
            print(f"[{layer}] {src} → {dst}: {msg}")
            time.sleep(1)
            # Optional injection
            self.inject_message_step(src, dst)

    def inject_message_step(self, src, dst):
        student_input = input("Inject message? (y/n): ").strip().lower()
        if student_input == "y":
            msg_input = input("Enter message (src,dst,layer,message): ").strip()
            try:
                s, d, l, m = [x.strip() for x in msg_input.split(",", 3)]
                self.firewall.inspect(s, d, l, m)
            except Exception:
                print("[Error] Wrong format! Use: src,dst,layer,message\n")


class SGSN:
    def __init__(self, hlr, firewall):
        self.hlr = hlr
        self.sessions = {}
        self.firewall = firewall

    def authenticate(self, phone):
        print(f"[SGSN] Authenticating {phone} via HLR triplet")
        time.sleep(2)
        details = self.hlr.query(phone)
        if details:
            print(f"[SGSN] ✅ {phone} authenticated successfully (IMSI={details['imsi']})")
            return True
        else:
            print(f"[SGSN] ❌ Authentication failed for {phone}")
            return False

    def create_session(self, phone):
        self.send_ss7("SGSN", "HLR", ["SCCP", "TCAP", "MAP"], f"Authenticate {phone}")
        if self.authenticate(phone):
            self.sessions[phone] = "PDP context active"
            print(f"[SGSN] 📶 Packet session created for {phone}\n")
            data = input("Enter website/data to send: ")
            print(f"[GGSN] 🌐 Forwarding data for {phone}: {data}\n")
        else:
            print("[SGSN] 🚫 Session denied: Subscriber not in HLR\n")

    def send_ss7(self, src, dst, layers, msg):
        print(f"[SIGTRAN/SCTP] Sending message from {src} to {dst} through IP transport")
        for layer in layers:
            print(f"[{layer}] {src} → {dst}: {msg}")
            time.sleep(1)
            student_input = input("Inject message? (y/n): ").strip().lower()
            if student_input == "y":
                msg_input = input("Enter message (src,dst,layer,message): ").strip()
                try:
                    s, d, l, m = [x.strip() for x in msg_input.split(",", 3)]
                    self.firewall.inspect(s, d, l, m)
                except Exception:
                    print("[Error] Wrong format! Use: src,dst,layer,message\n")


# -------------------------
# Radio Channels Simulation
# -------------------------
def radio_flow(caller, receiver):
    print(f"[Radio] {caller} requests access via RACH")
    time.sleep(2)
    print(f"[Radio] Broadcast BCCH to {receiver}")
    time.sleep(2)
    print(f"[Radio] Assign SDCCH for signaling")
    time.sleep(2)
    print(f"[Radio] Assign TCH for voice/data")
    time.sleep(2)


# -------------------------
# Setup
# -------------------------
hlr = HLR()
vlr = VLR(hlr)
fw = Firewall(trusted_nodes=["BSC", "MSC", "VLR", "HLR", "SGSN", "GGSN"])
msc = MSC(vlr, fw)
sgsn = SGSN(hlr, fw)

# -------------------------
# Main Menu Loop
# -------------------------
while True:
    print("\n--- GSM Network Simulation ---")
    print("1. Circuit-switched Call (Voice)")
    print("2. Packet-switched Data Access (GPRS/EDGE)")
    print("3. Add Subscriber to HLR")
    print("4. Show HLR Subscribers")
    print("5. Exit")
    choice = input("Select an option: ")

    if choice == "1":
        print("\n--- Circuit-switched Call ---")
        caller = input("Enter caller phone number: ")
        receiver = input("Enter receiver phone number: ")
        radio_flow(caller, receiver)
        msc.setup_call(caller, receiver)

    elif choice == "2":
        print("\n--- Packet-switched Data Access ---")
        phone = input("Enter mobile phone number: ")
        sgsn.create_session(phone)

    elif choice == "3":
        phone = input("Enter MSISDN: ")
        imsi = input("Enter IMSI: ")
        kc = input("Enter Kc (cipher key): ")
        hlr.register(phone, imsi, kc)

    elif choice == "4":
        hlr.show_all()

    elif choice == "5":
        print("Exiting simulation...")
        break

    else:
        print("Invalid choice. Try again.")
