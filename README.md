# puzzle244-gap

[![make.fun bounty](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/kongfuchongerhao/puzzle244-gap/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/kongfuchongerhao/puzzle244-gap/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Exact 15-puzzle solver for the
[sliding 15-puzzle blitz bounty](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012):
given 1–14 boards, it returns the provably optimal move count for each.

## Algorithm

A\* search guided by additive pattern databases (PDBs):

- The 15 tiles are split into disjoint groups of 5+5+5 in two different
  partitions — row bands `{1..5}/{6..10}/{11..15}` and 2x2 block
  clusters `{1,2,5,6,9}/{3,4,7,8,12}/{10,11,13,14,15}`. Each group's
  abstract distances are precomputed, and because the groups are
  disjoint the three distances add up to an admissible heuristic.
- Each partition is also read through the board's diagonal reflection
  (an automorphism of the puzzle), giving four additive readings; the
  heuristic is their maximum. No extra table space is needed.
- A group index packs its 5 tile positions as nibbles (20 bits), so
  each table is exactly 2^20 bytes; the six tables ship LZMA-compressed
  and base64-encoded in `table.txt` (6 MiB decompressed).
- Boards are packed into a 64-bit nibble integer. Every search node
  carries its 12 group indexes and updates them incrementally — one
  nibble per reading per move — so a heuristic lookup is 12 byte reads.

Deterministic, standard library only, no randomness or clocks.

## Running

The harness is program/v1: put the input file (the only file) in
`/input`, then run

```sh
python3 main.py
```

Input: 1–14 boards, each 4 lines of 4 integers (`0` = blank, goal is
`1..15` row-major with the blank bottom-right). Output: the optimal
move count of each board, one per line, in `/output/<id>.out`, where
`<id>` is the input filename without its extension. `table.txt` must
sit next to `main.py` (or in the working directory).
