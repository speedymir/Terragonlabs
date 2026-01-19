#!/usr/bin/env python3
import numpy as np
import cv2

# Load image
img = cv2.imread('crypto5fix.png')
data = img[:, :, 0].astype(float)

# Delete non-rectangle data
data[780:950, 1:140] = 0
data[780:950, 770:950] = 0
data[890:950, 1:950] = 0

print(f"Image shape: {data.shape}")
print(f"Unique values: {np.unique(data)}")
print(f"Number of white pixels: {np.sum(data == 255)}")
print(f"Number of black pixels: {np.sum(data == 0)}")

# Test first rectangle center
cy, cx = 125, 215
print(f"\nTesting rectangle at center ({cy}, {cx}):")

# Check row
row = data[cy, :]
print(f"Row at y={cy}:")
print(f"  Unique values in row: {np.unique(row)}")
print(f"  Pixels around x={cx}: {row[cx-10:cx+10]}")

# Check column
col = data[:, cx]
print(f"Column at x={cx}:")
print(f"  Unique values in col: {np.unique(col)}")
print(f"  Pixels around y={cy}: {col[cy-10:cy+10]}")

# Find white pixels in row
white_in_row = np.where(row == 255)[0]
if len(white_in_row) > 0:
    print(f"\nWhite pixels in row (first 20): {white_in_row[:20]}")
    print(f"White pixels in row (last 20): {white_in_row[-20:]}")

# Find white pixels in column
white_in_col = np.where(col == 255)[0]
if len(white_in_col) > 0:
    print(f"\nWhite pixels in col (first 20): {white_in_col[:20]}")
    print(f"White pixels in col (last 20): {white_in_col[-20:]}")
