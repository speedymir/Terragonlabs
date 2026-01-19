#!/usr/bin/env python3
"""
Zden Crypto Puzzle Level 5 - Improved Rectangles Solver

Uses hierarchical contour analysis to properly identify the 64 shell structures.
"""

import requests
import cv2
import numpy as np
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
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        with open(output_path, 'wb') as f:
            f.write(response.content)
        print(f"Image saved to {output_path}")
        return output_path
    except:
        if os.path.exists(output_path):
            print(f"Using existing {output_path}")
            return output_path
        raise


def extract_shell_areas_from_hierarchy(image_path: str) -> List[float]:
    """
    Extract the 64 rectangular shell areas using contour hierarchy.
    A shell is defined as an outer rectangle with an inner rectangle (hole).
    """
    print("\nAnalyzing image structure...")

    img = cv2.imread(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Binary threshold (image has only 0 and 255 values)
    _, binary = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)

    # Find contours with hierarchy
    contours, hierarchy = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

    print(f"Found {len(contours)} total contours")

    # Build shell structures using hierarchy
    # hierarchy[i] = [next, previous, first_child, parent]
    shells = []

    for i, cnt in enumerate(contours):
        # Check if this contour is a rectangle
        epsilon = 0.02 * cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, epsilon, True)

        if len(approx) == 4:
            area = cv2.contourArea(cnt)
            if area < 100:  # Skip very small contours (noise)
                continue

            # Check if this rectangle has a child (inner rectangle)
            h = hierarchy[0][i]
            first_child = h[2]

            if first_child >= 0:
                # This is an outer rectangle with a child
                child_cnt = contours[first_child]
                child_approx = cv2.approxPolyDP(child_cnt, 0.02 * cv2.arcLength(child_cnt, True), True)

                if len(child_approx) == 4:
                    # Child is also a rectangle
                    child_area = cv2.contourArea(child_cnt)
                    shell_area = area - child_area

                    if shell_area > 0:
                        x, y, w, h = cv2.boundingRect(cnt)
                        shells.append({
                            'outer_area': area,
                            'inner_area': child_area,
                            'shell_area': shell_area,
                            'position': (x, y),
                            'size': (w, h)
                        })

    print(f"Identified {len(shells)} shell structures")

    # Sort shells by position (top-to-bottom, left-to-right)
    # Assuming 8x8 grid layout
    shells.sort(key=lambda s: (s['position'][1] // 100, s['position'][0] // 100))

    shell_areas = [s['shell_area'] for s in shells]

    # Debug output
    print(f"\nShell areas (first 10): {shell_areas[:10]}")
    if len(shell_areas) >= 64:
        print(f"Shell areas 60-64: {shell_areas[60:64]}")

    return shell_areas


def create_bytes_from_areas(areas: List[float], method: str = "consecutive_pairs") -> List[int]:
    """
    Create 32 bytes from rectangle areas.

    Methods:
    - consecutive_pairs: Sum areas[i] + areas[i+1] for i=0,2,4,...62
    - alternate_pairs: Sum areas[i] + areas[i+32]
    """
    if method == "consecutive_pairs":
        # Sum consecutive pairs: (0+1), (2+3), (4+5), ..., (62+63)
        byte_values = []
        for i in range(0, min(64, len(areas)), 2):
            if i + 1 < len(areas):
                pair_sum = areas[i] + areas[i + 1]
                byte_values.append(pair_sum)
        return byte_values

    elif method == "alternate_pairs":
        # Sum first half with second half: (0+32), (1+33), ..., (31+63)
        byte_values = []
        for i in range(min(32, len(areas) // 2)):
            if i + 32 < len(areas):
                pair_sum = areas[i] + areas[i + 32]
                byte_values.append(pair_sum)
        return byte_values

    return []


def apply_byte_operations(values: List[float], verbose: bool = False) -> List[Tuple[str, List[int]]]:
    """
    Try various operations to map float values to byte range (0-255).
    """
    if len(values) == 0:
        return []

    strategies = []

    # Strategy 1: Modulo 256
    mod_bytes = [int(v) % 256 for v in values]
    strategies.append(("modulo_256", mod_bytes))

    # Strategy 2: Normalize to 0-255
    min_val = min(values)
    max_val = max(values)
    if max_val > min_val:
        norm_bytes = [int((v - min_val) / (max_val - min_val) * 255) for v in values]
        strategies.append(("normalized", norm_bytes))

    # Strategy 3: Scale by different factors
    for factor in [1, 10, 100, 256, 1000]:
        scaled = [int(v / factor) % 256 for v in values]
        strategies.append((f"scaled_div{factor}", scaled))

    # Strategy 4: Square root then modulo
    sqrt_bytes = [int(np.sqrt(abs(v))) % 256 for v in values]
    strategies.append(("sqrt_mod256", sqrt_bytes))

    # Strategy 5: Direct integer conversion (if values are already in range)
    if all(0 <= v <= 255 for v in values):
        direct = [int(v) for v in values]
        strategies.append(("direct", direct))

    # Strategy 6: Log scale
    log_bytes = [int(np.log1p(abs(v)) * 10) % 256 for v in values]
    strategies.append(("log_scale", log_bytes))

    if verbose:
        print(f"\nGenerated {len(strategies)} different byte mapping strategies")

    return strategies


def private_key_to_address(private_key_bytes: bytes) -> str:
    """Convert a private key to a Bitcoin address."""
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


def test_private_key(byte_list: List[int], strategy_name: str, verbose: bool = True) -> Optional[str]:
    """Test if a byte sequence produces the target Bitcoin address."""
    if len(byte_list) != 32:
        if verbose:
            print(f"  {strategy_name}: Wrong length ({len(byte_list)} bytes, need 32)")
        return None

    # Check for known byte
    has_known = KNOWN_BYTE in byte_list
    if verbose and has_known:
        print(f"  ✓ {strategy_name}: Contains known byte 0x77 at position {byte_list.index(KNOWN_BYTE)}")

    private_key_bytes = bytes(byte_list)
    private_key_hex = binascii.hexlify(private_key_bytes).decode('utf-8')

    try:
        address = private_key_to_address(private_key_bytes)

        if verbose:
            match_indicator = "🎯 MATCH!" if address == TARGET_ADDRESS else ""
            print(f"  {strategy_name}: {private_key_hex[:16]}... -> {address[:20]}... {match_indicator}")

        if address == TARGET_ADDRESS:
            print(f"\n{'='*60}")
            print(f"🎉 SOLUTION FOUND! 🎉")
            print(f"{'='*60}")
            print(f"Strategy: {strategy_name}")
            print(f"Private Key (hex): {private_key_hex}")
            print(f"Address: {address}")
            print(f"{'='*60}")
            return private_key_hex

    except Exception as e:
        if verbose:
            print(f"  {strategy_name}: Error - {e}")

    return None


def main():
    """Main solver function."""
    print("=" * 60)
    print("Zden Crypto Puzzle Level 5 - Rectangles Solver v2")
    print("=" * 60)

    # Download/load image
    image_path = "crypto5fix.png"
    try:
        download_puzzle_image(output_path=image_path)
    except Exception as e:
        print(f"Note: {e}")

    # Extract shell areas
    shell_areas = extract_shell_areas_from_hierarchy(image_path)

    if len(shell_areas) < 32:
        print(f"\n⚠ Warning: Only found {len(shell_areas)} shells, need at least 32 for consecutive pairs")
        return

    print(f"\n✓ Successfully extracted {len(shell_areas)} shell areas")

    # Try different pairing methods
    pairing_methods = ["consecutive_pairs"]
    if len(shell_areas) >= 64:
        pairing_methods.append("alternate_pairs")

    all_solutions = []

    for pairing_method in pairing_methods:
        print(f"\n{'='*60}")
        print(f"Testing pairing method: {pairing_method}")
        print(f"{'='*60}")

        byte_candidates = create_bytes_from_areas(shell_areas, pairing_method)
        print(f"Created {len(byte_candidates)} byte candidates")

        strategies = apply_byte_operations(byte_candidates, verbose=True)

        print(f"\nTesting {len(strategies)} strategies...")
        for strategy_name, byte_list in strategies:
            solution = test_private_key(byte_list, f"{pairing_method}_{strategy_name}")
            if solution:
                all_solutions.append((pairing_method, strategy_name, solution))

    # Summary
    print(f"\n{'='*60}")
    if all_solutions:
        print(f"✓ Found {len(all_solutions)} solution(s)!")
        for pairing, strategy, solution in all_solutions:
            print(f"  - {pairing} + {strategy}: {solution}")

            # Save solution
            with open('SOLUTION.txt', 'w') as f:
                f.write(f"Private Key: {solution}\n")
                f.write(f"Address: {TARGET_ADDRESS}\n")
                f.write(f"Pairing: {pairing}\n")
                f.write(f"Strategy: {strategy}\n")
    else:
        print("✗ No solution found with current approaches.")
        print("\nNext steps:")
        print("  1. Verify rectangle detection is correct")
        print("  2. Try different pairing/ordering strategies")
        print("  3. Investigate alternative byte range operations")

    print(f"{'='*60}")


if __name__ == "__main__":
    import os
    main()
