#!/usr/bin/env python3
"""Exact fastest solver for the sliding 15-puzzle (program/v1 harness).

Method: A* search guided by additive (disjoint) pattern databases.

Two partitions of the 15 tiles into three groups of five are stored in
table.txt (base64 of an LZMA stream, six tables of 16**5 bytes):

  A: [1 2 3 4 5] [6 7 8 9 10] [11 12 13 14 15]
  C: [1 2 5 6 3] [4 8 7 11 12] [9 10 13 14 15]

For one group, the table entry indexed by the five tile positions
(four bits each) is the fewest moves of that group's tiles that bring
them home, with the blank free to start anywhere (the minimum over
blank positions of the blank-aware pattern database).  Every real
move slides exactly one tile, which belongs to exactly one group of
a partition, so the sum over the three groups never overshoots the
true number of moves: it is an admissible heuristic.

Each stored partition is read two ways.  Besides the board as given,
the board reflected across the main diagonal is read with the same
tables: the reflection fixes the blank's home corner, relabelling
each tile by the tile whose home is the reflected home square turns
the reflected board into an ordinary board with the same optimal
solution length, and its pattern-table sum is therefore also a lower
bound for the original board.  The heuristic is the maximum of the
four readings (A, reflected A, C, reflected C), still admissible.

A* expands states in order of f = g + h (ties broken towards larger
g), keeps the best known g for every state it has generated, and
stops only when the solved board is taken from the priority queue,
so the reported g is proven optimal.  No clock, no randomness, no
cutoff of any kind is used anywhere.
"""

import base64
import heapq
import lzma
import os

# Partitions whose tables are stored, in table.txt order.
PARTITIONS = (
    ((1, 2, 3, 4, 5), (6, 7, 8, 9, 10), (11, 12, 13, 14, 15)),
    ((1, 2, 5, 6, 3), (4, 8, 7, 11, 12), (9, 10, 13, 14, 15)),
)

# Transposed square index: TR[4*r + c] = 4*c + r.
TR = tuple((p % 4) * 4 + p // 4 for p in range(16))
# Tile relabelling for the diagonal reflection: tile t (home t-1)
# becomes the tile whose home is the reflected square.
TM = tuple([0] + [TR[t - 1] + 1 for t in range(1, 16)])

# Neighbours of each square.
NB = (
    (1, 4), (0, 2, 5), (1, 3, 6), (2, 7),
    (0, 5, 8), (1, 4, 6, 9), (2, 5, 7, 10), (3, 6, 11),
    (4, 9, 12), (5, 8, 10, 13), (6, 9, 11, 14), (7, 10, 15),
    (8, 13), (9, 12, 14), (10, 13, 15), (11, 14),
)

GOAL = sum(t << (4 * (t - 1)) for t in range(1, 16))


def load_tables():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "table.txt"), "rb") as fh:
        raw = lzma.decompress(base64.b64decode(fh.read()))
    step = 1 << 20
    return tuple(raw[i * step:(i + 1) * step] for i in range(6))


TABLES = load_tables()

# Flatten the four readings into twelve groups.  Each group is a
# table plus a spec of (original tile, index shift, reflected?) for
# its five tiles.  For a reflected reading of a stored group G, the
# index is built from the transposed positions of the pre-images of
# G's tiles under the relabelling TM.
GROUPS = []
for part_index, partition in enumerate(PARTITIONS):
    for reflected in (False, True):
        for group_index, group in enumerate(partition):
            table = TABLES[part_index * 3 + group_index]
            if reflected:
                spec = tuple(
                    (TM[t], 4 * i, True) for i, t in enumerate(group))
            else:
                spec = tuple(
                    (t, 4 * i, False) for i, t in enumerate(group))
            GROUPS.append((table, spec))
TABLE_OF = tuple(table for table, _ in GROUPS)

# For every blank square, the moves out of it: (target square, its
# nibble shift, per-tile index increments).  Sliding tile t from
# square p into the blank changes exactly one group index in each
# reading (the group holding t, resp. its pre-image); the increment
# list holds (group, index increment, reading) for those groups.
MOVES = []
_tile_groups = [[] for _ in range(16)]
for _gi, (_table, _spec) in enumerate(GROUPS):
    for _t, _shift, _reflected in _spec:
        _tile_groups[_t].append((_gi, _shift, _reflected))
for _blank in range(16):
    _moves = []
    for _p in NB[_blank]:
        _by_tile = [None] * 16
        for _t in range(1, 16):
            _lst = []
            for _gi, _shift, _reflected in _tile_groups[_t]:
                if _reflected:
                    _delta = TR[_blank] - TR[_p]
                else:
                    _delta = _blank - _p
                _lst.append((_gi, _delta << _shift, _gi // 3))
            _by_tile[_t] = tuple(_lst)
        _moves.append((_p, 4 * _p, tuple(_by_tile)))
    MOVES.append(tuple(_moves))
MOVES = tuple(MOVES)


def solve(board):
    """Fewest moves solving one board (list of 16 ints, 0 = blank)."""
    pos = [0] * 16
    for i, t in enumerate(board):
        pos[t] = i
    idx = [0] * 12
    sums = [0] * 4
    for reading in range(4):
        total = 0
        for gi in range(3):
            table, spec = GROUPS[reading * 3 + gi]
            v = 0
            for t, shift, reflected in spec:
                v |= (TR[pos[t]] if reflected else pos[t]) << shift
            idx[reading * 3 + gi] = v
            total += table[v]
        sums[reading] = total
    state = 0
    for i, t in enumerate(board):
        state |= t << (4 * i)
    if state == GOAL:
        return 0
    heap = [(max(sums), 0, state, pos[0], idx, sums)]
    seen = {state: 0}
    seen_get = seen.get
    push = heapq.heappush
    pop = heapq.heappop
    tables = TABLE_OF
    moves = MOVES
    goal = GOAL
    while heap:
        _f, neg_g, state, blank, idx, sums = pop(heap)
        g = -neg_g
        if seen_get(state, 999) < g:
            continue
        if state == goal:
            return g
        ng = g + 1
        blank_shift = 4 * blank
        for p, p_shift, by_tile in moves[blank]:
            t = (state >> p_shift) & 15
            nstate = state ^ (t << p_shift) ^ (t << blank_shift)
            if seen_get(nstate, 999) <= ng:
                continue
            nidx = idx.copy()
            nsums = sums.copy()
            for gi, increment, reading in by_tile[t]:
                old = idx[gi]
                new = old + increment
                nidx[gi] = new
                nsums[reading] += tables[gi][new] - tables[gi][old]
            seen[nstate] = ng
            push(heap, (ng + max(nsums), -ng, nstate, p, nidx, nsums))
    raise ValueError("unsolvable board")


def main():
    names = os.listdir("/input")
    name = names[0]
    with open(os.path.join("/input", name), "rb") as fh:
        numbers = list(map(int, fh.read().split()))
    answers = []
    for start in range(0, len(numbers), 16):
        answers.append(str(solve(numbers[start:start + 16])))
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join("/output", out_name), "w") as fh:
        fh.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
