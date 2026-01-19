#!/usr/bin/env python3
"""
Zden Crypto Puzzle Level 5 - Mini-Puzzle Hint Solver

The mini-puzzle in the bottom-left corner shows:
    01011022
    FIX
    91118191

Interpretations:
- LXIV = 64 in Roman numerals
- The numbers might be operations to apply
- "FIX" might mean a fixed operation
- Could be: [-1 * 10 + 64 /x/] or similar formula
"""

import numpy as np
import cv2
import hashlib
import ecdsa
import base58
from typing import List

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


def load_image(path: str = 'crypto5fix.png') -> np.ndarray:
    img = cv2.imread(path)
    data = img[:, :, 0]
    data = (data > 127).astype(float)
    data[780:950, 1:140] = 0
    data[780:950, 770:950] = 0
    data[890:950, 1:950] = 0
    return data


def get_rectangle_metrics(data: np.ndarray, centers: List) -> dict:
    metrics = {'outer_area': np.zeros(64), 'inner_area': np.zeros(64)}

    for idx, (cy, cx) in enumerate(centers):
        row = data[cy, :]
        indices = np.arange(len(row))
        xi_1_candidates = np.where((row == 1) & (indices < cx))[0]
        xi_1 = xi_1_candidates[-1] if len(xi_1_candidates) > 0 else cx
        xi_2_candidates = np.where((row == 1) & (indices >= cx))[0]
        xi_2 = xi_2_candidates[0] if len(xi_2_candidates) > 0 else cx
        xo_1_candidates = np.where((row == 0) & (indices <= xi_1))[0]
        xo_1 = xo_1_candidates[-1] + 1 if len(xo_1_candidates) > 0 else 0
        xo_2_candidates = np.where((row == 0) & (indices >= xi_2))[0]
        xo_2 = xo_2_candidates[0] - 1 if len(xo_2_candidates) > 0 else len(row) - 1

        col = data[:, cx]
        indices = np.arange(len(col))
        yi_1_candidates = np.where((col == 1) & (indices < cy))[0]
        yi_1 = yi_1_candidates[-1] if len(yi_1_candidates) > 0 else cy
        yi_2_candidates = np.where((col == 1) & (indices >= cy))[0]
        yi_2 = yi_2_candidates[0] if len(yi_2_candidates) > 0 else cy
        yo_1_candidates = np.where((col == 0) & (indices <= yi_1))[0]
        yo_1 = yo_1_candidates[-1] + 1 if len(yo_1_candidates) > 0 else 0
        yo_2_candidates = np.where((col == 0) & (indices >= yi_2))[0]
        yo_2 = yo_2_candidates[0] - 1 if len(yo_2_candidates) > 0 else len(col) - 1

        outer_w = abs(xo_2 - xo_1) + 1
        outer_h = abs(yo_2 - yo_1) + 1
        inner_w = abs(xi_2 - xi_1) - 2 + 1
        inner_h = abs(yi_2 - yi_1) - 2 + 1

        metrics['outer_area'][idx] = outer_w * outer_h
        metrics['inner_area'][idx] = inner_w * inner_h

    # Apply line length hints
    metrics['outer_area'][39] *= 17
    metrics['outer_area'][52] *= 6

    return metrics


def interpret_minipuzzle_as_grid_operations(metrics: dict) -> List:
    """
    Mini-puzzle shows:
        01011022
        91118191

    Interpretation: These might be row/column multipliers or operations.
    The 8x8 grid could be operated on with these values.
    """
    strategies = []

    # Interpretation 1: Top row as column multipliers, bottom as row multipliers
    col_mults = [0, 1, 0, 1, 1, 0, 2, 2]
    row_mults = [9, 1, 1, 1, 8, 1, 9, 1]

    shell_areas = metrics['outer_area'] - metrics['inner_area']
    grid = shell_areas.reshape(8, 8)

    # Apply multipliers
    modified_grid = grid.copy()
    for i in range(8):
        for j in range(8):
            modified_grid[i, j] = grid[i, j] * row_mults[i] * col_mults[j]

    # Flatten and pair consecutively
    flat = modified_grid.flatten()
    byte_vals = np.array([flat[i] + flat[i+1] for i in range(0, 64, 2)])
    strategies.append(("minipuzzle_row_col_mult", byte_vals))

    # Interpretation 2: Apply row multipliers only
    modified_grid2 = grid.copy()
    for i in range(8):
        modified_grid2[i, :] *= row_mults[i]
    flat2 = modified_grid2.flatten()
    byte_vals2 = np.array([flat2[i] + flat2[i+1] for i in range(0, 64, 2)])
    strategies.append(("minipuzzle_row_mult_only", byte_vals2))

    # Interpretation 3: Apply column multipliers only
    modified_grid3 = grid.copy()
    for j in range(8):
        modified_grid3[:, j] *= col_mults[j]
    flat3 = modified_grid3.flatten()
    byte_vals3 = np.array([flat3[i] + flat3[i+1] for i in range(0, 64, 2)])
    strategies.append(("minipuzzle_col_mult_only", byte_vals3))

    # Interpretation 4: Formula [-1 * x + 64 / x]
    # This doesn't make sense directly, but maybe: (64 - area) / area or similar
    byte_vals4 = np.array([abs(64 - (flat[i] + flat[i+1])) for i in range(0, 64, 2)])
    strategies.append(("minipuzzle_64_minus", byte_vals4))

    return strategies


