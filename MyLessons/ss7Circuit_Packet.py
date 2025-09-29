import random

# ---------------- Core Network Elements ---------------- #

class HLR:
    def __init__(self):
        self.subscribers = {}  # msisdn -> {imsi, ki}

    def register(self, msisdn, imsi, ki):
        self.subscribers[msisdn] = {"imsi": imsi, "ki": ki}
        print(f"[HLR] Registered subscriber {msisdn} with IMSI {imsi}")

    def authenticate(self, msisdn):
        if msisdn not in self.subscribers:
            print(f"[HLR] Authentication failed: {msisdn} not found")
            return None
        rand = random.randint(1000, 9999)
        sres = rand ^ self.subscribers[msisdn]["ki"]
        print(f"[AUC] Generated RAND={rand} for {msisdn}")
        return rand, sres


class VLR:
    def __init__(self):
        self.registered = {}  # msisdn -> imsi

    def attach(self, msisdn, imsi):
        self.registered[msisdn] = imsi
        print(f"[VLR] Subscriber {msisdn} (IMSI {imsi}) attached to local MSC")


class SGSN:
    def __init__(self):
        self.sessions = {}  # msisdn -> ip

    def attach(self, msisdn):
        ip = f"10.0.{random.randint(1, 99)}.{random.randint(1, 254)}"
        self.sessions[msisdn] = ip
        print(f"[SGSN] Subscriber {msisdn} allocated IP {ip} (PDP context created)")
        return ip

    def send_to_ggsn(self, msisdn, url, ggsn):
        if msisdn not in self.sessions:
            print(f"[SGSN] ❌ No session for {msisdn}")
            return
        ip = self.sessions[msisdn]
        print(f"[SGSN] Forwarding packet data from {msisdn} ({ip}) to GGSN for {url}")
        ggsn.resolve_and_deliver(msisdn, ip, url)


class GGSN:
    def resolve_and_deliver(self, msisdn, ip, url):
        print(f"[GGSN] DNS lookup for {url} ...")
        server_ip = f"142.250.{random.randint(0,255)}.{random.randint(0,255)}"
        print(f"[GGSN] {url} resolved to {server_ip}")
        print(f"[GGSN] Creating GTP-U tunnel back to SGSN for {msisdn}")
        print(f"[GGSN] Delivering packets from {url} ({server_ip}) → MS {msisdn} ({ip}) via BTS [PDCH]")


class Firewall:
    def inspect(self, src, dst, layer, message, ip=False):
        fw_type = "SIGTRAN/IP" if ip else "SS7"
        if "attack" in message.lower() or "unauthorized" in message.lower():
            print(f"[Firewall-{fw_type}] ❌ Blocked malicious: {src} → {dst} ({layer}): {message}")
        else:
            print(f"[Firewall-{fw_type}] ✅ Allowed: {src} → {dst} ({layer}): {message}")


# ---------------- Simulation ---------------- #

def circuit_switched(msisdn, imsi, ki, hlr, vlr, fw):
    print("\n=== Circuit-Switched Call Setup ===")

    # Channels
    print("[MS] Sending RACH to request channel")
    print("[BTS] Broadcasting BCCH system info")
    print("[BSC] Assigning SDCCH for signaling")

    # Authentication
    rand, sres = hlr.authenticate(msisdn)
    ms_response = rand ^ ki
    if ms_response == sres:
        print("[MS] Authentication success (SRES matches AUC)")
        vlr.attach(msisdn, imsi)
        print("[MSC] Checking EIR for valid device IMEI → OK")
    else:
        print("[MS] Authentication failed")
        return

    # Firewall demo
    inject = input("Inject SS7 message? (y/n): ").strip().lower()
    if inject == "y":
        msg = input("Enter SS7 message (src,dst,layer,message): ")
        src, dst, layer, message = msg.split(",")
        fw.inspect(src, dst, layer, message)


def packet_switched(msisdn, imsi, ki, sgsn, ggsn, fw):
    print("\n=== Packet-Switched Data Session ===")

    # Attach
    ip = sgsn.attach(msisdn)

    while True:
        url = input("Enter website to visit (or 'exit'): ").strip()
        if url.lower() == "exit":
            break
        sgsn.send_to_ggsn(msisdn, url, ggsn)

        # Firewall demo
        inject = input("Inject SIGTRAN/IP message? (y/n): ").strip().lower()
        if inject == "y":
            msg = input("Enter IP/SIGTRAN message (src,dst,layer,message): ")
            src, dst, layer, message = msg.split(",")
            fw.inspect(src, dst, layer, message, ip=True)


def main():
    hlr, vlr, sgsn, ggsn, fw = HLR(), VLR(), SGSN(), GGSN(), Firewall()

    print("==== Telecom Network Teaching Simulator ====")
    msisdn = input("Enter MSISDN: ")
    imsi = input("Enter IMSI: ")
    ki = int(input("Enter secret Ki: "))
    hlr.register(msisdn, imsi, ki)

    while True:
        print("\nChoose Option:")
        print("1. Circuit-Switched Call Setup")
        print("2. Packet-Switched Data Session")
        print("3. Exit")
        choice = input("Select (1/2/3): ")

        if choice == "1":
            circuit_switched(msisdn, imsi, ki, hlr, vlr, fw)
        elif choice == "2":
            packet_switched(msisdn, imsi, ki, sgsn, ggsn, fw)
        elif choice == "3":
            break
        else:
            print("Invalid option.")


if __name__ == "__main__":
    main()
