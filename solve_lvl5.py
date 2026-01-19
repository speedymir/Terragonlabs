#!/usr/bin/env python3
"""
Zden Crypto Puzzle Level 5 - Rectangles Solver

This script attempts to solve the Level 5 puzzle by:
1. Detecting 64 rectangular shells in the puzzle image
2. Calculating their areas
3. Summing consecutive pairs to generate 32 bytes
4. Applying operations to constrain values to byte range (0-255)
5. Testing the resulting private key
"""

import requests
import cv2
import numpy as np
from PIL import Image
import hashlib
import binascii
from typing import List, Tuple, Optional
import ecdsa
import base58

# Bitcoin address to match
TARGET_ADDRESS = "1cryptoGeCRiTzVgxBQcKFFjSVydN1GW7"
KNOWN_BYTE = 0x77  # One byte of the private key


def download_puzzle_image(url: str = "http://crypto.haluska.sk/crypto5fix.png",
                          output_path: str = "crypto5fix.png") -> str:
    """Download the puzzle image."""
    print(f"Downloading puzzle image from {url}...")
    response = requests.get(url)
    response.raise_for_status()

    with open(output_path, 'wb') as f:
        f.write(response.content)
    print(f"Image saved to {output_path}")
    return output_path


def detect_rectangles(image_path: str) -> List[Tuple[int, int, int, int]]:
    """
    Detect rectangles in the puzzle image.
    Returns list of rectangles as (x, y, width, height).
    """
    print("\nDetecting rectangles in image...")

    # Read image
    img = cv2.imread(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Apply threshold to get binary image
    _, binary = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY_INV)

    # Find contours
    contours, _ = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

    rectangles = []
    for cnt in contours:
        # Approximate contour to polygon
        epsilon = 0.02 * cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, epsilon, True)

        # Check if it's a rectangle (4 vertices)
        if len(approx) == 4:
            x, y, w, h = cv2.boundingRect(cnt)
            area = cv2.contourArea(cnt)
            if area > 50:  # Filter out noise
                rectangles.append((x, y, w, h, area))

    print(f"Found {len(rectangles)} rectangles")
    return rectangles


def calculate_shell_areas(rectangles: List[Tuple]) -> List[float]:
    """
    Calculate the area of rectangular shells.
    A shell is the difference between outer and inner rectangles.
    """
    print("\nCalculating shell areas...")

    # Sort rectangles by size (assuming they're in pairs)
    sorted_rects = sorted(rectangles, key=lambda r: r[4])  # Sort by area

    shell_areas = []
    # Process in pairs (outer - inner = shell)
    for i in range(0, len(sorted_rects), 2):
        if i + 1 < len(sorted_rects):
            outer_area = sorted_rects[i + 1][4]
            inner_area = sorted_rects[i][4]
            shell_area = outer_area - inner_area
            shell_areas.append(shell_area)

    print(f"Calculated {len(shell_areas)} shell areas")
    return shell_areas


def sum_consecutive_rectangles(areas: List[float]) -> List[int]:
    """
    Sum consecutive pairs of rectangle areas to create bytes.
    64 rectangles -> 32 pairs -> 32 bytes
    """
    print("\nSumming consecutive rectangle pairs...")

    bytes_list = []
    for i in range(0, len(areas) - 1, 2):
        pair_sum = areas[i] + areas[i + 1]
        bytes_list.append(pair_sum)

    print(f"Created {len(bytes_list)} byte candidates")
    return bytes_list


def apply_byte_range_operations(values: List[float]) -> List[int]:
    """
    Apply operations to constrain values to byte range (0-255).
    Try different operations: modulo, normalization, etc.
    """
    print("\nApplying byte range operations...")

    strategies = []

    # Strategy 1: Simple modulo 256
    mod_bytes = [int(v) % 256 for v in values]
    strategies.append(("modulo_256", mod_bytes))

    # Strategy 2: Normalize to 0-255
    min_val = min(values)
    max_val = max(values)
    if max_val > min_val:
        norm_bytes = [int((v - min_val) / (max_val - min_val) * 255) for v in values]
        strategies.append(("normalized", norm_bytes))

    # Strategy 3: Scale down by constant factor
    scale_factors = [10, 100, 1000, 10000]
    for factor in scale_factors:
        scaled_bytes = [int(v / factor) % 256 for v in values]
        strategies.append((f"scaled_{factor}", scaled_bytes))

    # Strategy 4: Square root then modulo
    sqrt_bytes = [int(np.sqrt(abs(v))) % 256 for v in values]
    strategies.append(("sqrt_mod", sqrt_bytes))

    return strategies


