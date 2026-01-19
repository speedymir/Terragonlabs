#!/usr/bin/env python3
"""
Final comprehensive push - test everything with focus on finding 0x77 in the RIGHT position.

The hint says "Byte 0x77 is part of the private key" but doesn't say WHERE.
Maybe we need to find which divisor/method puts 0x77 in position that makes sense.

Also, let's try EVERY possible ordering of rectangles, not just reading order.
"""

import numpy as np
import cv2
import hashlib
import ecdsa
import base58
import itertools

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
    (822, 243), (822, 320), (822, 380), (822, 450), (822, 823), (822, 591), (822, 648), (822, 703)
]


def load_image() -> np.ndarray:
    img = cv2.imread('crypto5fix.png')
    data = img[:, :, 0]
    data = (data > 127).astype(float)
    data[780:950, 1:140] = 0
    data[780:950, 770:950] = 0
    data[890:950, 1:950] = 0
    return data


def extract_all_possible_values(data: np.ndarray) -> dict:
    """Get every metric we can think of."""
    metrics = {}

    for idx, (cy, cx) in enumerate(RECTANGLE_CENTERS):
        row, col = data[cy, :], data[:, cx]
        indices_x, indices_y = np.arange(len(row)), np.arange(len(col))

        # X coords
        xi_1_c = np.where((row == 1) & (indices_x < cx))[0]
        xi_1 = xi_1_c[-1] if len(xi_1_c) > 0 else cx
        xi_2_c = np.where((row == 1) & (indices_x >= cx))[0]
        xi_2 = xi_2_c[0] if len(xi_2_c) > 0 else cx
        xo_1_c = np.where((row == 0) & (indices_x <= xi_1))[0]
        xo_1 = xo_1_c[-1] + 1 if len(xo_1_c) > 0 else 0
        xo_2_c = np.where((row == 0) & (indices_x >= xi_2))[0]
        xo_2 = xo_2_c[0] - 1 if len(xo_2_c) > 0 else len(row) - 1

        # Y coords
        yi_1_c = np.where((col == 1) & (indices_y < cy))[0]
        yi_1 = yi_1_c[-1] if len(yi_1_c) > 0 else cy
        yi_2_c = np.where((col == 1) & (indices_y >= cy))[0]
        yi_2 = yi_2_c[0] if len(yi_2_c) > 0 else cy
        yo_1_c = np.where((col == 0) & (indices_y <= yi_1))[0]
        yo_1 = yo_1_c[-1] + 1 if len(yo_1_c) > 0 else 0
        yo_2_c = np.where((col == 0) & (indices_y >= yi_2))[0]
        yo_2 = yo_2_c[0] - 1 if len(yo_2_c) > 0 else len(col) - 1

        outer_w, outer_h = abs(xo_2 - xo_1) + 1, abs(yo_2 - yo_1) + 1
        inner_w, inner_h = abs(xi_2 - xi_1) - 2 + 1, abs(yi_2 - yi_1) - 2 + 1
        outer_area, inner_area = outer_w * outer_h, inner_w * inner_h

        region = data[yo_1:yo_2+1, xo_1:xo_2+1]
        shell_pixels = np.sum(region == 1)

        if idx not in metrics:
            metrics[idx] = {}

        metrics[idx]['outer_area'] = outer_area
        metrics[idx]['inner_area'] = inner_area
        metrics[idx]['shell_area'] = outer_area - inner_area
        metrics[idx]['shell_pixels'] = shell_pixels
        metrics[idx]['width'] = outer_w
        metrics[idx]['height'] = outer_h

    return metrics


def private_key_to_address(key_hex: str) -> str:
    try:
        pk = bytes.fromhex(key_hex)
        sk = ecdsa.SigningKey.from_string(pk, curve=ecdsa.SECP256k1)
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

    if address == TARGET_ADDRESS:
        print(f"\n{'='*70}")
        print(f"🎉🎉🎉 SOLUTION FOUND! 🎉🎉🎉")
        print(f"{'='*70}")
        print(f"Strategy: {name}")
        print(f"Private Key: {key_hex}")
        print(f"Address: {address}")
        print(f"Bytes: {[f'{int(b):02x}' for b in byte_vals]}")
        print(f"{'='*70}")
        with open('SOLUTION.txt', 'w') as f:
            f.write(f"Private Key: {key_hex}\n")
            f.write(f"Address: {address}\n")
            f.write(f"Strategy: {name}\n")
        return True
    return False


