#!/usr/bin/env python3
"""
Zden Crypto Puzzle Level 5 - Final Solver

Based on the MATLAB implementation from HomelessPhD/Zden_LVL5.
Uses hardcoded rectangle centers and applies all known hints.
"""

import numpy as np
import cv2
import hashlib
import binascii
import ecdsa
import base58
from typing import List, Tuple

# Bitcoin address to match
TARGET_ADDRESS = "1cryptoGeCRiTzVgxBQcKFFjSVydN1GW7"
KNOWN_BYTE = 0x77

# Hardcoded center coordinates for all 64 rectangles (from MATLAB code)
# Format: (y, x) - row, column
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
    # Take only one channel (all RGB channels are identical - binary image)
    data = img[:, :, 0]

    # Convert to binary (1 for white, 0 for black)
    data = (data > 127).astype(float)

    # Delete the non-rectangle data (hints in corners)
    data[780:950, 1:140] = 0
    data[780:950, 770:950] = 0
    data[890:950, 1:950] = 0

    return data


def get_rectangle_coordinates(data: np.ndarray, centers: List[Tuple[int, int]]) -> Tuple[np.ndarray, np.ndarray]:
    """
    Extract outer and inner rectangle coordinates for all 64 rectangles.

    Returns:
        X: (64, 4) array of x-coordinates [xo_1, xi_1, xi_2, xo_2]
        Y: (64, 4) array of y-coordinates [yo_1, yi_1, yi_2, yo_2]
    """
    X = np.zeros((64, 4), dtype=int)
    Y = np.zeros((64, 4), dtype=int)

    for idx, (cy, cx) in enumerate(centers):
        # X-coordinates (horizontal)
        row = data[cy, :]
        indices = np.arange(len(row))

        # Inner rectangle x-coordinates
        xi_1_candidates = np.where((row == 1) & (indices < cx))[0]
        xi_1 = xi_1_candidates[-1] if len(xi_1_candidates) > 0 else cx

        xi_2_candidates = np.where((row == 1) & (indices >= cx))[0]
        xi_2 = xi_2_candidates[0] if len(xi_2_candidates) > 0 else cx

        # Outer rectangle x-coordinates
        xo_1_candidates = np.where((row == 0) & (indices <= xi_1))[0]
        xo_1 = xo_1_candidates[-1] + 1 if len(xo_1_candidates) > 0 else 0

        xo_2_candidates = np.where((row == 0) & (indices >= xi_2))[0]
        xo_2 = xo_2_candidates[0] - 1 if len(xo_2_candidates) > 0 else len(row) - 1

        X[idx] = [xo_1, xi_1, xi_2, xo_2]

        # Y-coordinates (vertical)
        col = data[:, cx]
        indices = np.arange(len(col))

        # Inner rectangle y-coordinates
        yi_1_candidates = np.where((col == 1) & (indices < cy))[0]
        yi_1 = yi_1_candidates[-1] if len(yi_1_candidates) > 0 else cy

        yi_2_candidates = np.where((col == 1) & (indices >= cy))[0]
        yi_2 = yi_2_candidates[0] if len(yi_2_candidates) > 0 else cy

        # Outer rectangle y-coordinates
        yo_1_candidates = np.where((col == 0) & (indices <= yi_1))[0]
        yo_1 = yo_1_candidates[-1] + 1 if len(yo_1_candidates) > 0 else 0

        yo_2_candidates = np.where((col == 0) & (indices >= yi_2))[0]
        yo_2 = yo_2_candidates[0] - 1 if len(yo_2_candidates) > 0 else len(col) - 1

        Y[idx] = [yo_1, yi_1, yi_2, yo_2]

    return X, Y