def private_key_to_address(private_key_bytes: bytes) -> str:
    """
    Convert a private key to a Bitcoin address.
    """
    # Create signing key
    sk = ecdsa.SigningKey.from_string(private_key_bytes, curve=ecdsa.SECP256k1)
    vk = sk.get_verifying_key()

    # Get public key (uncompressed)
    public_key = b'\x04' + vk.to_string()

    # SHA-256 hash
    sha256_hash = hashlib.sha256(public_key).digest()

    # RIPEMD-160 hash
    ripemd160 = hashlib.new('ripemd160')
    ripemd160.update(sha256_hash)
    hashed_public_key = ripemd160.digest()

    # Add version byte (0x00 for mainnet)
    versioned_hash = b'\x00' + hashed_public_key

    # Double SHA-256 for checksum
    checksum = hashlib.sha256(hashlib.sha256(versioned_hash).digest()).digest()[:4]

    # Append checksum and encode to Base58
    address_bytes = versioned_hash + checksum
    address = base58.b58encode(address_bytes).decode('utf-8')

    return address


def test_private_key(byte_list: List[int], strategy_name: str) -> Optional[str]:
    """
    Test if a byte sequence produces the target Bitcoin address.
    """
    if len(byte_list) != 32:
        print(f"Warning: {strategy_name} - Expected 32 bytes, got {len(byte_list)}")
        return None

    # Check if known byte 0x77 is present
    if KNOWN_BYTE in byte_list:
        print(f"  ✓ {strategy_name} contains known byte 0x77 at position {byte_list.index(KNOWN_BYTE)}")

    private_key_bytes = bytes(byte_list)
    private_key_hex = binascii.hexlify(private_key_bytes).decode('utf-8')

    try:
        address = private_key_to_address(private_key_bytes)
        print(f"  {strategy_name}: {private_key_hex[:16]}... -> {address}")

        if address == TARGET_ADDRESS:
            print(f"\n🎉 SOLUTION FOUND! 🎉")
            print(f"Strategy: {strategy_name}")
            print(f"Private Key (hex): {private_key_hex}")
            print(f"Address: {address}")
            return private_key_hex
    except Exception as e:
        print(f"  {strategy_name}: Error generating address - {e}")

    return None


def main():
    """Main solver function."""
    print("=" * 60)
    print("Zden Crypto Puzzle Level 5 - Rectangles Solver")
    print("=" * 60)

    # Download image
    image_path = "crypto5fix.png"
    try:
        download_puzzle_image(output_path=image_path)
    except Exception as e:
        print(f"Error downloading image: {e}")
        print("Please ensure the image is available at crypto5fix.png")
        return

    # Detect rectangles
    rectangles = detect_rectangles(image_path)

    if len(rectangles) < 64:
        print(f"\nWarning: Expected 64 rectangles, found {len(rectangles)}")
        print("Rectangle detection may need adjustment.")

    # Calculate shell areas
    shell_areas = calculate_shell_areas(rectangles)

    # Sum consecutive rectangles
    byte_candidates = sum_consecutive_rectangles(shell_areas)

    # Apply different operations to get byte range
    strategies = apply_byte_range_operations(byte_candidates)

    # Test each strategy
    print("\nTesting private key candidates...")
    print("-" * 60)

    for strategy_name, byte_list in strategies:
        solution = test_private_key(byte_list, strategy_name)
        if solution:
            # Save solution
            with open('SOLUTION.txt', 'w') as f:
                f.write(f"Private Key: {solution}\n")
                f.write(f"Address: {TARGET_ADDRESS}\n")
                f.write(f"Strategy: {strategy_name}\n")
            break

    print("\n" + "=" * 60)
    print("Analysis complete. Check output above for results.")
    print("=" * 60)


if __name__ == "__main__":
    main()
