#!/usr/bin/env python3
"""
Analyze the crypto5fix.png image to understand its structure better.
"""

import cv2
import numpy as np
from PIL import Image

# Load image
img_path = 'crypto5fix.png'
img = cv2.imread(img_path)
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

print("Image Analysis")
print("=" * 60)
print(f"Image shape: {img.shape}")
print(f"Image dtype: {img.dtype}")

# Check unique pixel values
unique_vals = np.unique(gray)
print(f"\nUnique grayscale values: {len(unique_vals)}")
print(f"Min: {unique_vals.min()}, Max: {unique_vals.max()}")
print(f"First 20 unique values: {unique_vals[:20]}")

# Try different threshold values
print("\nTrying different thresholds:")
for thresh_val in [50, 100, 127, 150, 200, 240]:
    _, binary = cv2.threshold(gray, thresh_val, 255, cv2.THRESH_BINARY)
    contours, hierarchy = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

    # Filter for rectangles
    rectangles = []
    for cnt in contours:
        epsilon = 0.02 * cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, epsilon, True)
        if len(approx) == 4:
            area = cv2.contourArea(cnt)
            if area > 50:  # Filter small noise
                rectangles.append((cnt, area))

    print(f"  Threshold {thresh_val}: {len(contours)} contours, {len(rectangles)} rectangles")

# Try edge detection
print("\nEdge detection approaches:")
edges = cv2.Canny(gray, 50, 150)
contours, _ = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
print(f"  Canny edges: {len(contours)} contours")

# Analyze the structure more carefully
# The image should have 64 rectangular shells in an 8x8 grid
print("\nLooking for grid structure...")

# Try to detect lines (for grid structure)
lines = cv2.HoughLinesP(edges, 1, np.pi/180, 50, minLineLength=30, maxLineGap=10)
if lines is not None:
    print(f"  Detected {len(lines)} lines using Hough transform")

# Save visualization
vis_img = img.copy()
_, binary = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
contours, hierarchy = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

# Draw all contours
cv2.drawContours(vis_img, contours, -1, (0, 255, 0), 1)
cv2.imwrite('analysis_contours.png', vis_img)
print(f"\nVisualization saved to analysis_contours.png")

# Hierarchical structure analysis
print(f"\nHierarchy analysis:")
if hierarchy is not None:
    print(f"  Hierarchy shape: {hierarchy.shape}")
    # Count parent-child relationships
    parent_counts = {}
    for i, h in enumerate(hierarchy[0]):
        next_sibling, prev_sibling, first_child, parent = h
        if parent not in parent_counts:
            parent_counts[parent] = 0
        parent_counts[parent] += 1

    print(f"  Parent-child relationships: {len(parent_counts)} unique parents")

print("\n" + "=" * 60)
