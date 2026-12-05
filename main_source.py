# Tiny checkers engine: iterative-deepening alpha-beta (PVS, transposition
# table, killers, history, late-move reduction, capture quiescence) under a
# fixed node budget. No clock, no randomness: same position, same move.
import json, os, sys, urllib.request
ENV = os.environ["MAKEFUN_ENV_URL"]
NAME = ["abcdefgh"[(i % 4) * 2 + (i // 4) % 2] + str(i // 4 + 1) for i in range(32)]
def sq(r, f):
    return r * 4 + f // 2 if 0 <= r < 8 and 0 <= f < 8 and (r + f) % 2 == 0 else -1
NEI = []
for i in range(32):
    r, f = i // 4, (i % 4) * 2 + (i // 4) % 2
    NEI.append([(sq(r + dr, f + df), sq(r + 2 * dr, f + 2 * df), dr)
                for dr, df in ((1, -1), (1, 1), (-1, -1), (-1, 1)) if sq(r + dr, f + df) >= 0])
STEPS = [[() for _ in range(32)] for _ in range(5)]
CAPS = [[() for _ in range(32)] for _ in range(5)]
for i in range(32):
    for p in (-2, -1, 1, 2):
        d = [(s, j) for s, j, dr in NEI[i] if p in (2, -2) or dr == (1 if p > 0 else -1)]
        STEPS[p + 2][i] = tuple(s for s, j in d)
        CAPS[p + 2][i] = tuple((s, j) for s, j in d if j >= 0)
ADV = [0, 3, 6, 10, 16, 26, 42, 0]
def pst_man(i):
    r, f = i // 4, (i % 4) * 2 + (i // 4) % 2
    return ADV[r] + (4 if 2 <= f <= 5 else 0) - (2 if f in (0, 7) else 0) + (7 if r == 0 else 0)
def pst_king(i):
    r, f = i // 4, (i % 4) * 2 + (i // 4) % 2
    return 10 - (abs(2 * r - 7) + abs(2 * f - 7)) // 2
MIR = [sq(7 - i // 4, 7 - ((i % 4) * 2 + (i // 4) % 2)) for i in range(32)]
VAL = [[0] * 32 for _ in range(5)]
for i in range(32):
    VAL[3][i] = 100 + pst_man(i)
    VAL[4][i] = 285 + pst_king(i)
    VAL[1][i] = -(100 + pst_man(MIR[i]))
    VAL[0][i] = -(285 + pst_king(MIR[i]))
def gen_caps(b, side):
    out, far = [], 7 if side > 0 else 0
    def dfs(i, piece, path, caps, victim):
        ext = False
        for step, jump in CAPS[piece + 2][i]:
            v = b[step]
            if v == 0 or (v > 0) == (piece > 0) or b[jump] != 0:
                continue
            ext = True
            crown = piece in (1, -1) and jump // 4 == far
            b[i] = b[step] = 0; b[jump] = piece
            nv = victim + (1 if v in (1, -1) else 3)
            if crown:
                out.append((path + (jump,), caps + (step,), True, nv))
            else:
                dfs(jump, piece, path + (jump,), caps + (step,), nv)
            b[i] = piece; b[step] = v; b[jump] = 0
        if not ext and caps:
            out.append((path, caps, False, victim))
    for i in range(32):
        p = b[i]
        if p and (p > 0) == (side > 0):
            for step, jump in CAPS[p + 2][i]:
                v = b[step]
                if v and (v > 0) != (side > 0) and b[jump] == 0:
                    dfs(i, p, (i,), (), 0); break
    return out
def gen_moves(b, side):
    caps = gen_caps(b, side)
    if caps:
        return caps
    out, far = [], 7 if side > 0 else 0
    for i in range(32):
        p = b[i]
        if p and (p > 0) == (side > 0):
            for step in STEPS[p + 2][i]:
                if b[step] == 0:
                    out.append(((i, step), (), p in (1, -1) and step // 4 == far, 0))
    return out
def has_step(b, side):
    for i in range(32):
        p = b[i]
        if p and (p > 0) == (side > 0):
            for step in STEPS[p + 2][i]:
                if b[step] == 0:
                    return True
    return False
def apply(b, m):
    nb = b[:]; p = nb[m[0][0]]; nb[m[0][0]] = 0
    for c in m[1]:
        nb[c] = 0
    nb[m[0][-1]] = (2 if p > 0 else -2) if m[2] else p
    return nb
def evaluate(b, side, nocap):
    s = pieces = mat = 0
    for i in range(32):
        p = b[i]
        if p:
            pieces += 1; s += VAL[p + 2][i]
            mat += (100 if p in (1, -1) else 285) * (1 if p > 0 else -1)
            mob = 0
            for step in STEPS[p + 2][i]:
                if b[step] == 0:
                    mob += 1
            s += mob * 2 * (1 if p > 0 else -1)
    if pieces <= 14:
        s += mat // (pieces + 4)
    if nocap >= 16 and abs(s) > 40:
        s -= (1 if s > 0 else -1) * min(abs(s), (nocap - 15) * 3)
    return s * side
class Abort(Exception):
    pass
TT, KILL, HIST, NODES, BUDGET = {}, {}, {}, [0], [22000]
def qsearch(b, side, nocap, alpha, beta, ply):
    NODES[0] += 1
    if NODES[0] > BUDGET[0]:
        raise Abort
    if nocap >= 40:
        return 0
    caps = gen_caps(b, side)
    if not caps:
        return evaluate(b, side, nocap) if has_step(b, side) else -100000 + ply
    if ply > 40:
        return evaluate(b, side, nocap)
    caps.sort(key=lambda m: -m[3])
    best = -10 ** 9
    for m in caps:
        v = -qsearch(apply(b, m), -side, 0, -beta, -alpha, ply + 1)
        best = max(best, v); alpha = max(alpha, v)
        if alpha >= beta:
            break
    return best
def search(b, side, nocap, depth, alpha, beta, ply):
    if depth <= 0:
        return qsearch(b, side, nocap, alpha, beta, ply)
    NODES[0] += 1
    if NODES[0] > BUDGET[0]:
        raise Abort
    if nocap >= 40:
        return 0
    key = (tuple(b), side, nocap)
    ent, tt_move = TT.get(key), None
    if ent:
        ed, ev, ef, tt_move = ent
        if ed >= depth and ply > 0:
            if ef == 0:
                return ev
            if ef == 1:
                alpha = max(alpha, ev)
            else:
                beta = min(beta, ev)
            if alpha >= beta:
                return ev
    moves = gen_moves(b, side)
    if not moves:
        return -100000 + ply
    killers = KILL.get(ply, ())
    def order(m):
        sc = m[3] * 1000 + (500 if m[2] else 0) + HIST.get((side, m[0]), 0)
        if m[0] == tt_move:
            sc += 10 ** 7
        elif m[0] in killers:
            sc += 10 ** 5
        return -sc
    moves.sort(key=order)
    best, best_move, a0 = -10 ** 9, moves[0][0], alpha
    for idx, m in enumerate(moves):
        nb, nn, ext = apply(b, m), 0 if m[1] else nocap + 1, 1 if m[2] else 0
        if idx == 0:
            v = -search(nb, -side, nn, depth - 1 + ext, -beta, -alpha, ply + 1)
        else:
            red = 1 if depth >= 3 and idx >= 3 and not m[1] and not m[2] else 0
            v = -search(nb, -side, nn, depth - 1 - red + ext, -alpha - 1, -alpha, ply + 1)
            if alpha < v < beta:
                v = -search(nb, -side, nn, depth - 1 + ext, -beta, -alpha, ply + 1)
        if v > best:
            best, best_move = v, m[0]
        alpha = max(alpha, v)
        if alpha >= beta:
            if not m[1]:
                k = KILL.setdefault(ply, [])
                if m[0] not in k:
                    k.insert(0, m[0]); del k[2:]
                HIST[(side, m[0])] = HIST.get((side, m[0]), 0) + depth * depth
            break
    TT[key] = (depth, best, 2 if best <= a0 else 1 if best >= beta else 0, best_move)
    return best
def choose(b, side, nocap):
    moves = gen_moves(b, side)
    if len(moves) == 1:
        return moves[0]
    pieces = sum(1 for p in b if p)
    BUDGET[0] = 20000 if pieces <= 6 else 18000 if pieces <= 10 else 16000 if pieces <= 14 else 13000
    NODES[0] = 0
    best_move, best_val = moves[0], -10 ** 9
    for depth in range(1, 25):
        try:
            alpha, cur_best, cur_val = -10 ** 9, None, -10 ** 9
            ordered = sorted(moves, key=lambda m: 0 if m[0] != best_move[0] else -1)
            for idx, m in enumerate(ordered):
                nb, nn = apply(b, m), 0 if m[1] else nocap + 1
                if idx == 0:
                    v = -search(nb, -side, nn, depth - 1, -10 ** 9, -alpha, 1)
                else:
                    v = -search(nb, -side, nn, depth - 1, -alpha - 1, -alpha, 1)
                    if alpha < v:
                        v = -search(nb, -side, nn, depth - 1, -10 ** 9, -alpha, 1)
                if v > cur_val:
                    cur_val, cur_best = v, m
                alpha = max(alpha, v)
            best_move, best_val = cur_best, cur_val
            if abs(best_val) > 90000:
                break
        except Abort:
            break
    return best_move
def post(path, body):
    req = urllib.request.Request(ENV + path, data=json.dumps(body).encode(),
                                 headers={"content-type": "application/json"})
    with urllib.request.urlopen(req) as res:
        return json.load(res)
MP = {".": 0, "b": 1, "B": 2, "w": -1, "W": -2}
game_no = None
while True:
    g = post("/game", {})
    if g["status"] == "done":
        break
    if g["game"] != game_no:
        game_no = g["game"]; TT.clear(); KILL.clear(); HIST.clear()
    while g["status"] == "your_move":
        parts = g["position"].split()
        b = [MP[c] for c in parts[0]]
        side = 1 if parts[1] == "b" else -1
        m = choose(b, side, int(parts[2]))
        mv = "".join(NAME[i] for i in m[0])
        if mv not in g["legal_moves"]:
            mv = g["legal_moves"][0]
        g = post("/move", {"game": g["game"], "move": mv})
    print(f"game {g['game']}: {g['outcome']} by {g['reason']}", file=sys.stderr)
print(f"done: {g.get('wins')} won, {g.get('draws')} drawn, {g.get('losses')} lost", file=sys.stderr)
