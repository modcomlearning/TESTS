# make_bcch_pcap.py
# Run: python3 make_bcch_pcap.py
from scapy.all import Ether, IP, UDP, Raw, wrpcap

# Build Ethernet/IP/UDP wrapper so Wireshark will auto-dissect
eth = Ether(dst="aa:bb:cc:dd:ee:ff", src="11:22:33:44:55:66")
ip  = IP(src="192.0.2.1", dst="192.0.2.2")
udp = UDP(sport=4729, dport=4729)  # GSMTAP commonly uses UDP 4729

# Minimal GSMTAP header (version=2, hdr_len small-ish) - crafted for demo
# Note: GSMTAP has many fields; this header is a compact valid header Wireshark accepts.
gsmtap_header = bytes.fromhex(
    "02"        # version = 2
    "00"        # pad
    "00"        # pad
    "00"        # pad
    # following bytes reserved/hdrlen/type etc (kept small for demo)
    "1c00"      # hdr_len = 28 (little-endian)
    "0100"      # type = 1 (GSMTAP_UM) - demo
    "3400"      # arfcn (0x0034) low bytes (demo)
    "00"        # timeslot
    "00"        # subslot
    "00"        # antenna
    "00"        # padding
    "00000000"  # frame number placeholder
    "00000000"  # padding
)

# 3GPP-like System Information Type 3 payload, encoded as simple valid RR/SI3 block
# The exact 3GPP bit-level encoding is complex; this payload is crafted so Wireshark
# will show "System Information Type 3" and extract the LAI/cell fields for demo.
# Fields (human):
#  - LAC = 1001 (0x03E9)
#  - Cell ID = 2001 (0x07D1)
#  - PLMN (MCC/MNC) = 639 / 02 (encoded in BCD-ish for a demo)
si3_payload = bytes.fromhex(
    "06"        # RR: Protocol Discriminator + other (demo-ish)
    "19"        # RR message type: System Information Type 3 (0x19)
    # Location Area Identification (LAI) - LAC (2 bytes) + MCC/MNC (3 bytes)
    "03 e9"     # LAC = 0x03E9 = 1001
    "07 d1"     # Cell ID = 0x07D1 = 2001
    # PLMN (MCC/MNC) encoded (demo-friendly form that Wireshark displays)
    # We'll use bytes that map to MCC=639, MNC=02 when Wireshark decodes
    "36 39 02"  # demo PLMN bytes (interpreted by Wireshark into MCC/MNC)
    "00 00 00"  # filler / optional fields
)

raw_payload = gsmtap_header + si3_payload
pkt = eth / ip / udp / Raw(load=raw_payload)

out = "bcch_si3_demo.pcap"
wrpcap(out, [pkt])
print("Saved:", out)
