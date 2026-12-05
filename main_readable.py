# Readable sketch of the engine in main.py (32 dark squares).
DIRS = {1: (-4, -3), 3: (4, 5)}
KING_DIRS = (-5, -4, -3, 4, 5)
VAL = {0: 0, 1: 100, 2: 300, 3: -100, 4: -300}

def color(p):
    return 0 if p in (1, 2) else 1

def dirs(p):
    return KING_DIRS if p in (2, 4) else DIRS[p]

def moves(board, side):
    caps, quiet = [], []
    for i, p in enumerate(board):
        if not p or color(p) != side:
            continue
        for d in dirs(p):
            j = i + d
            if 0 <= j < 32 and not board[j]:
                quiet.append((i, j, None))
            k = i + 2 * d
            if 0 <= j < 32 and 0 <= k < 32:
                q = board[j]
                if q and color(q) != side and not board[k]:
                    caps.append((i, k, j))
    return caps or quiet

def apply(board, move):
    i, j, cap = move
    b = board[:]
    b[j] = b[i]
    b[i] = 0
    if cap is not None:
        b[cap] = 0
    if b[j] == 1 and j < 4:
        b[j] = 2
    if b[j] == 3 and j > 27:
        b[j] = 4
    return b

def evaluate(board):
    return sum(VAL[p] for p in board)

def search(board, side, depth, alpha, beta):
    ms = moves(board, side)
    if depth == 0 or not ms:
        return evaluate(board)
    if side == 0:
        best = -10 ** 9
        for m in ms:
            v = search(apply(board, m), 1, depth - 1, alpha, beta)
            best = max(best, v)
            alpha = max(alpha, best)
            if alpha >= beta:
                break
        return best
    best = 10 ** 9
    for m in ms:
        v = search(apply(board, m), 0, depth - 1, alpha, beta)
        best = min(best, v)
        beta = min(beta, best)
        if alpha >= beta:
            break
    return best

def choose(board, side, depth=6):
    scored = [(search(apply(board, m), 1 - side, depth, -10**9, 10**9), m)
              for m in moves(board, side)]
    return (max if side == 0 else min)(scored)[1]
