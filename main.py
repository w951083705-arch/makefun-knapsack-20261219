import sys
from bisect import bisect_right
from os import environ, listdir, makedirs


def _frontier(part, cap):
    """Pareto frontier of subset (weight, value) pairs, grown item by item."""
    front = [(0, 0)]
    for w, v in part:
        cand = [(x + w, y + v) for x, y in front if x + w <= cap]
        merged = []
        i = j = 0
        best = -1
        nf = len(front)
        nc = len(cand)
        while i < nf or j < nc:
            if j == nc or (i < nf and front[i][0] <= cand[j][0]):
                p = front[i]
                i += 1
            else:
                p = cand[j]
                j += 1
            if p[1] > best:
                merged.append(p)
                best = p[1]
        front = merged
    return front


def mitm(items, cap):
    """Meet in the middle on Pareto frontiers of each half."""
    h = len(items) // 2
    left = _frontier(items[:h], cap)
    right = _frontier(items[h:], cap)
    fw = [w for w, v in right]
    fv = [v for w, v in right]
    ans = 0
    br = bisect_right
    for w, v in left:
        cand = v + fv[br(fw, cap - w) - 1]
        if cand > ans:
            ans = cand
    return ans


def subset_sum(items, cap):
    """v == w for every item: maximise subset weight <= cap, weights only."""
    h = len(items) // 2
    lw = [0]
    for w, v in items[:h]:
        lw += [x + w for x in lw if x + w <= cap]
    rw = [0]
    for w, v in items[h:]:
        rw += [x + w for x in rw if x + w <= cap]
    rw.sort()
    ans = 0
    br = bisect_right
    for w in lw:
        cand = w + rw[br(rw, cap - w) - 1]
        if cand > ans:
            ans = cand
    return ans


def small_bonus(items, cap, dmin):
    """v - w in [dmin, dmin+127): encode (weight, count, bonus) in one int.
    Objective = sum(w) + count*dmin + sum(bonus)."""
    h = len(items) // 2

    def enum(part):
        keys = [0]
        for w, v in part:
            delta = (w << 13) | (1 << 7) | (v - w - dmin)
            keys += [x + delta for x in keys if (x >> 13) + w <= cap]
        return keys

    left = enum(items[:h])
    right = enum(items[h:])
    right.sort()
    rw = []
    pref = []
    best = -1
    for k in right:
        w = k >> 13
        total = w + ((k >> 7) & 63) * dmin + (k & 127)
        if total > best:
            best = total
        rw.append(w)
        pref.append(best)
    ans = 0
    br = bisect_right
    for k in left:
        w = k >> 13
        cand = w + ((k >> 7) & 63) * dmin + (k & 127) + pref[br(rw, cap - w) - 1]
        if cand > ans:
            ans = cand
    return ans


def branch_bound(items, cap, node_cap):
    """DFS branch and bound, items sorted by value/weight desc.
    Returns None if node_cap exceeded (caller falls back to mitm)."""
    n = len(items)
    ws = [w for w, v in items]
    vs = [v for w, v in items]
    pw = [0] * (n + 1)
    pv = [0] * (n + 1)
    for i in range(n):
        pw[i + 1] = pw[i] + ws[i]
        pv[i + 1] = pv[i] + vs[i]
    best = 0
    room = cap
    for i in range(n):
        if ws[i] <= room:
            room -= ws[i]
            best += vs[i]
    nodes = 0
    stack = [(0, 0, 0)]
    br = bisect_right
    while stack:
        i, cw, cv = stack.pop()
        nodes += 1
        if nodes > node_cap:
            return None
        if cv > best:
            best = cv
        if i == n:
            continue
        room = cap - cw
        j = br(pw, pw[i] + room, i, n + 1) - 1
        bound = cv + (pv[j] - pv[i])
        if j < n:
            rem = room - (pw[j] - pw[i])
            if (bound - best) * ws[j] + rem * vs[j] <= 0:
                continue
        elif bound <= best:
            continue
        stack.append((i + 1, cw, cv))
        if cw + ws[i] <= cap:
            stack.append((i + 1, cw + ws[i], cv + vs[i]))
    return best


def solve_instance(items, cap):
    items = [(w, v) for w, v in items if w <= cap]
    if not items:
        return 0
    total_w = 0
    total_v = 0
    dmin = None
    dmax = None
    for w, v in items:
        total_w += w
        total_v += v
        d = v - w
        if dmin is None or d < dmin:
            dmin = d
        if dmax is None or d > dmax:
            dmax = d
    if total_w <= cap:
        return total_v
    if len(items) == 1:
        return items[0][1]
    if dmin == 0 and dmax == 0:
        return subset_sum(items, cap)
    if 0 < dmax - dmin < 128 and dmin >= 0:
        return small_bonus(items, cap, dmin)
    # sort by ratio desc; float order verified exactly (LP bound needs it)
    items.sort(key=lambda t: t[1] / t[0], reverse=True)
    ok = True
    for i in range(len(items) - 1):
        w1, v1 = items[i]
        w2, v2 = items[i + 1]
        if v1 * w2 < v2 * w1:
            ok = False
            break
    if not ok:
        for i in range(1, len(items)):
            cur = items[i]
            j = i - 1
            while j >= 0 and items[j][1] * cur[0] < cur[1] * items[j][0]:
                items[j + 1] = items[j]
                j -= 1
            items[j + 1] = cur
    # ratios nearly equal -> B&B degenerates, go straight to mitm
    w_hi, v_hi = items[0]
    w_lo, v_lo = items[-1]
    if v_hi * w_lo * 20 <= v_lo * w_hi * 21:
        return mitm(items, cap)
    ans = branch_bound(items, cap, 2500)
    if ans is None:
        return mitm(items, cap)
    return ans


def main():
    try:
        input_dir = environ.get("MAKEFUN_INPUT_DIR", "/input")
        names = [n for n in listdir(input_dir) if n.endswith(".in")]
    except OSError:
        names = []
    if names:
        with open(input_dir + "/" + names[0], "rb") as f:
            data = f.read()
    else:
        data = sys.stdin.buffer.read()
    nums = list(map(int, data.split()))
    if not nums:
        return
    t = nums[0]
    pos = 1
    out = []
    for _ in range(t):
        n = nums[pos]
        cap = nums[pos + 1]
        pos += 2
        items = []
        for _ in range(n):
            items.append((nums[pos], nums[pos + 1]))
            pos += 2
        out.append(str(solve_instance(items, cap)))
    text = "\n".join(out) + "\n"
    if names:
        out_name = names[0][:-3] + ".out" if names[0].endswith(".in") else names[0] + ".out"
        output_dir = environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        makedirs(output_dir, exist_ok=True)
        with open(output_dir + "/" + out_name, "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
