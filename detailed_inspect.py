#!/usr/bin/env python3
"""
Detailed inspection of the puzzle image to understand the exact structure.
"""

import cv2
import numpy as np

img = cv2.imread('crypto5fix.png')
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

print("Detailed Image Inspection")
print("=" * 70)

# Binary threshold
_, binary = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)

# Find contours with hierarchy
contours, hierarchy = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

print(f"Total contours: {len(contours)}")

# Analyze all rectangles with their hierarchy
rectangles = []
for i, cnt in enumerate(contours):
    epsilon = 0.02 * cv2.arcLength(cnt, True)
    approx = cv2.approxPolyDP(cnt, epsilon, True)

    if len(approx) == 4:
        area = cv2.contourArea(cnt)
        x, y, w, h = cv2.boundingRect(cnt)

        if area > 10:  # Even very small ones
            h_info = hierarchy[0][i]
            rectangles.append({
                'id': i,
                'area': area,
                'bbox': (x, y, w, h),
                'next': h_info[0],
                'prev': h_info[1],
                'first_child': h_info[2],
                'parent': h_info[3]
            })

print(f"Total rectangles (area > 10): {len(rectangles)}")

# Find rectangles with exactly one child
parents_with_one_child = []
for rect in rectangles:
    if rect['first_child'] >= 0:
        # Count children
        child_id = rect['first_child']
        children = []
        while child_id >= 0 and child_id < len(contours):
            # Check if child is also a rectangle
            child_cnt = contours[child_id]
            child_approx = cv2.approxPolyDP(child_cnt, 0.02 * cv2.arcLength(child_cnt, True), True)
            if len(child_approx) == 4:
                children.append(child_id)

            # Move to next sibling
            if child_id < len(hierarchy[0]):
                child_id = hierarchy[0][child_id][0]  # next sibling
            else:
                break

            if child_id == rect['first_child']:  # Avoid infinite loop
                break

        if len(children) == 1:
            parents_with_one_child.append({
                'parent': rect,
                'child_id': children[0]
            })

print(f"Rectangles with exactly one rectangular child: {len(parents_with_one_child)}")

# Calculate shell areas for these parent-child pairs
shells = []
for pair in parents_with_one_child:
    parent = pair['parent']
    child_cnt = contours[pair['child_id']]
    child_area = cv2.contourArea(child_cnt)

    shell_area = parent['area'] - child_area
    if shell_area > 0:
        shells.append({
            'parent_id': parent['id'],
            'child_id': pair['child_id'],
            'outer_area': parent['area'],
            'inner_area': child_area,
            'shell_area': shell_area,
            'position': parent['bbox'][:2]
        })

print(f"Valid shells (outer > inner): {len(shells)}")

# Sort by position (reading order: top-to-bottom, left-to-right)
shells.sort(key=lambda s: (s['position'][1], s['position'][0]))

print(f"\nShell statistics:")
print(f"  Min shell area: {min(s['shell_area'] for s in shells):.1f}")
print(f"  Max shell area: {max(s['shell_area'] for s in shells):.1f}")
print(f"  Mean shell area: {np.mean([s['shell_area'] for s in shells]):.1f}")

# Print first 10 and last 10 shell areas
print(f"\nFirst 10 shell areas:")
for i in range(min(10, len(shells))):
    s = shells[i]
    print(f"  {i+1}. Shell area: {s['shell_area']:.1f} (outer: {s['outer_area']:.1f}, inner: {s['inner_area']:.1f}) at ({s['position'][0]}, {s['position'][1]})")

if len(shells) > 10:
    print(f"\nLast 10 shell areas:")
    for i in range(max(0, len(shells)-10), len(shells)):
        s = shells[i]
        print(f"  {i+1}. Shell area: {s['shell_area']:.1f} (outer: {s['outer_area']:.1f}, inner: {s['inner_area']:.1f}) at ({s['position'][0]}, {s['position'][1]})")

# Check for any nested structures deeper than 2 levels
print(f"\nChecking for deeper nesting...")
deep_nests = []
for i, cnt in enumerate(contours):
    depth = 0
    parent_id = hierarchy[0][i][3]
    visited = set()

    while parent_id >= 0 and parent_id not in visited:
        depth += 1
        visited.add(parent_id)
        parent_id = hierarchy[0][parent_id][3]

    if depth > 2:
        deep_nests.append((i, depth))

if deep_nests:
    print(f"  Found {len(deep_nests)} contours with depth > 2")
    print(f"  Max depth: {max(d for _, d in deep_nests)}")
else:
    print(f"  No contours with depth > 2")

# Analyze area distribution to find outliers
if len(rectangles) > 0:
    areas = [r['area'] for r in rectangles]
    print(f"\nRectangle area distribution:")
    print(f"  Min: {min(areas):.1f}")
    print(f"  Q1 (25%): {np.percentile(areas, 25):.1f}")
    print(f"  Median: {np.median(areas):.1f}")
    print(f"  Q3 (75%): {np.percentile(areas, 75):.1f}")
    print(f"  Max: {max(areas):.1f}")

    # Count by area range
    print(f"\nRectangles by area range:")
    ranges = [(0, 100), (100, 500), (500, 1000), (1000, 5000), (5000, float('inf'))]
    for low, high in ranges:
        count = sum(1 for a in areas if low <= a < high)
        print(f"  {low}-{high}: {count}")

print(f"\n{'='*70}")
