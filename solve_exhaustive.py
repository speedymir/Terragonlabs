#!/usr/bin/env python3
"""
Exhaustive solver - tests every possible interpretation systematically.
Focus on finding patterns that produce the known byte 0x77.
"""

import numpy as np
import cv2
import hashlib
import ecdsa
import base58
from typing import List, Tuple
import sys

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
    """Extract all metrics WITHOUT applying hints first."""
    metrics = {
        'outer_area': [], 'inner_area': [], 'outer_width': [], 'outer_height': [],
        'inner_width': [], 'inner_height': [], 'shell_pixels': []
    }

    for cy, cx in RECTANGLE_CENTERS:
        row, col = data[cy, :], data[:, cx]
        indices = np.arange(len(row))

        # X coordinates
        xi_1_candidates = np.where((row == 1) & (indices < cx))[0]
        xi_1 = xi_1_candidates[-1] if len(xi_1_candidates) > 0 else cx
        xi_2_candidates = np.where((row == 1) & (indices >= cx))[0]
        xi_2 = xi_2_candidates[0] if len(xi_2_candidates) > 0 else cx
        xo_1_candidates = np.where((row == 0) & (indices <= xi_1))[0]
        xo_1 = xo_1_candidates[-1] + 1 if len(xo_1_candidates) > 0 else 0
        xo_2_candidates = np.where((row == 0) & (indices >= xi_2))[0]
        xo_2 = xo_2_candidates[0] - 1 if len(xo_2_candidates) > 0 else len(row) - 1

        # Y coordinates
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
        metrics['outer_width'].append(outer_w)
        metrics['outer_height'].append(outer_h)
        metrics['inner_width'].append(inner_w)
        metrics['inner_height'].append(inner_h)

        # Count actual pixels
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


def test_strategy(byte_vals: np.ndarray, name: str) -> bool:
    """Test a strategy and return True if it matches."""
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
        print(f"Bytes: {[f'{int(b):02x}' for b in byte_vals[:8]]}...")
        print(f"Contains 0x77: {KNOWN_BYTE in byte_vals.astype(int)}")
        print(f"{'='*70}")

        with open('SOLUTION.txt', 'w') as f:
            f.write(f"Private Key: {key_hex}\n")
            f.write(f"Address: {TARGET_ADDRESS}\n")
            f.write(f"Strategy: {name}\n")
        return True

    return False


