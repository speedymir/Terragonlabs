# Zden Crypto Puzzle Level 5 - Rectangles Solver

This repository contains tools for solving the Zden Level 5 cryptocurrency puzzle.

## Puzzle Overview

- **Prize**: 0.0055555 BTC (~$150)
- **Bitcoin Address**: `1cryptoGeCRiTzVgxBQcKFFjSVydN1GW7`
- **Status**: **UNSOLVED** (as of January 2026)
- **Puzzle Image**: `crypto5fix.png`

## Background

The Level 5 puzzle was initially released in 2018 but remained unsolved for over 3 years because it was incomplete. On December 12, 2021, the author (Zden) relaunched a corrected version with additional hints:

1. **White line under rectangle #40**: 17 pixels long
2. **White line under rectangle #53**: 6 pixels long
3. **Mini-puzzle hint** in the bottom-left corner with mathematical notations

## The Puzzle Structure

The image contains **64 rectangular shells** arranged in an 8×8 grid:

```
 1   2  3  4  5  6  7  8
 9  10 11 12 13 14 15 16
17  18 19 20 21 22 23 24
25  26 27 28 29 30 31 32
33  34 35 36 37 38 39 40
41  42 43 44 45 46 47 48
49  50 51 52 53  54 55 56
57  58 59 60 61 62 63 64
```

Each rectangular shell consists of:
- **Outer Rectangle (O)**: The solid rectangle bounded by the external border
- **Inner Rectangle (I)**: The solid black rectangle (hollow area)
- **Shell Area**: Difference between outer and inner rectangles (the white pixels)

## Official Hints

**Original hint** (with author's correction):
> "Sum of two ~~consecutive~~ following rectangles areas creates one byte of the private key.
> Apply more operations to obtain the results in byte range."

**Key details**:
- The word "consecutive" was crossed out, implying rectangles might not be paired consecutively
- Byte 0x77 is part of the private key (validation hint)
- A Bitcoin private key is 32 bytes (256 bits)
- Therefore, we need to create 32 pairs from 64 rectangles

## Solution Approach

### 1. Rectangle Measurement

Each rectangle's coordinates are extracted to calculate:
- Outer area (A_o)
- Inner area (A_i)
- Shell area (A_o - A_i)

The white line hints suggest special operations on rectangles #40 and #53:
- Rectangle #40 outer area × 17
- Rectangle #53 outer area × 6

### 2. Pairing Strategies

Since "consecutive" was crossed out, multiple pairing methods are possible:

**Method 1: Row-wise consecutive pairs**
- [1+2], [3+4], [5+6], ..., [63+64]

**Method 2: Row-based grouping**
- [1+9], [17+25], [33+41], [49+57], [2+10], ..., [56+64]

**Method 3: Column-wise pairing**
- Traverse by columns then rows

**Method 4: Other geometric patterns**
- Diagonal, spiral, or custom orderings

### 3. Byte Range Normalization

The sum of two rectangle areas typically exceeds 255 (byte range). Several operations have been tested:

1. **Modulo 256**: `(area1 + area2) % 256`
2. **Linear normalization**: `(value / max_value) * 255`
3. **Min-max normalization**: `((value - min) / (max - min)) * 255`
4. **Square root then modulo**: `sqrt(value) % 256`
5. **Logarithmic scaling**: `log(value) * factor % 256`

## Files in This Repository

- **solve_final.py**: Main solver implementing the MATLAB-based approach with all 64 rectangles hardcoded
- **solve_lvl5_v2.py**: Automated rectangle detection solver
- **analyze_image.py**: Image analysis tool to understand structure
- **detailed_inspect.py**: Debug tool for examining contours and hierarchy
- **requirements.txt**: Python dependencies
- **crypto5fix.png**: The puzzle image

## Installation

```bash
pip install -r requirements.txt
```

## Usage

Run the main solver:

```bash
python3 solve_final.py
```

This will:
1. Load the puzzle image
2. Extract all 64 rectangle coordinates using hardcoded centers
3. Calculate outer, inner, and shell areas
4. Apply hints (multiply rectangles #40 and #53 by line lengths)
5. Generate 4 pairing strategies × 3 area types × 3 normalization methods = 36 key candidates
6. Test each candidate against the target Bitcoin address
7. Save any solutions to `SOLUTION.txt`

## Current Status

As of this implementation, **no solution has been found**. This suggests:

1. **Alternative interpretations needed**: The hints may require different mathematical operations not yet explored
2. **Hidden patterns**: The mini-puzzle hint in the corner may encode additional transformations
3. **Different pairing logic**: The "following" rectangles might follow a specific geometric or mathematical pattern
4. **Complex operations**: Multiple chained operations might be needed beyond simple summation

## Possible Next Steps

1. **Decode the mini-puzzle hint**: The bottom-left corner contains notation like "LXIV" (64 in Roman numerals) and mathematical symbols
2. **Try different area metrics**: Perimeter, diagonal length, aspect ratio, etc.
3. **Explore recursive patterns**: Operations applied iteratively
4. **Consider the full hint context**: The "XIXOIO" and "Good luck! [/64] [#12]" portions may contain additional clues
5. **XOR or bitwise operations**: Instead of simple addition
6. **Matrix operations**: Treating the 8×8 grid as a matrix

## References

- [Zden's Crypto Puzzles Website](http://crypto.haluska.sk/)
- [Original Puzzle Image](http://crypto.haluska.sk/crypto5fix.png)
- [Bitcoin Address on Blockchain](https://www.blockchain.com/explorer/addresses/btc/1cryptoGeCRiTzVgxBQcKFFjSVydN1GW7)
- [HomelessPhD/Zden_LVL5 GitHub](https://github.com/HomelessPhD/Zden_LVL5) - MATLAB implementation
- [Original Hint Tweet](https://twitter.com/Zd3N/status/1077146640090316800)

## Contributing

If you discover new insights or approaches, please:
1. Test your hypothesis
2. Document your methodology
3. Share your findings

## License

This solver is provided for educational and research purposes. The puzzle itself belongs to Zden.

---

**Good luck solving! The 0.0055 BTC reward awaits whoever cracks this puzzle!**