def private_key_to_address(private_key_hex: str) -> str:
    private_key_bytes = bytes.fromhex(private_key_hex)
    sk = ecdsa.SigningKey.from_string(private_key_bytes, curve=ecdsa.SECP256k1)
    vk = sk.get_verifying_key()
    public_key = b'\x04' + vk.to_string()
    sha256_hash = hashlib.sha256(public_key).digest()
    ripemd160 = hashlib.new('ripemd160')
    ripemd160.update(sha256_hash)
    hashed_public_key = ripemd160.digest()
    versioned_hash = b'\x00' + hashed_public_key
    checksum = hashlib.sha256(hashlib.sha256(versioned_hash).digest()).digest()[:4]
    address_bytes = versioned_hash + checksum
    return base58.b58encode(address_bytes).decode('utf-8')


def test_key(key_hex: str, strategy_name: str) -> bool:
    if len(key_hex) != 64:
        return False
    try:
        address = private_key_to_address(key_hex)
        if address == TARGET_ADDRESS:
            print(f"\n{'='*70}")
            print(f"🎉 SOLUTION FOUND! 🎉")
            print(f"{'='*70}")
            print(f"Strategy: {strategy_name}")
            print(f"Private Key: {key_hex}")
            print(f"Address: {address}")
            print(f"{'='*70}")
            return True
    except:
        pass
    return False


def main():
    print("="*70)
    print("Zden Level 5 - Mini-Puzzle Hint Interpretation Solver")
    print("="*70)

    data = load_image()
    metrics = get_rectangle_metrics(data, RECTANGLE_CENTERS)

    print("\nInterpreting mini-puzzle hint...")
    print("Mini-puzzle shows:")
    print("    01011022")
    print("    FIX")
    print("    91118191")

    strategies = interpret_minipuzzle_as_grid_operations(metrics)
    print(f"Generated {len(strategies)} interpretations")

    # Test with various normalizations
    solutions = []
    total_tested = 0

    for strategy_name, byte_vals in strategies:
        print(f"\nTesting {strategy_name}...")
        print(f"  Raw values (first 5): {byte_vals[:5]}")

        # Try different normalizations
        normalizations = []

        # Mod 256
        normalizations.append(("mod256", np.mod(byte_vals.astype(int), 256)))

        # Normalize
        min_val, max_val = np.min(byte_vals), np.max(byte_vals)
        if max_val > min_val:
            normalizations.append(("normalize", np.floor(((byte_vals - min_val) / (max_val - min_val)) * 255).astype(int)))

        # Divide by various factors
        for div in [10, 100, 256, 1000]:
            normalizations.append((f"div{div}", np.mod((byte_vals / div).astype(int), 256)))

        # Square root
        normalizations.append(("sqrt", np.mod(np.floor(np.sqrt(np.abs(byte_vals))).astype(int), 256)))

        for norm_name, norm_bytes in normalizations:
            if len(norm_bytes) != 32:
                continue

            key_hex = ''.join([f'{b:02x}' for b in norm_bytes])
            full_name = f"{strategy_name}_{norm_name}"

            if test_key(key_hex, full_name):
                solutions.append((full_name, key_hex))
                with open('SOLUTION.txt', 'w') as f:
                    f.write(f"Private Key: {key_hex}\n")
                    f.write(f"Address: {TARGET_ADDRESS}\n")
                    f.write(f"Strategy: {full_name}\n")

            total_tested += 1

    print(f"\n{'='*70}")
    print(f"Tested {total_tested} combinations")

    if solutions:
        print(f"✓ Found {len(solutions)} solution(s)!")
    else:
        print("✗ No solution found with mini-puzzle interpretations.")

    print(f"{'='*70}")


if __name__ == "__main__":
    main()