def main():
    print("="*70)
    print("Zden Level 5 - Exhaustive Solver")
    print("Testing all hint interpretations systematically")
    print("="*70)

    data = load_image()
    base_metrics = extract_metrics(data)

    print(f"\nBase metrics extracted (no hints applied yet):")
    print(f"  Shell pixels (first 5): {base_metrics['shell_pixels'][:5]}")

    tested = 0
    found = False

    # The hint says multiply #40 by 17 and #53 by 6
    # But WHICH metric? And WHEN in the process?

    hint_applications = [
        ('no_hints', 1, 1),
        ('outer_area_17_6', 17, 6),
        ('add_17_6', 17, 6),  # Add instead of multiply
        ('lines_as_separate', 17, 6),  # Maybe the lines add as a third value?
    ]

    metrics_to_test = ['outer_area', 'inner_area', 'shell_pixels']

    # Test different interpretations of where to apply hints
    for hint_name, mult40, mult53 in hint_applications:
        for metric_name in metrics_to_test:
            values = base_metrics[metric_name].copy()

            # Apply hints to this metric
            if hint_name == 'outer_area_17_6':
                if metric_name == 'outer_area':
                    values[39] *= mult40
                    values[52] *= mult53
            elif hint_name == 'add_17_6':
                values[39] += mult40
                values[52] += mult53

            # Test consecutive pairing with different operations
            for div in [1, 2, 4, 8, 10, 16, 20, 32, 64, 100, 256]:
                # Sum consecutive pairs
                scaled = values / div
                pairs = np.array([scaled[i] + scaled[i+1] for i in range(0, 64, 2)])

                # Try different byte conversions
                for mod in [256, 255, 128]:
                    bytes_mod = pairs.astype(int) % mod
                    name = f"{hint_name}_{metric_name}_div{div}_mod{mod}"
                    if test_strategy(bytes_mod, name):
                        return
                    tested += 1

                # Try XOR
                bytes_xor = np.array([int(scaled[i]) ^ int(scaled[i+1]) for i in range(0, 64, 2)]) % 256
                name = f"{hint_name}_{metric_name}_div{div}_xor"
                if test_strategy(bytes_xor, name):
                    return
                tested += 1

                if tested % 100 == 0:
                    print(f"  Tested: {tested}...", end='\r')

    # Test hint as INDICES (what if 17 and 6 are rectangle indices to use?)
    print(f"\n\nTesting hints as special indices...")
    for metric_name in metrics_to_test:
        values = base_metrics[metric_name].copy()

        # What if we should use rectangles at positions related to 17 and 6?
        # Or use the VALUES from rectangles #17 and #6?
        special_pairs = [
            [16, 17],  # 17th and 18th rectangles (0-indexed)
            [5, 6],    # 6th and 7th rectangles
            [39, 52],  # The marked rectangles themselves
        ]

        for pair in special_pairs:
            val1, val2 = values[pair[0]], values[pair[1]]
            # Use these as scalers?
            for div in [1, 10, 100]:
                scaled = values / div
                pairs_sum = np.array([scaled[i] + scaled[i+1] for i in range(0, 64, 2)])

                # Apply special values
                pairs_sum *= (val1 + val2) / 1000  # Just an example
                bytes_mod = pairs_sum.astype(int) % 256

                name = f"{metric_name}_special_indices_{pair}_div{div}"
                if test_strategy(bytes_mod, name):
                    return
                tested += 1

    # Test: what if the mini-puzzle numbers ARE the bytes directly?
    print(f"\n\nTesting mini-puzzle as direct encoding...")
    # 01011022 91118191 could be parts of the key
    mini_bytes1 = [0, 1, 0, 1, 1, 0, 2, 2]
    mini_bytes2 = [9, 1, 1, 1, 8, 1, 9, 1]

    # Try different patterns
    mini_patterns = [
        mini_bytes1 + mini_bytes2 + mini_bytes1 + mini_bytes2,  # Repeat pattern
        mini_bytes2 + mini_bytes1 + mini_bytes2 + mini_bytes1,  # Reversed
    ]

    for pattern in mini_patterns:
        if len(pattern) == 32:
            bytes_arr = np.array(pattern)
            if test_strategy(bytes_arr, "mini_puzzle_direct"):
                return
            tested += 1

            # Try scaling
            bytes_arr = np.array(pattern) * 16
            if test_strategy(bytes_arr, "mini_puzzle_x16"):
                return
            tested += 1

    # Test: apply hint AFTER pairing instead of before
    print(f"\n\nTesting hints applied AFTER pairing...")
    for metric_name in metrics_to_test:
        values = base_metrics[metric_name].copy()

        for div in [1, 4, 10, 16]:
            scaled = values / div
            pairs = np.array([scaled[i] + scaled[i+1] for i in range(0, 64, 2)])

            # Now apply hints to the PAIRS
            # Pair containing rect #40 is pair #20 (40//2)
            # Pair containing rect #53 is pair #26 (52//2)
            pairs[19] *= 17  # Pair 20 (0-indexed as 19)
            pairs[26] *= 6   # Pair 27 (0-indexed as 26)

            bytes_mod = pairs.astype(int) % 256
            name = f"{metric_name}_hints_after_pairing_div{div}"
            if test_strategy(bytes_mod, name):
                return
            tested += 1

    print(f"\n\n{'='*70}")
    print(f"Total tested: {tested}")
    print("No solution found.")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
