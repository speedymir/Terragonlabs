#!/usr/bin/env python3
"""
Zden Crypto Puzzle Level 5 - Advanced Solver

Explores additional solving strategies not covered in the initial implementation:
1. Different rectangle metrics (width, height, perimeter, aspect ratio)
2. Bitwise operations (XOR, AND, OR)
3. More complex pairing patterns
4. Interpretation of the mini-puzzle hint
"""

import numpy as np
import cv2
import hashlib
import binascii
import ecdsa
import base58
from typing import List, Tuple
import itertools

# Bitcoin address to match
TARGET_ADDRESS = "1cryptoGeCRiTzVgxBQcKFFjSVydN1GW7"
KNOWN_BYTE = 0x77

# Hardcoded center coordinates for all 64 rectangles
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
    """Load the puzzle image and extract binary data."""
    img = cv2.imread(path)
    data = img[:, :, 0]
    data = (data > 127).astype(float)
    data[780:950, 1:140] = 0
    data[780:950, 770:950] = 0
    data[890:950, 1:950] = 0
    return data


def get_rectangle_metrics(data: np.ndarray, centers: List[Tuple[int, int]]) -> dict:
    """
    Extract comprehensive metrics for all rectangles.
    Returns outer/inner areas, widths, heights, perimeters, etc.
    """
    metrics = {
        'outer_area': np.zeros(64),
        'inner_area': np.zeros(64),
        'outer_width': np.zeros(64),
        'outer_height': np.zeros(64),
        'inner_width': np.zeros(64),
        'inner_height': np.zeros(64),
        'outer_perimeter': np.zeros(64),
        'inner_perimeter': np.zeros(64),
    }

    for idx, (cy, cx) in enumerate(centers):
        # X-coordinates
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

        # Y-coordinates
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

        # Calculate metrics
        outer_w = abs(xo_2 - xo_1) + 1
        outer_h = abs(yo_2 - yo_1) + 1
        inner_w = abs(xi_2 - xi_1) - 2 + 1
        inner_h = abs(yi_2 - yi_1) - 2 + 1

        metrics['outer_area'][idx] = outer_w * outer_h
        metrics['inner_area'][idx] = inner_w * inner_h
        metrics['outer_width'][idx] = outer_w
        metrics['outer_height'][idx] = outer_h
        metrics['inner_width'][idx] = inner_w
        metrics['inner_height'][idx] = inner_h
        metrics['outer_perimeter'][idx] = 2 * (outer_w + outer_h)
        metrics['inner_perimeter'][idx] = 2 * (inner_w + inner_h)

    # Apply hints
    metrics['outer_area'][39] *= 17
    metrics['outer_area'][52] *= 6
    metrics['outer_width'][39] *= 17
    metrics['outer_width'][52] *= 6

    return metrics


