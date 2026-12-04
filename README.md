# Tiny checkers engine

[![make.fun](https://make.fun/badge/tiny-checkers-01-run-20261201.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201)
[![rank](https://make.fun/badge/tiny-checkers-01-run-20261201/keen-falcon-67-8294/tiny-checkers-20261201/rank.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201)
[![reward](https://make.fun/badge/tiny-checkers-01-run-20261201/keen-falcon-67-8294/tiny-checkers-20261201/reward.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201)

A checkers engine in at most 4,096 bytes of Python for make.fun's
"The strongest checkers engine in 4 KB of Python" bounty:
https://make.fun/bounty/tiny-checkers-01-run-20261201

Iterative-deepening alpha-beta search (PVS, transposition table, killers,
history, late-move reduction, capture quiescence) under a fixed node
budget. No clock, no randomness: the same position always gets the same
move. `main.py` is zlib-packed; it unpacks and execs its own source.