def calculate_areas(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """
    Calculate outer and inner areas for all rectangles.

    Returns:
        A: (64, 2) array where A[i, 0] is outer area and A[i, 1] is inner area
    """
    A = np.zeros((64, 2))

    for i in range(64):
        xo_1, xi_1, xi_2, xo_2 = X[i]
        yo_1, yi_1, yi_2, yo_2 = Y[i]

        # Outer area
        A_o = (abs(xo_1 - xo_2) + 1) * (abs(yo_1 - yo_2) + 1)

        # Inner area (with -2 adjustment for border pixels)
        A_i = (abs(xi_1 - xi_2) - 2 + 1) * (abs(yi_1 - yi_2) - 2 + 1)

        A[i] = [A_o, A_i]

    # Apply hints: multiply rectangles #40 and #53 by line lengths
    # Rectangle numbering is 1-based, array is 0-based
    A[39, 0] *= 17  # Rectangle #40 with 17-pixel line
    A[52, 0] *= 6   # Rectangle #53 with 6-pixel line

    return A


def generate_pairing_indices() -> List[np.ndarray]:
    """
    Generate different pairing strategies for combining rectangles.

    Returns 4 different pairing methods as indices.
    """
    # Method 1: Consecutive pairs (1+2, 3+4, ..., 63+64)
    idx1 = np.array([[i, i+1] for i in range(0, 64, 2)])

    # Method 2: Top-bottom pairs by rows
    idx2_left = np.array(list(range(0, 8)) + list(range(16, 24)) + list(range(32, 40)) + list(range(48, 56)))
    idx2_right = np.array(list(range(8, 16)) + list(range(24, 32)) + list(range(40, 48)) + list(range(56, 64)))
    idx2 = np.column_stack([idx2_left, idx2_right])

    # Method 3: Row-wise then column-wise
    grid = np.arange(64).reshape(8, 8)
    idx3_flat = grid.T.flatten().reshape(-1, 2)
    idx3 = idx3_flat

    # Method 4: Column pairs
    cols = []
    for col in range(0, 8, 2):
        for row in range(8):
            cols.append([row * 8 + col, row * 8 + col + 1])
    idx4 = np.array(cols)

    return [idx1, idx2, idx3, idx4]


def create_byte_values(A: np.ndarray, pairing_indices: List[np.ndarray]) -> np.ndarray:
    """
    Create byte value candidates using different strategies.

    Combines:
    - 4 pairing methods
    - 3 rectangle types (inner, outer, shell)
    = 12 different byte value lists
    """
    byte_values = np.zeros((32, 12))

    idea_counter = 0
    for idx in pairing_indices:
        # Inner areas
        for i in range(32):
            idx_1, idx_2 = idx[i]
            byte_values[i, idea_counter] = A[idx_1, 1] + A[idx_2, 1]
        idea_counter += 1

        # Outer areas
        for i in range(32):
            idx_1, idx_2 = idx[i]
            byte_values[i, idea_counter] = A[idx_1, 0] + A[idx_2, 0]
        idea_counter += 1

        # Shell areas (outer - inner)
        for i in range(32):
            idx_1, idx_2 = idx[i]
            shell_1 = A[idx_1, 0] - A[idx_1, 1]
            shell_2 = A[idx_2, 0] - A[idx_2, 1]
            byte_values[i, idea_counter] = shell_1 + shell_2
        idea_counter += 1

    return byte_values


def apply_normalization_strategies(byte_values: np.ndarray) -> List[Tuple[str, np.ndarray]]:
    """
    Apply different normalization strategies to map values to byte range (0-255).

    Returns list of (strategy_name, normalized_bytes) tuples.
    """
    strategies = []

    num_cols = byte_values.shape[1]

    # Strategy 1: Modulo 256
    for col in range(num_cols):
        normalized = np.mod(byte_values[:, col].astype(int), 256)
        strategies.append((f"modulo_col{col}", normalized))

    # Strategy 2: Dummy normalization
    for col in range(num_cols):
        max_val = np.max(byte_values[:, col])
        if max_val > 0:
            normalized = np.floor((byte_values[:, col] / max_val) * 255).astype(int)
            strategies.append((f"norm1_col{col}", normalized))

    # Strategy 3: Better normalization
    for col in range(num_cols):
        min_val = np.min(byte_values[:, col])
        max_val = np.max(byte_values[:, col])
        if max_val > min_val:
            normalized = np.floor(((byte_values[:, col] - min_val) / (max_val - min_val)) * 255).astype(int)
            strategies.append((f"norm2_col{col}", normalized))

    return strategies


def private_key_to_address(private_key_hex: str) -> str:
    """Convert a private key (hex string) to Bitcoin address."""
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
    address = base58.b58encode(address_bytes).decode('utf-8')

    return address


def test_key(key_hex: str, strategy_name: str) -> bool:
    """Test if a key produces the target address."""
    try:
        address = private_key_to_address(key_hex)

        has_known_byte = KNOWN_BYTE in bytes.fromhex(key_hex)

        if address == TARGET_ADDRESS:
            print(f"\n{'='*70}")
            print(f"🎉🎉🎉 SOLUTION FOUND! 🎉🎉🎉")
            print(f"{'='*70}")
            print(f"Strategy: {strategy_name}")
            print(f"Private Key: {key_hex}")
            print(f"Address: {address}")
            print(f"Contains 0x77: {has_known_byte}")
            print(f"{'='*70}")
            return True

    except Exception as e:
        pass

    return False


def main():
    """Main solver function."""
    print("="*70)
    print("Zden Crypto Puzzle Level 5 - Final Solver")
    print("="*70)

    # Load image
    print("\nLoading puzzle image...")
    data = load_image()
    print(f"Image shape: {data.shape}")

    # Extract rectangle coordinates
    print("\nExtracting rectangle coordinates...")
    X, Y = get_rectangle_coordinates(data, RECTANGLE_CENTERS)
    print(f"Extracted coordinates for {len(X)} rectangles")

    # Calculate areas
    print("\nCalculating rectangle areas...")
    A = calculate_areas(X, Y)
    print(f"Calculated areas (first 5 outer): {A[:5, 0]}")
    print(f"Calculated areas (first 5 inner): {A[:5, 1]}")

    # Generate pairing indices
    print("\nGenerating pairing strategies...")
    pairing_indices = generate_pairing_indices()
    print(f"Created {len(pairing_indices)} pairing methods")

    # Create byte values
    print("\nCreating byte value candidates...")
    byte_values = create_byte_values(A, pairing_indices)
    print(f"Created byte values matrix: {byte_values.shape}")

    # Apply normalization strategies
    print("\nApplying normalization strategies...")
    strategies = apply_normalization_strategies(byte_values)
    print(f"Generated {len(strategies)} key candidates")

    # Test all keys
    print(f"\nTesting {len(strategies)} private key candidates...")
    print("-"*70)

    solutions_found = []
    for strategy_name, normalized_bytes in strategies:
        # Convert to hex
        key_hex = ''.join([f'{b:02x}' for b in normalized_bytes])

        if test_key(key_hex, strategy_name):
            solutions_found.append((strategy_name, key_hex))

            # Save solution
            with open('SOLUTION.txt', 'w') as f:
                f.write(f"Private Key: {key_hex}\n")
                f.write(f"Address: {TARGET_ADDRESS}\n")
                f.write(f"Strategy: {strategy_name}\n")

    print(f"\n{'='*70}")
    if solutions_found:
        print(f"✓ Found {len(solutions_found)} solution(s)!")
    else:
        print("✗ No solution found.")
        print("\nNote: The puzzle may require additional insights or")
        print("different interpretations of the hints that aren't")
        print("captured in the current implementation.")

    print(f"{'='*70}")


if __name__ == "__main__":
    main()
