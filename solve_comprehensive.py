#!/usr/bin/env python3
"""
Comprehensive brute-force solver for Zden Level 5.
Tests ALL reasonable combinations systematically.
"""

import numpy as np
import cv2
import hashlib
import ecdsa
import base58
import itertools
from typing import List, Tuple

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


def extract_all_metrics(data: np.ndarray) -> dict:
    """Extract every possible metric from rectangles."""
    metrics = {
        'outer_area': [], 'inner_area': [], 'shell_area': [],
        'outer_width': [], 'outer_height': [], 'inner_width': [], 'inner_height': [],
        'shell_pixels': [], 'aspect_ratio': []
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

        outer_area = outer_w * outer_h
        inner_area = inner_w * inner_h

        # Count actual pixels
        region = data[yo_1:yo_2+1, xo_1:xo_2+1]
        shell_pixels = np.sum(region == 1)

        metrics['outer_area'].append(outer_area)
        metrics['inner_area'].append(inner_area)
        metrics['shell_area'].append(outer_area - inner_area)
        metrics['outer_width'].append(outer_w)
        metrics['outer_height'].append(outer_h)
        metrics['inner_width'].append(inner_w)
        metrics['inner_height'].append(inner_h)
        metrics['shell_pixels'].append(shell_pixels)
        metrics['aspect_ratio'].append(outer_w / outer_h if outer_h > 0 else 1)

    # Convert to numpy arrays
    for key in metrics:
        metrics[key] = np.array(metrics[key])

    # Apply hints (multiply by line lengths)
    for key in ['outer_area', 'outer_width']:
        metrics[key][39] *= 17
        metrics[key][52] *= 6

    return metrics


def generate_all_pairings() -> List[Tuple[str, List]]:
    """Generate all reasonable pairing strategies."""
    pairings = []

    # Consecutive
    pairings.append(("consecutive", [[i, i+1] for i in range(0, 64, 2)]))

    # Half split
    pairings.append(("half_split", [[i, i+32] for i in range(32)]))

    # Row-wise then column-wise
    for row in range(8):
        pairings.append((f"row{row}_pairs", [[row*8+i, row*8+i+1] for i in range(0, 8, 2)]))

    # Column-wise
    for col in range(0, 8, 2):
        pairs = []
        for row in range(8):
            pairs.append([row*8+col, row*8+col+1])
        pairings.append((f"cols{col}{col+1}", pairs))

    return pairings


def combine_values(val1: float, val2: float, operation: str) -> float:
    """Combine two values using different operations."""
    ops = {
        'sum': val1 + val2,
        'diff': abs(val1 - val2),
        'mult': val1 * val2,
        'xor': int(val1) ^ int(val2),
        'avg': (val1 + val2) / 2,
        'max': max(val1, val2),
        'min': min(val1, val2),
    }
    return ops.get(operation, val1 + val2)


def to_byte_range(value: float, method: str) -> int:
    """Convert value to byte range."""
    methods = {
        'mod256': int(value) % 256,
        'div10': int(value / 10) % 256,
        'div100': int(value / 100) % 256,
        'sqrt': int(np.sqrt(abs(value))) % 256,
        'log': int(np.log1p(abs(value)) * 10) % 256,
        'direct': int(value) if 0 <= value <= 255 else int(value) % 256,
    }
    return methods.get(method, int(value) % 256)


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


def main():
    print("="*70)
    print("Zden Level 5 - Comprehensive Solver")
    print("="*70)

    data = load_image()
    metrics = extract_all_metrics(data)

    print(f"\nMetrics extracted:")
    for key in ['outer_area', 'inner_area', 'shell_area', 'shell_pixels']:
        print(f"  {key}: {metrics[key][:3]}...")

    metric_keys = ['outer_area', 'inner_area', 'shell_area', 'shell_pixels']
    operations = ['sum', 'xor', 'diff']
    byte_methods = ['mod256', 'div10', 'div100', 'sqrt']

    pairings = generate_all_pairings()[:5]  # Limit to avoid combinatorial explosion

    print(f"\nTesting combinations:")
    print(f"  Metrics: {len(metric_keys)}")
    print(f"  Pairings: {len(pairings)}")
    print(f"  Operations: {len(operations)}")
    print(f"  Byte methods: {len(byte_methods)}")
    print(f"  Total: ~{len(metric_keys) * len(pairings) * len(operations) * len(byte_methods)}")

    tested = 0
    solutions = []

    for metric_key in metric_keys:
        values = metrics[metric_key]

        for pairing_name, pairs in pairings:
            if len(pairs) != 32:
                continue

            for operation in operations:
                combined = [combine_values(values[p[0]], values[p[1]], operation) for p in pairs]

                for byte_method in byte_methods:
                    byte_vals = [to_byte_range(v, byte_method) for v in combined]

                    if len(byte_vals) != 32:
                        continue

                    key_hex = ''.join([f'{b:02x}' for b in byte_vals])
                    strategy = f"{metric_key}_{pairing_name}_{operation}_{byte_method}"

                    address = private_key_to_address(key_hex)

                    if address == TARGET_ADDRESS:
                        print(f"\n🎉 SOLUTION FOUND!")
                        print(f"Strategy: {strategy}")
                        print(f"Key: {key_hex}")
                        solutions.append((strategy, key_hex))

                        with open('SOLUTION.txt', 'w') as f:
                            f.write(f"Private Key: {key_hex}\n")
                            f.write(f"Address: {TARGET_ADDRESS}\n")
                            f.write(f"Strategy: {strategy}\n")

                    tested += 1
                    if tested % 100 == 0:
                        print(f"  Tested: {tested}...", end='\r')

    print(f"\n\n{'='*70}")
    print(f"Total tested: {tested}")

    if solutions:
        print(f"✓ SOLVED! Found {len(solutions)} solution(s)")
        for strategy, key in solutions:
            print(f"  {strategy}")
            print(f"  {key}")
    else:
        print("✗ No solution found")
        print("\nThe puzzle remains unsolved. It likely requires:")
        print("  - Specific mathematical insight we're missing")
        print("  - Correct interpretation of the mini-puzzle")
        print("  - Additional hidden clues in the image")

    print(f"{'='*70}")


if __name__ == "__main__":
    main()
