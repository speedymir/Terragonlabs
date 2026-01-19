#!/usr/bin/env python3
"""
Rethinking the puzzle completely.

Key observations:
1. "Sum of two FOLLOWING rectangles" - not consecutive
2. White line under #40 is 17 pixels, under #53 is 6 pixels
3. The hint says "Apply more operations to obtain results in byte range"
4. We found strategies with 0x77 using pixels_div4 and pixels_div16

Let's think: What if "following" means something specific?
- In reading order?
- In a specific sequence?
- Based on some property?

What if the 17 and 6 aren't multipliers but tell us HOW to pair?
- Skip 17, skip 6?
- Start at position 17 and 6?
"""

import numpy as np
import cv2
import hashlib
import ecdsa
import base58

TARGET_ADDRESS = "1cryptoGeCRiTzVgxBQcKFFjSVydN1GW7"
KNOWN_BYTE = 0x77

RECTANGLE_CENTERS = [
    (125, 215), (125, 290), (125, 370), (125, 445), (125, 510), (125, 600), (123, 670), (125, 730),
    (223, 240), (223, 278), (223, 327), (223, 400), (223, 470), (223, 525), (223, 578), (223, 670),
    (322, 247), (322, 335), (322, 416), (322, 489), (322, 543), (322, 590), (322, 650), (322, 704),
    (420, 192), (420, 273), (420, 342), (420, 403), (420, 477), (420, 562), (420, 640), (420, 738),
    (522, 245), (522, 299), (522, 362), (522, 417), (522, 478), (522, 564), (522, 632), (522, 691),
    (623, 274), (623, 324), (623, 386), (623, 454), (623, 507), (623, 547), (623, 588), (623, 650),
    (720, 230), (720, 323), (720, 397), (720, 490), (722, 570), (722, 602), (722, 642), (722, 718),
    (822, 243), (822, 320), (822, 380), (822, 450), (822, 523), (822, 591), (822, 648), (822, 703)
]


def load_image() -> np.ndarray:
    img = cv2.imread('crypto5fix.png')
    data = img[:, :, 0]
    data = (data > 127).astype(float)
    data[780:950, 1:140] = 0
    data[780:950, 770:950] = 0
    data[890:950, 1:950] = 0
    return data


def extract_metrics(data: np.ndarray) -> dict:
    metrics = {'outer_area': [], 'inner_area': [], 'shell_pixels': []}

    for cy, cx in RECTANGLE_CENTERS:
        row, col = data[cy, :], data[:, cx]
        indices = np.arange(len(row))

        xi_1_candidates = np.where((row == 1) & (indices < cx))[0]
        xi_1 = xi_1_candidates[-1] if len(xi_1_candidates) > 0 else cx
        xi_2_candidates = np.where((row == 1) & (indices >= cx))[0]
        xi_2 = xi_2_candidates[0] if len(xi_2_candidates) > 0 else cx
        xo_1_candidates = np.where((row == 0) & (indices <= xi_1))[0]
        xo_1 = xo_1_candidates[-1] + 1 if len(xo_1_candidates) > 0 else 0
        xo_2_candidates = np.where((row == 0) & (indices >= xi_2))[0]
        xo_2 = xo_2_candidates[0] - 1 if len(xo_2_candidates) > 0 else len(row) - 1

        indices = np.arange(len(col))
        yi_1_candidates = np.where((col == 1) & (indices < cy))[0]
        yi_1 = yi_1_candidates[-1] if len(yi_1_candidates) > 0 else cy
        yi_2_candidates = np.where((col == 1) & (indices >= cy))[0]
        yi_2 = yi_2_candidates[0] if len(yi_2_candidates) > 0 else cy
        yo_1_candidates = np.where((col == 0) & (indices <= yi_1))[0]
        yo_1 = yo_1_candidates[-1] + 1 if len(yo_1_candidates) > 0 else 0
        yo_2_candidates = np.where((col == 0) & (indices >= yi_2))[0]
        yo_2 = yo_2_candidates[0] - 1 if len(yo_2_candidates) > 0 else len(col) - 1

        outer_w, outer_h = abs(xo_2 - xo_1) + 1, abs(yo_2 - yo_1) + 1
        inner_w, inner_h = abs(xi_2 - xi_1) - 2 + 1, abs(yi_2 - yi_1) - 2 + 1

        metrics['outer_area'].append(outer_w * outer_h)
        metrics['inner_area'].append(inner_w * inner_h)

        region = data[yo_1:yo_2+1, xo_1:xo_2+1]
        metrics['shell_pixels'].append(np.sum(region == 1))

    for key in metrics:
        metrics[key] = np.array(metrics[key], dtype=float)

    return metrics


