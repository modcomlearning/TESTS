# Simplified A5/1-style stream cipher demo
# Encrypts / decrypts a string like "kenya"

import random

def lfsr(state, taps):
    """Shift register with given tap positions"""
    xor = 0
    for t in taps:
        xor ^= (state >> t) & 1
    return ((state >> 1) | (xor << 18)) & 0x3FFFF  # 19-bit register for demo

def a5_like_keystream(key, length):
    # Split 57-bit key into three registers (shortened for demo)
    reg1 = (key >> 38) & 0x7FFFF  # 19 bits
    reg2 = (key >> 19) & 0x7FFFF
    reg3 = key & 0x7FFFF
    stream = []
    for _ in range(length):
        # Majority clocking (simplified)
        m = (reg1 >> 8 & 1) + (reg2 >> 10 & 1) + (reg3 >> 10 & 1)
        if (reg1 >> 8 & 1) == (1 if m >= 2 else 0):
            reg1 = lfsr(reg1, [13,16,17,18])
        if (reg2 >> 10 & 1) == (1 if m >= 2 else 0):
            reg2 = lfsr(reg2, [20,21])
        if (reg3 >> 10 & 1) == (1 if m >= 2 else 0):
            reg3 = lfsr(reg3, [7,20,21,22])
        # Output bit
        bit = (reg1 ^ reg2 ^ reg3) & 1
        stream.append(bit)
    return stream

def xor_stream(data_bytes, bits):
    bits_bytes = bytes([int("".join(str(b) for b in bits[i:i+8]), 2)
                        for i in range(0, len(bits), 8)])
    return bytes([b ^ bits_bytes[i % len(bits_bytes)] for i, b in enumerate(data_bytes)])

# --- Demo ---
plaintext = b"kenya"
key = random.getrandbits(57)    # random 57-bit key
ks = a5_like_keystream(key, len(plaintext)*8)

ciphertext = xor_stream(plaintext, ks)
decrypted  = xor_stream(ciphertext, ks)

print("Key (57-bit):", key)
print("Ciphertext (hex):", ciphertext.hex())
print("Decrypted:", decrypted.decode())
