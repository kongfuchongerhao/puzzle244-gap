#!/usr/bin/env python3
"""Exact 15-puzzle solver: A* with disjoint pattern-database heuristics.

Reads the single file in /input (1-14 boards, each 4 lines of 4 ints,
0 = blank) and writes the optimal move count of every board, one per
line, to /output/<input-stem>.out.

Heuristic: two tile partitions (A: row bands, C: blocks), each split
into three disjoint 5-tile groups with a precomputed pattern database
in table.txt (base64 LZMA stream, six 16**5-byte tables, A then C).
Each board is read four ways -- A, C, and the diagonal reflection of
each -- and h is the max of the four group sums.  Every reading is
admissible, so A* returns the exact optimum when the goal is popped.

Standard library only; deterministic (no randomness, no clocks).
"""

import base64
import heapq
import lzma
import os
import sys

# Tile partitions: three disjoint 5-tile groups each, covering 1..15.
PART_A = ((1, 2, 3, 4, 5), (6, 7, 8, 9, 10), (11, 12, 13, 14, 15))
PART_C = ((1, 2, 5, 6, 3), (4, 8, 7, 11, 12), (9, 10, 13, 14, 15))
TABLE_SIZE = 16 ** 5          # one byte per 5-tile placement
NUM_TABLES = 6                # A x3 then C x3, in table.txt order
GOAL_PACK = sum(t << (4 * (t - 1)) for t in range(1, 16))

# Diagonal reflection: position p -> TR[p]; tile t -> TM[t] after
# transposing the board and relabelling so the goal stays standard.
TR = tuple((p % 4) * 4 + p // 4 for p in range(16))
TM = (0,) + tuple(TR[t - 1] + 1 for t in range(1, 16))

# MOVES[b]: cells the blank at b can swap with (up/down/left/right).
MOVES = tuple(
    tuple(q for q in (b - 4, b + 4, b - 1, b + 1)
          if 0 <= q < 16 and abs(q % 4 - b % 4) + abs(q // 4 - b // 4) == 1)
    for b in range(16))


def _build_updates():
    """UPDATES[t]: per reading, (group slot 0..11, nibble shift, reflected).

    Moving tile t changes exactly one group index per reading.
    In a reflected reading t drives the digit of group tile TM[t].
    """
    updates = [[] for _ in range(16)]
    for reading, part in enumerate((PART_A, PART_C, PART_A, PART_C)):
        reflected = reading >= 2
        for g, group in enumerate(part):
            for i, tile in enumerate(group):
                mover = TM[tile] if reflected else tile
                updates[mover].append((reading * 3 + g, 4 * i, reflected))
    return tuple(tuple(u) for u in updates)


UPDATES = _build_updates()
# Reading r sums tables (r % 2) * 3 .. +2 over index slots r*3 .. r*3+2.
READING_TABLES = ((0, 1, 2), (3, 4, 5), (0, 1, 2), (3, 4, 5))


def heuristic(tables, idx):
    """Max over the four readings of the three group table values."""
    best = 0
    for r in range(4):
        t0, t1, t2 = READING_TABLES[r]
        s = r * 3
        v = tables[t0][idx[s]] + tables[t1][idx[s + 1]] + tables[t2][idx[s + 2]]
        if v > best:
            best = v
    return best


def load_tables():
    """Decode table.txt into a list of six bytes objects (A then C)."""
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (os.path.join(here, "table.txt"), "table.txt"):
        if os.path.isfile(cand):
            path = cand
            break
    else:
        raise FileNotFoundError("table.txt not found next to main.py or cwd")
    with open(path, "rb") as fh:
        raw = lzma.decompress(base64.b64decode(fh.read()))
    if len(raw) != NUM_TABLES * TABLE_SIZE:
        raise ValueError(
            "table.txt decompressed to %d bytes, expected %d"
            % (len(raw), NUM_TABLES * TABLE_SIZE))
    return [raw[i * TABLE_SIZE:(i + 1) * TABLE_SIZE]
            for i in range(NUM_TABLES)]


def build_indices(pos):
    """The 12 group indices for a board given tile -> position map pos.

    Order: A groups, C groups, reflected A groups, reflected C groups.
    Normal index digit i is pos[tile_i]; the reflected reading uses the
    transposed position of tile TM[tile_i] (see notes.md section 3).
    """
    idx = []
    for part in (PART_A, PART_C):
        for group in part:
            v = 0
            for i, t in enumerate(group):
                v |= pos[t] << (4 * i)
            idx.append(v)
    for part in (PART_A, PART_C):
        for group in part:
            v = 0
            for i, t in enumerate(group):
                v |= TR[pos[TM[t]]] << (4 * i)
            idx.append(v)
    return tuple(idx)


def solvable(cells):
    """Parity test: inversions + blank row from bottom must be odd."""
    tiles = [t for t in cells if t]
    inv = sum(1 for i in range(15) for j in range(i + 1, 15)
              if tiles[i] > tiles[j])
    blank_row_from_bottom = 4 - cells.index(0) // 4
    return (inv + blank_row_from_bottom) % 2 == 1


def solve(tables, cells):
    """Optimal move count for one board (list of 16 ints), -1 if unsolvable."""
    if not solvable(cells):
        return -1
    pos = [0] * 16
    pack = 0
    for p, t in enumerate(cells):
        pos[t] = p
        pack |= t << (4 * p)
    idx = build_indices(pos)
    blank = pos[0]
    open_heap = [(heuristic(tables, idx), 0, pack, blank, idx)]
    best_g = {pack: 0}
    while open_heap:
        _f, neg_g, pack, blank, idx = heapq.heappop(open_heap)
        g = -neg_g
        if g != best_g.get(pack):
            continue                      # stale heap entry
        if pack == GOAL_PACK:
            return g                      # goal popped: g is optimal
        ng = g + 1
        for p in MOVES[blank]:
            t = (pack >> (4 * p)) & 15
            npack = pack - (t << (4 * p)) + (t << (4 * blank))
            if best_g.get(npack, 1 << 30) <= ng:
                continue
            best_g[npack] = ng
            nidx = list(idx)
            for slot, shift, reflected in UPDATES[t]:
                if reflected:
                    delta = TR[blank] - TR[p]
                else:
                    delta = blank - p
                nidx[slot] += delta << shift
            nidx = tuple(nidx)
            heapq.heappush(
                open_heap,
                (ng + heuristic(tables, nidx), -ng, npack, p, nidx))
    return -1                             # unreachable if solvable()


def main(argv=None):
    names = sorted(n for n in os.listdir("/input")
                   if os.path.isfile(os.path.join("/input", n)))
    if len(names) != 1:
        raise SystemExit("expected exactly one file in /input, got %r" % names)
    name = names[0]
    with open(os.path.join("/input", name)) as fh:
        nums = [int(x) for x in fh.read().split()]
    if not nums or len(nums) % 16 or not 1 <= len(nums) // 16 <= 14:
        raise SystemExit("input must hold 1-14 boards of 16 ints, got %d ints"
                         % len(nums))
    boards = [nums[i:i + 16] for i in range(0, len(nums), 16)]
    for cells in boards:
        if sorted(cells) != list(range(16)):
            raise SystemExit("board is not a permutation of 0..15: %r" % cells)
    tables = load_tables()
    answers = [solve(tables, cells) for cells in boards]
    os.makedirs("/output", exist_ok=True)
    stem = os.path.splitext(name)[0]
    with open(os.path.join("/output", stem + ".out"), "w") as fh:
        fh.write("".join("%d\n" % a for a in answers))
    return 0


if __name__ == "__main__":
    sys.exit(main())