def private_key_to_address(key_hex: str) -> str:
    try:
        pk_bytes = bytes.fromhex(key_hex)
        sk = ecdsa.SigningKey.from_string(pk_bytes, curve=ecdsa.SECP256k1)
        vk = sk.get_verifying_key()
        pub = b'\x04' + vk.to_string()
        sha = hashlib.sha256(pub).digest()
        rip = hashlib.new('ripemd160')
        rip.update(sha)
        ver = b'\x00' + rip.digest()
        chk = hashlib.sha256(hashlib.sha256(ver).digest()).digest()[:4]
        return base58.b58encode(ver + chk).decode('utf-8')
    except:
        return ""


def test(byte_vals, name):
    if len(byte_vals) != 32:
        return False
    key_hex = ''.join([f'{int(b):02x}' for b in byte_vals])
    address = private_key_to_address(key_hex)
    has_77 = KNOWN_BYTE in byte_vals.astype(int)

    if has_77:
        print(f"  ✓ {name}: Contains 0x77 at position {list(byte_vals.astype(int)).index(KNOWN_BYTE)}")

    if address == TARGET_ADDRESS:
        print(f"\n{'='*70}")
        print(f"🎉 SOLUTION: {name}")
        print(f"Key: {key_hex}")
        print(f"Address: {address}")
        print(f"{'='*70}")
        with open('SOLUTION.txt', 'w') as f:
            f.write(f"Private Key: {key_hex}\n")
            f.write(f"Address: {address}\n")
            f.write(f"Strategy: {name}\n")
        return True
    return False


def main():
    print("="*70)
    print("Zden Level 5 - Rethinking the Approach")
    print("="*70)

    data = load_image()
    m = extract_metrics(data)

    print(f"\nLet's examine what we know works partially:")
    print(f"- pixels_div4_sum and pixels_div16_sum contain 0x77")
    print(f"- This means dividing shell_pixels and summing pairs is close")
    print(f"\nTesting refined approaches around this...")

    tested = 0

    # Focus on shell_pixels since that's what worked
    values = m['shell_pixels'].copy()

    # Apply hints in different ways
    hint_variants = [
        ('mult_outer', lambda v: (v[39] * 17, v[52] * 6)),
        ('add', lambda v: (v[39] + 17, v[52] + 6)),
        ('sub', lambda v: (v[39] - 17, v[52] - 6)),
        ('no_hint', lambda v: (v[39], v[52])),
    ]

    for hint_name, hint_func in hint_variants:
        vals = values.copy()
        vals[39], vals[52] = hint_func(vals)

        # Try many divisors around 4 and 16 (which gave us 0x77)
        for div in range(1, 50):
            scaled = vals / div

            # Sum consecutive pairs
            pairs = np.array([scaled[i] + scaled[i+1] for i in range(0, 64, 2)])
            bytes_mod = pairs.astype(int) % 256

            if test(bytes_mod, f"{hint_name}_div{div}_sum_mod256"):
                return
            tested += 1

            # Try different modulos
            for mod in [128, 255, 257]:
                bytes_mod = pairs.astype(int) % mod
                if test(bytes_mod, f"{hint_name}_div{div}_sum_mod{mod}"):
                    return
                tested += 1

            # XOR instead of sum
            bytes_xor = np.array([int(scaled[i]) ^ int(scaled[i+1]) for i in range(0, 64, 2)]) % 256
            if test(bytes_xor, f"{hint_name}_div{div}_xor"):
                return
            tested += 1

            if tested % 100 == 0:
                print(f"  Tested: {tested}...", end='\r')

    # Try: what if we need to apply BOTH operations?
    # Sum first, then divide?
    print(f"\n\nTrying sum-then-divide instead of divide-then-sum...")
    vals = values.copy()

    for h_mult_40 in [1, 17]:
        for h_mult_53 in [1, 6]:
            vals = values.copy()
            vals[39] *= h_mult_40
            vals[52] *= h_mult_53

            # Sum pairs FIRST
            pairs = np.array([vals[i] + vals[i+1] for i in range(0, 64, 2)])

            # Then divide
            for div in range(1, 100):
                scaled = pairs / div
                bytes_mod = scaled.astype(int) % 256

                if test(bytes_mod, f"sum_first_17={h_mult_40}_6={h_mult_53}_div{div}"):
                    return
                tested += 1

                if tested % 100 == 0:
                    print(f"  Tested: {tested}...", end='\r')

    # What if outer_area needs the hints, but we use shell for pairing?
    print(f"\n\nTrying hints on outer_area, but using shell_pixels...")
    outer = m['outer_area'].copy()
    outer[39] *= 17
    outer[52] *= 6
    shells = m['outer_area'] - m['inner_area']  # Recalculate with modified outer

    for div in range(1, 50):
        scaled = shells / div
        pairs = np.array([scaled[i] + scaled[i+1] for i in range(0, 64, 2)])
        bytes_mod = pairs.astype(int) % 256

        if test(bytes_mod, f"hints_on_outer_use_shell_div{div}"):
            return
        tested += 1

    print(f"\n\n{'='*70}")
    print(f"Total tested: {tested}")
    print("Still searching...")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
