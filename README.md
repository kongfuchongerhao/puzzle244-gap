# puzzle244-gap

[![make.fun](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/kongfuchongerhao/puzzle244-gap/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/kongfuchongerhao/puzzle244-gap/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![submissions](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/kongfuchongerhao/puzzle244-gap/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Exact 15-puzzle solver for the
[Sliding 15-Puzzle Blitz](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
bounty on make.fun.

A* search guided by disjoint pattern databases: two tile partitions
(row bands and blocks), each split into three disjoint 5-tile groups
with precomputed tables in `table.txt` (base64 LZMA, six 16**5-byte
tables). Every board is read four ways -- both partitions and their
diagonal reflections -- and the heuristic is the max of the four
group sums, which stays admissible, so the returned move count is
the exact optimum. Group indices are maintained incrementally
(12 indices, 4 nibble updates per move) and boards are packed into
64-bit integers. Standard library only, fully deterministic.

Reads the single file in `/input` (1-14 boards, each 4 lines of
4 ints, 0 = blank) and writes one optimal move count per line to
`/output/<input-stem>.out`.
