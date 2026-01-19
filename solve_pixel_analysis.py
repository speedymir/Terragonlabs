#!/usr/bin/env python3
"""
Alternative approach: What if the answer isn't in the areas, but in
the exact pixel counts, positions, or other properties?

Let's try extracting the EXACT pixel counts for each rectangle.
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


def load_image(path: str = 'crypto5fix.png') -> np.ndarray:
    img = cv2.imread(path)
    data = img[:, :, 0]
    data = (data > 127).astype(float)
    data[780:950, 1:140] = 0
    data[780:950, 770:950] = 0
    data[890:950, 1:950] = 0
    return data


def count_exact_pixels_in_rectangles(data: np.ndarray, centers) -> dict:
    """Count the EXACT number of white pixels in each rectangle region."""
    pixel_counts = {'shell_pixels': np.zeros(64), 'total_pixels': np.zeros(64)}

    for idx, (cy, cx) in enumerate(centers):
        # Get bounding box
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

        # Extract the region and count white pixels
        region = data[yo_1:yo_2+1, xo_1:xo_2+1]
        white_pixel_count = np.sum(region == 1)

        pixel_counts['shell_pixels'][idx] = white_pixel_count
        pixel_counts['total_pixels'][idx] = region.size

    return pixel_counts


def try_direct_byte_encoding(pixel_counts: dict) -> list:
    """
    What if each rectangle directly encodes a nibble (4 bits = 0-15)?
    Or maybe the pixel count modulo some value gives us the byte directly?
    """
    strategies = []

    shell_pixels = pixel_counts['shell_pixels']

    # Try: pixel count modulo 16 (for nibbles)
    nibbles = (shell_pixels % 16).astype(int)
    # Combine pairs of nibbles into bytes
    bytes_from_nibbles = np.array([(nibbles[i] << 4) | nibbles[i+1] for i in range(0, 64, 2)])
    strategies.append(("pixels_mod16_nibbles", bytes_from_nibbles))

    # Try: pixel count modulo 256 directly
    bytes_direct = (shell_pixels % 256).astype(int)
    # Sum consecutive pairs
    bytes_summed = np.array([bytes_direct[i] + bytes_direct[i+1] for i in range(0, 64, 2)])
    bytes_summed_mod = bytes_summed % 256
    strategies.append(("pixels_mod256_sum", bytes_summed_mod))

    # Try: just take every other pixel count as a byte
    bytes_alt = (shell_pixels[::2] % 256).astype(int)
    strategies.append(("pixels_alternate_mod256", bytes_alt))

    # Try: pixel count divided by a factor
    for factor in [2, 4, 8, 10, 16]:
        bytes_div = ((shell_pixels / factor) % 256).astype(int)
        bytes_summed = np.array([bytes_div[i] + bytes_div[i+1] for i in range(0, 64, 2)])
        bytes_summed_mod = bytes_summed % 256
        strategies.append((f"pixels_div{factor}_sum", bytes_summed_mod))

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
        has_known = KNOWN_BYTE in bytes.fromhex(key_hex)
        if address == TARGET_ADDRESS:
            print(f"\n{'='*70}")
            print(f"🎉 SOLUTION FOUND! 🎉")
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
    print("="*70)
    print("Zden Level 5 - Exact Pixel Count Analysis")
    print("="*70)

    data = load_image()

    print("\nCounting exact pixels in each rectangle...")
    pixel_counts = count_exact_pixels_in_rectangles(data, RECTANGLE_CENTERS)

    print(f"Shell pixel counts (first 10): {pixel_counts['shell_pixels'][:10]}")

    print("\nTrying direct byte encoding strategies...")
    strategies = try_direct_byte_encoding(pixel_counts)

    solutions = []
    for strategy_name, byte_vals in strategies:
        if len(byte_vals) != 32:
            print(f"  {strategy_name}: Wrong length ({len(byte_vals)})")
            continue

        print(f"  Testing {strategy_name}...")
        print(f"    First 5 bytes: {byte_vals[:5]}")
        print(f"    Contains 0x77: {KNOWN_BYTE in byte_vals}")

        key_hex = ''.join([f'{b:02x}' for b in byte_vals])

        if test_key(key_hex, strategy_name):
            solutions.append((strategy_name, key_hex))
            with open('SOLUTION.txt', 'w') as f:
                f.write(f"Private Key: {key_hex}\n")
                f.write(f"Address: {TARGET_ADDRESS}\n")
                f.write(f"Strategy: {strategy_name}\n")

    print(f"\n{'='*70}")
    if solutions:
        print(f"✓ Found {len(solutions)} solution(s)!")
    else:
        print("✗ No solution found.")
        print("\nThis puzzle is extremely challenging. It may require:")
        print("  - A completely novel interpretation of the hints")
        print("  - Additional context from other Zden puzzles")
        print("  - Cryptographic operations we haven't considered")
        print("  - The puzzle may still contain errors despite the 'fix'")

    print(f"{'='*70}")


if __name__ == "__main__":
    main()
