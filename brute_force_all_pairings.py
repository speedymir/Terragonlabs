#!/usr/bin/env python3
"""
Since "consecutive" was crossed out, maybe the pairing is completely different.
Let's try to brute-force different pairing schemes systematically.

There are C(64,2) ways to choose 2 rectangles, but we need 32 non-overlapping pairs.
That's still a huge space, but we can try structured approaches.
"""

import numpy as np
import cv2
import hashlib
import ecdsa
import base58
import sys

TARGET_ADDRESS = "1cryptoGeCRiTzVgxBQcKFFjSVydN1GW7"
KNOWN_BYTE = 0x77

CENTERS = [
    (125, 215), (125, 290), (125, 370), (125, 445), (125, 510), (125, 600), (123, 670), (125, 730),
    (223, 240), (223, 278), (223, 327), (223, 400), (223, 470), (223, 525), (223, 578), (223, 670),
    (322, 247), (322, 335), (322, 416), (322, 489), (322, 543), (322, 590), (322, 650), (322, 704),
    (420, 192), (420, 273), (420, 342), (420, 403), (420, 477), (420, 562), (420, 640), (420, 738),
    (522, 245), (522, 299), (522, 362), (522, 417), (522, 478), (522, 564), (522, 632), (522, 691),
    (623, 274), (623, 324), (623, 386), (623, 454), (623, 507), (623, 547), (623, 588), (623, 650),
    (720, 230), (720, 323), (720, 397), (720, 490), (722, 570), (722, 602), (722, 642), (722, 718),
    (822, 243), (822, 320), (822, 380), (822, 450), (822, 523), (822, 591), (822, 648), (822, 703)
]

def load():
    img = cv2.imread('crypto5fix.png')
    data = img[:, :, 0]
    data = (data > 127).astype(float)
    data[780:950, 1:140] = 0
    data[780:950, 770:950] = 0
    data[890:950, 1:950] = 0
    return data

def extract(data):
    vals = []
    for cy, cx in CENTERS:
        row, col = data[cy, :], data[:, cx]
        ix = np.arange(len(row))
        iy = np.arange(len(col))
        xi1 = np.where((row == 1) & (ix < cx))[0]
        xi1 = xi1[-1] if len(xi1) > 0 else cx
        xi2 = np.where((row == 1) & (ix >= cx))[0]
        xi2 = xi2[0] if len(xi2) > 0 else cx
        xo1 = np.where((row == 0) & (ix <= xi1))[0]
        xo1 = xo1[-1] + 1 if len(xo1) > 0 else 0
        xo2 = np.where((row == 0) & (ix >= xi2))[0]
        xo2 = xo2[0] - 1 if len(xo2) > 0 else len(row) - 1
        yi1 = np.where((col == 1) & (iy < cy))[0]
        yi1 = yi1[-1] if len(yi1) > 0 else cy
        yi2 = np.where((col == 1) & (iy >= cy))[0]
        yi2 = yi2[0] if len(yi2) > 0 else cy
        yo1 = np.where((col == 0) & (iy <= yi1))[0]
        yo1 = yo1[-1] + 1 if len(yo1) > 0 else 0
        yo2 = np.where((col == 0) & (iy >= yi2))[0]
        yo2 = yo2[0] - 1 if len(yo2) > 0 else len(col) - 1
        ow, oh = abs(xo2 - xo1) + 1, abs(yo2 - yo1) + 1
        iw, ih = abs(xi2 - xi1) - 2 + 1, abs(yi2 - yi1) - 2 + 1
        region = data[yo1:yo2+1, xo1:xo2+1]
        vals.append(np.sum(region == 1))
    return np.array(vals, dtype=float)

def addr(key_hex):
    try:
        pk = bytes.fromhex(key_hex)
        sk = ecdsa.SigningKey.from_string(pk, curve=ecdsa.SECP256k1)
        pub = b'\x04' + sk.get_verifying_key().to_string()
        sha = hashlib.sha256(pub).digest()
        rip = hashlib.new('ripemd160')
        rip.update(sha)
        ver = b'\x00' + rip.digest()
        chk = hashlib.sha256(hashlib.sha256(ver).digest()).digest()[:4]
        return base58.b58encode(ver + chk).decode('utf-8')
    except:
        return ""

def test(bvals, name):
    if len(bvals) != 32:
        return False
    key = ''.join([f'{int(b):02x}' for b in bvals])
    if addr(key) == TARGET_ADDRESS:
        print(f"\n🎉 SOLUTION: {name}\nKey: {key}\n")
        with open('SOLUTION.txt', 'w') as f:
            f.write(f"Key: {key}\nStrategy: {name}\n")
        return True
    return False

print("="*70)
print("Brute Force All Reasonable Pairing Schemes")
print("="*70)

data = load()
vals = extract(data)
print(f"Values: {vals[:5]}...")

# Apply hints
vals_h = vals.copy()
vals_h[39] *= 17
vals_h[52] *= 6

tested = 0

# Try stride-based pairings: pair i with i+stride
for stride in range(1, 33):
    for vals_variant, vname in [(vals, "no_hint"), (vals_h, "hint")]:
        for div in [1, 4, 10, 16]:
            scaled = vals_variant / div
            pairs = []
            used = set()
            for i in range(64):
                if i not in used:
                    j = (i + stride) % 64
                    if j not in used and j != i:
                        pairs.append((i, j))
                        used.add(i)
                        used.add(j)
                    if len(pairs) == 32:
                        break
            if len(pairs) == 32:
                pair_sums = np.array([scaled[p[0]] + scaled[p[1]] for p in pairs])
                bytes_mod = pair_sums.astype(int) % 256
                if test(bytes_mod, f"stride{stride}_{vname}_div{div}"):
                    sys.exit(0)
                tested += 1
                if tested % 100 == 0:
                    print(f"Tested: {tested}...", end='\r')

# Try pairing based on grid positions
grid = np.arange(64).reshape(8, 8)
print(f"\nTrying grid-based pairings...")

# Horizontal pairs in each row
pairs_h = []
for row in range(8):
    for col in range(0, 8, 2):
        pairs_h.append((grid[row, col], grid[row, col+1]))

# Vertical pairs in each column
pairs_v = []
for col in range(8):
    for row in range(0, 8, 2):
        pairs_v.append((grid[row, col], grid[row+1, col]))

# Diagonal pairs
pairs_d = []
for i in range(32):
    r1, c1 = i // 8, i % 8
    r2, c2 = 7 - r1, 7 - c1
    if (r1, c1) < (r2, c2):  # Avoid duplicates
        pairs_d.append((grid[r1, c1], grid[r2, c2]))

all_grid_pairs = [("horizontal", pairs_h), ("vertical", pairs_v), ("diagonal", pairs_d)]

for pair_name, pairs in all_grid_pairs:
    if len(pairs) != 32:
        continue
    for vals_variant, vname in [(vals, "no_hint"), (vals_h, "hint")]:
        for div in [1, 2, 4, 8, 10, 16]:
            scaled = vals_variant / div
            pair_sums = np.array([scaled[p[0]] + scaled[p[1]] for p in pairs])
            bytes_mod = pair_sums.astype(int) % 256
            if test(bytes_mod, f"grid_{pair_name}_{vname}_div{div}"):
                sys.exit(0)
            tested += 1

print(f"\nTotal tested: {tested}")