def generate_advanced_pairings() -> List[Tuple[str, np.ndarray]]:
    """Generate advanced pairing strategies."""
    pairings = []

    # Strategy 1: Consecutive pairs
    idx1 = np.array([[i, i+1] for i in range(0, 64, 2)])
    pairings.append(("consecutive", idx1))

    # Strategy 2: First half + second half
    idx2 = np.array([[i, i+32] for i in range(32)])
    pairings.append(("half_split", idx2))

    # Strategy 3: Diagonal pairing
    grid = np.arange(64).reshape(8, 8)
    diag_pairs = []
    for i in range(4):
        for j in range(8):
            diag_pairs.append([grid[i, j], grid[7-i, 7-j]])
    pairings.append(("diagonal", np.array(diag_pairs[:32])))

    # Strategy 4: Knight move pattern (chess)
    knight_pairs = []
    used = set()
    for i in range(8):
        for j in range(8):
            idx1_val = i * 8 + j
            if idx1_val not in used:
                # Try knight moves
                moves = [(i+2, j+1), (i+1, j+2), (i-2, j+1), (i-1, j+2)]
                for ni, nj in moves:
                    if 0 <= ni < 8 and 0 <= nj < 8:
                        idx2_val = ni * 8 + nj
                        if idx2_val not in used and idx2_val > idx1_val:
                            knight_pairs.append([idx1_val, idx2_val])
                            used.add(idx1_val)
                            used.add(idx2_val)
                            break
                if idx1_val not in used and len(knight_pairs) < 32:
                    # Fallback to next available
                    for k in range(idx1_val + 1, 64):
                        if k not in used:
                            knight_pairs.append([idx1_val, k])
                            used.add(idx1_val)
                            used.add(k)
                            break
    if len(knight_pairs) == 32:
        pairings.append(("knight", np.array(knight_pairs)))

    # Strategy 5: Spiral pattern
    spiral_order = []
    grid = np.arange(64).reshape(8, 8)
    top, bottom, left, right = 0, 7, 0, 7
    while top <= bottom and left <= right:
        for i in range(left, right + 1):
            spiral_order.append(grid[top, i])
        top += 1
        for i in range(top, bottom + 1):
            spiral_order.append(grid[i, right])
        right -= 1
        if top <= bottom:
            for i in range(right, left - 1, -1):
                spiral_order.append(grid[bottom, i])
            bottom -= 1
        if left <= right:
            for i in range(bottom, top - 1, -1):
                spiral_order.append(grid[i, left])
            left += 1
    spiral_pairs = [[spiral_order[i], spiral_order[i+1]] for i in range(0, 64, 2)]
    pairings.append(("spiral", np.array(spiral_pairs)))

    return pairings


def create_bytes_advanced(metrics: dict, pairings: List[Tuple[str, np.ndarray]]) -> List[Tuple[str, np.ndarray]]:
    """Create byte values using advanced strategies."""
    strategies = []

    metric_types = [
        ('outer_area', 'inner_area', 'shell_area'),
        ('outer_width', 'inner_width', 'shell_width'),
        ('outer_height', 'inner_height', 'shell_height'),
        ('outer_perimeter', 'inner_perimeter', 'shell_perimeter'),
    ]

    for pairing_name, pairs in pairings:
        for outer_key, inner_key, shell_name in metric_types:
            # Sum operation
            for op_name, op_func in [('sum', lambda a, b: a + b),
                                      ('xor', lambda a, b: int(a) ^ int(b)),
                                      ('multiply', lambda a, b: a * b),
                                      ('diff', lambda a, b: abs(a - b))]:

                if outer_key in metrics:
                    # Outer values
                    byte_vals = np.array([op_func(metrics[outer_key][p[0]], metrics[outer_key][p[1]]) for p in pairs])
                    strategies.append((f"{pairing_name}_{outer_key}_{op_name}", byte_vals))

                    # Inner values
                    byte_vals = np.array([op_func(metrics[inner_key][p[0]], metrics[inner_key][p[1]]) for p in pairs])
                    strategies.append((f"{pairing_name}_{inner_key}_{op_name}", byte_vals))

                    # Shell values
                    shell_vals = metrics[outer_key] - metrics[inner_key]
                    byte_vals = np.array([op_func(shell_vals[p[0]], shell_vals[p[1]]) for p in pairs])
                    strategies.append((f"{pairing_name}_{shell_name}_{op_name}", byte_vals))

    return strategies


def apply_byte_transformations(byte_values: np.ndarray) -> List[np.ndarray]:
    """Apply various transformations to get byte range."""
    transformations = []

    # Modulo 256
    transformations.append(np.mod(byte_values.astype(int), 256))

    # Normalize
    min_val, max_val = np.min(byte_values), np.max(byte_values)
    if max_val > min_val:
        transformations.append(np.floor(((byte_values - min_val) / (max_val - min_val)) * 255).astype(int))

    # Square root then mod
    transformations.append(np.mod(np.floor(np.sqrt(np.abs(byte_values))).astype(int), 256))

    # Log scale
    transformations.append(np.mod((np.log1p(np.abs(byte_values)) * 20).astype(int), 256))

    # Division by 10, 100, 256
    for divisor in [10, 100, 256]:
        transformations.append(np.mod((byte_values / divisor).astype(int), 256))

    # Bit shift operations
    transformations.append(np.mod((byte_values.astype(int) >> 8), 256))
    transformations.append(np.mod((byte_values.astype(int) >> 4), 256))

    return transformations


