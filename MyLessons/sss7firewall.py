import time
from random import randint
from scapy.all import *

# -----------------------------
# GSM Network Classes
# -----------------------------

class Mobile:
    def __init__(self, phone_number, imsi, ki):
        self.phone_number = phone_number
        self.imsi = imsi
        self.ki = ki
        self.authenticated = False

class HLR:
    def __init__(self):
        self.subscribers = {}  # phone_number -> Mobile
    
    def add_subscriber(self, mobile):
        self.subscribers[mobile.phone_number] = mobile

    def query_subscriber(self, phone_number):
        return self.subscribers.get(phone_number, None)

class VLR:
    def __init__(self):
        self.registered = {}  # phone_number -> Mobile

    def register(self, mobile):
        self.registered[mobile.phone_number] = mobile

class SS7Firewall:
    def __init__(self, trusted_nodes, attack_threshold=3):
        self.trusted_nodes = trusted_nodes
        self.blocked_messages = []
        self.attack_count = 0
        self.attack_threshold = attack_threshold

    def filter_message(self, src, dst, layer, info):
        if src not in self.trusted_nodes:
            self.blocked_messages.append(f"Blocked {layer} message from {src} to {dst}: {info}")
            print(f"[FIREWALL] Blocked {layer} message from {src} to {dst}: {info}")
            self.attack_count += 1
            return False
        return True

class NMC:
    def __init__(self):
        self.log = []

    def monitor(self, src, dst, layer, info, allowed=True):
        status = "ALLOWED" if allowed else "BLOCKED"
        entry = f"NMC: {status} {layer} message {src} -> {dst} : {info}"
        self.log.append(entry)
        print(f"[NMC] {entry}")

class MSC:
    def __init__(self, hlr, vlr, firewall, nmc):
        self.hlr = hlr
        self.vlr = vlr
        self.logs = []
        self.firewall = firewall
        self.nmc = nmc
        self.call_active = False

    def send_ss7(self, src, dst, layer, info):
        allowed = self.firewall.filter_message(src, dst, layer, info)
        self.nmc.monitor(src, dst, layer, info, allowed)
        if allowed:
            self.logs.append(f"{layer} {src}->{dst}: {info}")
            print(f"[MSC] {layer} {src}->{dst}: {info}")
            return True
        return False

    def authenticate_mobile(self, mobile):
        rand = randint(1000,9999)
        sres = (mobile.ki + rand) % 10000
        print(f"[MSC] Sending RAND={rand} to {mobile.phone_number}")
        mobile_sres = (mobile.ki + rand) % 10000
        print(f"[MSC] Received SRES={mobile_sres} from {mobile.phone_number}")
        if sres == mobile_sres:
            mobile.authenticated = True
            print(f"[MSC] {mobile.phone_number} authenticated successfully.")
        else:
            print(f"[MSC] {mobile.phone_number} authentication failed.")
        return mobile.authenticated

    def place_call(self, caller_number, callee_number, bsc):
        caller = self.hlr.query_subscriber(caller_number)
        callee = self.hlr.query_subscriber(callee_number)
        if not caller:
            print(f"[ERROR] Caller {caller_number} unknown.")
            return
        if not callee:
            print(f"[ERROR] Callee {callee_number} unknown.")
            return

        if not self.authenticate_mobile(caller):
            print("[MSC] Call aborted: Caller not authenticated")
            return

        print(f"[MSC] Call setup: {caller_number} -> {callee_number}")
        steps = [
            ("MSC", "BSC", "MAP", f"Call request from {caller_number} to {callee_number}"),
            ("MSC", "VLR", "SCCP/TCAP", f"Is callee {callee_number} registered?"),
            ("MSC", "HLR", "SCCP/TCAP", f"Where is {callee_number}?"),
            ("HLR", "MSC", "SCCP/TCAP", f"Callee location info for {callee_number}"),
            ("MSC", "BSC", "MAP", f"Page {callee_number}"),
            ("BSC", "MSC", "MAP", f"{callee_number} responds to page"),
            ("MSC", "BSC", "MAP", "Assign TCH"),
            ("BSC", "MSC", "MAP", "TCH confirmed, call ongoing")
        ]

        self.call_active = True
        for src, dst, layer, info in steps:
            self.send_ss7(src, dst, layer, info)
            time.sleep(2)  # 2s for demo

        print("[MSC] Call is now active. Students can inject SS7 messages now.")
        self.interactive_loop()

    def interactive_loop(self):
        while self.call_active:
            user_input = input("\n[Student Action] Type rogue SS7 src,dst,layer,message or 'end' to finish call:\n")
            if user_input.strip().lower() == 'end':
                print("[MSC] Call ended safely.")
                self.call_active = False
                break
            try:
                src,dst,layer,message = user_input.split(",")
                src = src.strip()
                dst = dst.strip()
                layer = layer.strip()
                message = message.strip()
                self.send_ss7(src,dst,layer,message)
            except ValueError:
                print("[Error] Please enter in format: src,dst,layer,message")

            if self.firewall.attack_count >= self.firewall.attack_threshold:
                print("[SECURITY] Too many suspicious messages! Dropping call to safeguard users.")
                self.call_active = False
                break

# -----------------------------
# Setup Network
# -----------------------------
hlr = HLR()
vlr = VLR()
nmc = NMC()
firewall = SS7Firewall(trusted_nodes=["MSC","HLR","VLR","BSC"], attack_threshold=3)
msc = MSC(hlr, vlr, firewall, nmc)

# Add two mobiles
mobile_a = Mobile("0700000001", "IMSI001", ki=1234)
mobile_b = Mobile("0700000002", "IMSI002", ki=5678)
hlr.add_subscriber(mobile_a)
hlr.add_subscriber(mobile_b)

# -----------------------------
# Start Interactive Call
# -----------------------------
msc.place_call("0700000001", "0700000002", bsc="BSC1")

# -----------------------------
# Generate dummy SS7 PCAP
# -----------------------------
packets = []
ss7_all_msgs = msc.logs + nmc.log + firewall.blocked_messages
for i, msg in enumerate(ss7_all_msgs, start=1):
    pkt = Ether()/IP(src="192.168.0.1", dst="192.168.0.2")/UDP(sport=2000+i, dport=3000+i)
    pkt = pkt/Raw(load=msg.encode())
    packets.append(pkt)
wrpcap("ss7_interactive_simulation.pcap", packets)
print("\nDummy SS7 PCAP generated: ss7_interactive_simulation.pcap")



# Example inputs for student when code asks
#     1. Malicious node trying to query HLR:
#             ROGUE_NODE,HLR,SCCP,Fake location query for 0700000002
#       2. Rogue node trying to spoof MSC:
#             ROGUE_NODE,MSC,MAP,Unauthorized call setup
#       3. Legitimate BSC message (won’t be blocked):
#            BSC,MSC,MAP,Page 0700000002