def main():
    print("="*70)
    print("Zden Level 5 - Final Comprehensive Push")
    print("Testing alternate orderings and all combinations")
    print("="*70)

    data = load_image()
    metrics_by_idx = extract_all_possible_values(data)

    print(f"\nExtracted metrics for {len(metrics_by_idx)} rectangles")

    tested = 0

    # Try different orderings of rectangles
    orderings = [
        ("reading_order", list(range(64))),
        ("by_area", sorted(range(64), key=lambda i: metrics_by_idx[i]['shell_pixels'])),
        ("by_area_rev", sorted(range(64), key=lambda i: metrics_by_idx[i]['shell_pixels'], reverse=True)),
        ("by_position_x", sorted(range(64), key=lambda i: RECTANGLE_CENTERS[i][1])),  # Sort by x
        ("by_position_y", sorted(range(64), key=lambda i: RECTANGLE_CENTERS[i][0])),  # Sort by y
    ]

    metric_names = ['shell_pixels', 'outer_area', 'shell_area']

    for ordering_name, order in orderings:
        print(f"\nTesting ordering: {ordering_name}")

        for metric_name in metric_names:
            # Extract values in this ordering
            values = np.array([metrics_by_idx[i][metric_name] for i in order])

            # Apply hints - but which rectangles in the new ordering?
            # Original #40 and #53 (0-indexed: 39, 52)
            orig_40_idx = order.index(39) if 39 in order else -1
            orig_53_idx = order.index(52) if 52 in order else -1

            hint_variants = []

            # No hints
            vals_no_hint = values.copy()
            hint_variants.append(("no_hint", vals_no_hint))

            # Apply hints at original positions in new order
            if orig_40_idx >= 0 and orig_53_idx >= 0:
                vals_hint_orig = values.copy()
                vals_hint_orig[orig_40_idx] *= 17
                vals_hint_orig[orig_53_idx] *= 6
                hint_variants.append(("hint_orig_pos", vals_hint_orig))

            # Apply hints at positions 40 and 53 in new order
            vals_hint_new = values.copy()
            if len(vals_hint_new) > 52:
                vals_hint_new[39] *= 17
                vals_hint_new[52] *= 6
                hint_variants.append(("hint_new_pos", vals_hint_new))

            for hint_name, vals in hint_variants:
                # Try many divisors
                for div in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 16, 20, 24, 32]:
                    scaled = vals / div

                    # Consecutive pairing
                    pairs_sum = np.array([scaled[i] + scaled[i+1] for i in range(0, 64, 2)])
                    bytes_mod = pairs_sum.astype(int) % 256

                    name = f"{ordering_name}_{metric_name}_{hint_name}_div{div}_sum"
                    if test(bytes_mod, name):
                        return
                    tested += 1

                    # XOR
                    pairs_xor = np.array([int(scaled[i]) ^ int(scaled[i+1]) for i in range(0, 64, 2)])
                    bytes_xor = pairs_xor % 256

                    name = f"{ordering_name}_{metric_name}_{hint_name}_div{div}_xor"
                    if test(bytes_xor, name):
                        return
                    tested += 1

                    if tested % 200 == 0:
                        print(f"  Tested: {tested}...", end='\r')

    # Try WITHOUT pairing - what if each rectangle directly gives a nibble?
    print(f"\n\nTrying direct nibble encoding...")
    for metric_name in metric_names:
        values = np.array([metrics_by_idx[i][metric_name] for i in range(64)])

        for div in [1, 2, 4, 8, 10, 16]:
            scaled = values / div
            nibbles = scaled.astype(int) % 16

            # Combine pairs of nibbles into bytes
            bytes_from_nibbles = np.array([(nibbles[i] << 4) | nibbles[i+1] for i in range(0, 64, 2)])

            name = f"nibbles_{metric_name}_div{div}"
            if test(bytes_from_nibbles, name):
                return
            tested += 1

    print(f"\n\n{'='*70}")
    print(f"Total tested: {tested}")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