def private_key_to_address(private_key_hex: str) -> str:
    """Convert a private key to Bitcoin address."""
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


def test_key(key_hex: str, strategy_name: str, verbose: bool = False) -> bool:
    """Test if a key produces the target address."""
    if len(key_hex) != 64:
        return False

    try:
        address = private_key_to_address(key_hex)
        has_known = KNOWN_BYTE in bytes.fromhex(key_hex)

        if verbose and has_known:
            print(f"  ✓ {strategy_name[:50]}: Contains 0x77")

        if address == TARGET_ADDRESS:
            print(f"\n{'='*70}")
            print(f"🎉🎉🎉 SOLUTION FOUND! 🎉🎉🎉")
            print(f"{'='*70}")
            print(f"Strategy: {strategy_name}")
            print(f"Private Key: {key_hex}")
            print(f"Address: {address}")
            print(f"Contains 0x77: {has_known}")
            print(f"{'='*70}")
            return True
    except:
        pass

    return False


def main():
    """Main advanced solver."""
    print("="*70)
    print("Zden Crypto Puzzle Level 5 - Advanced Solver")
    print("="*70)

    # Load and analyze
    print("\nLoading puzzle image...")
    data = load_image()

    print("Extracting comprehensive rectangle metrics...")
    metrics = get_rectangle_metrics(data, RECTANGLE_CENTERS)

    print(f"Sample metrics:")
    print(f"  Outer areas: {metrics['outer_area'][:5]}")
    print(f"  Inner areas: {metrics['inner_area'][:5]}")
    print(f"  Shell areas: {(metrics['outer_area'] - metrics['inner_area'])[:5]}")

    # Generate advanced pairings
    print("\nGenerating advanced pairing strategies...")
    pairings = generate_advanced_pairings()
    print(f"Created {len(pairings)} pairing methods")

    # Create byte value candidates
    print("\nCreating byte value candidates...")
    byte_strategies = create_bytes_advanced(metrics, pairings)
    print(f"Created {len(byte_strategies)} byte strategy combinations")

    # Test all combinations
    print(f"\nTesting combinations...")
    print("-"*70)

    total_tested = 0
    solutions = []

    for strategy_name, byte_vals in byte_strategies:
        if len(byte_vals) != 32:
            continue

        transformations = apply_byte_transformations(byte_vals)

        for trans_idx, trans_bytes in enumerate(transformations):
            if len(trans_bytes) != 32:
                continue

            key_hex = ''.join([f'{b:02x}' for b in trans_bytes])
            full_strategy = f"{strategy_name}_trans{trans_idx}"

            if test_key(key_hex, full_strategy, verbose=False):
                solutions.append((full_strategy, key_hex))
                with open('SOLUTION.txt', 'w') as f:
                    f.write(f"Private Key: {key_hex}\n")
                    f.write(f"Address: {TARGET_ADDRESS}\n")
                    f.write(f"Strategy: {full_strategy}\n")

            total_tested += 1
            if total_tested % 1000 == 0:
                print(f"  Tested {total_tested} combinations...")

    print(f"\n{'='*70}")
    print(f"Total combinations tested: {total_tested}")

    if solutions:
        print(f"✓ Found {len(solutions)} solution(s)!")
        for strategy, key in solutions:
            print(f"  {strategy}: {key}")
    else:
        print("✗ No solution found with advanced strategies.")
        print("\nThe puzzle may require:")
        print("  - Decoding the mini-puzzle hint more carefully")
        print("  - A completely different interpretation")
        print("  - Additional hidden information in the image")

    print(f"{'='*70}")


if __name__ == "__main__":
    main()
