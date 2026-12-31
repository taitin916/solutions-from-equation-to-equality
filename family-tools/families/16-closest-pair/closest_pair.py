#!/usr/bin/env python3
"""Closest-pair family — one exact tool, standard library only.

The instance announces its door: duplicates, 1-D, 2-D Euclidean,
Lp metric, d-dimensional, grouped (bichromatic), weighted, toroidal,
spherical, Hamming.  `classify()` names the door, `solve()` routes to
it, and every 2-D Euclidean answer carries a certificate that
`verify_certificate()` audits by an independent grid sweep without
trusting the solver.

Unasked cells are first-class doors too: k closest pairs, all pairs
within a threshold, all nearest neighbours, diameter / farthest pair,
dynamic insertions, exact tie counting.

Exactness: Euclidean doors compare squared distances, so integer
inputs stay in exact integer arithmetic.  No approximation anywhere;
where exactness gets expensive (high dimension, Hamming) the tool
says so in its counters instead of silently approximating.
"""

import heapq
import json
import math
import sys

INF = float("inf")


# ---------------------------------------------------------------- distances

def dist_pow(a, b, p=2):
    """|a-b|^p for finite p (p=2: squared Euclidean); p=inf: Chebyshev."""
    if p == 2:
        return sum((x - y) * (x - y) for x, y in zip(a, b))
    if p == 1:
        return sum(abs(x - y) for x, y in zip(a, b))
    if p == INF:
        return max((abs(x - y) for x, y in zip(a, b)), default=0)
    return sum(abs(x - y) ** p for x, y in zip(a, b))


def dist(a, b, p=2):
    if p == INF:
        return dist_pow(a, b, p)
    return dist_pow(a, b, p) ** (1.0 / p)


def _key_to_dist(key, p, weighted):
    """Objective key -> plain distance (weighted keys already are)."""
    if weighted or p == INF:
        return key
    return key ** (1.0 / p)


# ---------------------------------------------------------------- brute door

def brute(points, p=2, groups=None, weights=None):
    """All-pairs reference door; also the router's small-n door."""
    n = len(points)
    best, pair, evals = INF, None, 0
    for i in range(n):
        for j in range(i + 1, n):
            if groups is not None and groups[i] == groups[j]:
                continue
            evals += 1
            if weights is not None:
                key = dist(points[i], points[j], p) + weights[i] + weights[j]
            else:
                key = dist_pow(points[i], points[j], p)
            if key < best:
                best, pair = key, (i, j)
    return {"pair": pair, "key": best, "evals": evals, "method": "brute"}


# ---------------------------------------------------------------- 1-D door

def closest_1d(points):
    """Sorted-adjacent door: in 1-D the closest pair is adjacent sorted."""
    order = sorted(range(len(points)), key=lambda i: points[i][0])
    best, pair, evals = INF, None, 0
    for a, b in zip(order, order[1:]):
        evals += 1
        d2 = (points[a][0] - points[b][0]) ** 2
        if d2 < best:
            best, pair = d2, (min(a, b), max(a, b))
    return {"pair": pair, "key": best, "evals": evals, "method": "1d-adjacent"}


# ------------------------------------------------------- 2-D divide & conquer

def closest_2d_dc(points):
    """Classic O(n log n) divide and conquer, squared distances exact."""
    pts = [(pt[0], pt[1], i) for i, pt in enumerate(points)]
    pts.sort()
    evals = [0]

    def rec(px):
        n = len(px)
        if n <= 3:
            best, pair = INF, None
            for a in range(n):
                for b in range(a + 1, n):
                    evals[0] += 1
                    d2 = (px[a][0] - px[b][0]) ** 2 + (px[a][1] - px[b][1]) ** 2
                    if d2 < best:
                        best, pair = d2, (px[a][2], px[b][2])
            return best, pair, sorted(px, key=lambda t: t[1])
        mid = n // 2
        midx = px[mid][0]
        bl, pl, yl = rec(px[:mid])
        br, pr, yr = rec(px[mid:])
        best, pair = (bl, pl) if bl <= br else (br, pr)
        # merge the y-orders
        py, a, b = [], 0, 0
        while a < len(yl) and b < len(yr):
            if yl[a][1] <= yr[b][1]:
                py.append(yl[a]); a += 1
            else:
                py.append(yr[b]); b += 1
        py.extend(yl[a:]); py.extend(yr[b:])
        if best == 0:
            return best, pair, py
        strip = [t for t in py if (t[0] - midx) ** 2 < best]
        for a in range(len(strip)):
            for b in range(a + 1, len(strip)):
                dy = strip[b][1] - strip[a][1]
                if dy * dy >= best:
                    break
                evals[0] += 1
                d2 = (strip[a][0] - strip[b][0]) ** 2 + dy * dy
                if d2 < best:
                    best, pair = d2, (strip[a][2], strip[b][2])
                    if best == 0:
                        return best, pair, py
        return best, pair, py

    best, pair, _ = rec(pts)
    if pair is not None:
        pair = (min(pair), max(pair))
    return {"pair": pair, "key": best, "evals": evals[0],
            "method": "2d-divide-conquer"}


# ------------------------------------------------------------- dual kd-tree
# One engine for d-dimensional, Lp, grouped and weighted doors, and for
# k-closest / threshold / farthest enumeration.  Node pairs are
# disjoint-or-identical, so the pair space partitions exactly once.

class _Node:
    __slots__ = ("idx", "lo", "hi", "left", "right", "min_w", "min2_w",
                 "groups")

    def __init__(self, idx, lo, hi, left, right, min_w, min2_w, groups):
        self.idx, self.lo, self.hi = idx, lo, hi
        self.left, self.right = left, right
        self.min_w, self.min2_w, self.groups = min_w, min2_w, groups

    @property
    def leaf(self):
        return self.left is None


def _build(points, idx, weights, groups, leaf_size=8):
    dim = len(points[0])
    lo = tuple(min(points[i][d] for i in idx) for d in range(dim))
    hi = tuple(max(points[i][d] for i in idx) for d in range(dim))
    if weights is not None:
        ws = sorted(weights[i] for i in idx)
        min_w = ws[0]
        min2_w = ws[0] + ws[1] if len(ws) > 1 else INF
    else:
        min_w = min2_w = 0
    gset = frozenset(groups[i] for i in idx) if groups is not None else None
    if len(idx) <= leaf_size:
        return _Node(idx, lo, hi, None, None, min_w, min2_w, gset)
    spread = [hi[d] - lo[d] for d in range(dim)]
    axis = max(range(dim), key=lambda d: spread[d])
    idx = sorted(idx, key=lambda i: points[i][axis])
    mid = len(idx) // 2
    left = _build(points, idx[:mid], weights, groups, leaf_size)
    right = _build(points, idx[mid:], weights, groups, leaf_size)
    return _Node(idx, lo, hi, left, right, min_w, min2_w, gset)


def _bbox_lb_pow(a, b, p):
    """Lower bound on dist_pow between any point of a and any of b."""
    if a is b:
        return 0
    total = 0
    for d in range(len(a.lo)):
        gap = max(a.lo[d] - b.hi[d], b.lo[d] - a.hi[d], 0)
        if p == 2:
            total += gap * gap
        elif p == 1 or p == INF:
            total = max(total, gap) if p == INF else total + gap
        else:
            total += gap ** p
    return total


def _bbox_ub_pow(a, b, p):
    """Upper bound on dist_pow between any point of a and any of b."""
    total = 0
    for d in range(len(a.lo)):
        gap = max(abs(a.lo[d] - b.hi[d]), abs(a.hi[d] - b.lo[d]))
        if p == 2:
            total += gap * gap
        elif p == 1:
            total += gap
        elif p == INF:
            total = max(total, gap)
        else:
            total += gap ** p
    return total


def _pair_key(points, i, j, p, weights):
    if weights is not None:
        return dist(points[i], points[j], p) + weights[i] + weights[j]
    return dist_pow(points[i], points[j], p)


def _node_lb(a, b, p, weights):
    lb = _bbox_lb_pow(a, b, p)
    if weights is None:
        return lb
    d = lb if p == INF else lb ** (1.0 / p)
    if a is b:
        return d + a.min2_w
    return d + a.min_w + b.min_w


def _group_dead(a, b, groups):
    """True when no different-group pair can come from (a, b)."""
    if groups is None:
        return False
    return len(a.groups | b.groups) < 2


def _expand(a, b):
    """Split a node pair into a partition of its pair space."""
    if a is b:
        return [(a.left, a.left), (a.right, a.right), (a.left, a.right)]
    if a.leaf or (not b.leaf and len(b.idx) > len(a.idx)):
        return [(a, b.left), (a, b.right)]
    return [(a.left, b), (a.right, b)]


def _leaf_pairs(a, b):
    if a is b:
        idx = a.idx
        for x in range(len(idx)):
            for y in range(x + 1, len(idx)):
                yield idx[x], idx[y]
    else:
        for i in a.idx:
            for j in b.idx:
                yield i, j


def dual_closest(points, p=2, groups=None, weights=None):
    root = _build(points, list(range(len(points))), weights, groups)
    heap = [(_node_lb(root, root, p, weights), 0, root, root)]
    counter, best, pair, evals, visits = 1, INF, None, 0, 0
    while heap:
        lb, _, a, b = heapq.heappop(heap)
        if lb >= best:
            break
        visits += 1
        if _group_dead(a, b, groups):
            continue
        if a.leaf and b.leaf:
            for i, j in _leaf_pairs(a, b):
                if groups is not None and groups[i] == groups[j]:
                    continue
                evals += 1
                key = _pair_key(points, i, j, p, weights)
                if key < best:
                    best, pair = key, (min(i, j), max(i, j))
        else:
            for x, y in _expand(a, b):
                if _group_dead(x, y, groups):
                    continue
                heapq.heappush(heap, (_node_lb(x, y, p, weights),
                                       counter, x, y))
                counter += 1
    return {"pair": pair, "key": best, "evals": evals, "node_visits": visits,
            "method": "dual-kd-tree"}


def k_closest(points, k, p=2, groups=None, weights=None):
    """The k closest pairs, in nondecreasing objective order, exactly."""
    root = _build(points, list(range(len(points))), weights, groups)
    # heap entries: (bound, counter, kind, payload); kind 0=node pair,
    # kind 1=concrete pair with exact key.  Best-first expansion makes
    # concrete pairs pop in order.
    heap = [(_node_lb(root, root, p, weights), 0, 0, (root, root))]
    counter, out, evals = 1, [], 0
    while heap and len(out) < k:
        bound, _, kind, payload = heapq.heappop(heap)
        if kind == 1:
            i, j = payload
            out.append({"pair": (min(i, j), max(i, j)), "key": bound,
                        "distance": _key_to_dist(bound, p, weights is not None)})
            continue
        a, b = payload
        if _group_dead(a, b, groups):
            continue
        if a.leaf and b.leaf:
            for i, j in _leaf_pairs(a, b):
                if groups is not None and groups[i] == groups[j]:
                    continue
                evals += 1
                heapq.heappush(heap, (_pair_key(points, i, j, p, weights),
                                       counter, 1, (i, j)))
                counter += 1
        else:
            for x, y in _expand(a, b):
                if _group_dead(x, y, groups):
                    continue
                heapq.heappush(heap, (_node_lb(x, y, p, weights),
                                       counter, 0, (x, y)))
                counter += 1
    return {"pairs": out, "evals": evals, "method": "dual-kd-tree-k"}


def pairs_within(points, r, p=2, groups=None, weights=None):
    """All pairs whose objective is at most r (distance, or weighted
    objective when weights are given).  Output-sensitive by design."""
    if weights is not None or p == INF:
        limit = r
    else:
        limit = r ** p
    # Pruning bound carries a relative epsilon so a pair sitting
    # exactly on the threshold (r = sqrt(key) in floating point) is
    # never pruned; the leaf test itself compares in distance space.
    prune_limit = limit * (1 + 1e-12) + 1e-15
    root = _build(points, list(range(len(points))), weights, groups)
    stack, out, evals = [(root, root)], [], 0
    while stack:
        a, b = stack.pop()
        if _group_dead(a, b, groups):
            continue
        if _node_lb(a, b, p, weights) > prune_limit:
            continue
        if a.leaf and b.leaf:
            for i, j in _leaf_pairs(a, b):
                if groups is not None and groups[i] == groups[j]:
                    continue
                evals += 1
                key = _pair_key(points, i, j, p, weights)
                if _key_to_dist(key, p, weights is not None) <= r:
                    out.append({"pair": (min(i, j), max(i, j)), "key": key,
                                "distance": _key_to_dist(
                                    key, p, weights is not None)})
        else:
            stack.extend(_expand(a, b))
    out.sort(key=lambda e: (e["key"], e["pair"]))
    return {"pairs": out, "count": len(out), "evals": evals,
            "method": "dual-kd-tree-threshold"}


def dual_farthest(points, p=2):
    """Diameter door for general dimension / metric (branch and bound)."""
    root = _build(points, list(range(len(points))), None, None)
    heap = [(-_bbox_ub_pow(root, root, p), 0, root, root)]
    counter, best, pair, evals = 1, -1, None, 0
    while heap:
        neg_ub, _, a, b = heapq.heappop(heap)
        if -neg_ub <= best:
            break
        if a.leaf and b.leaf:
            for i, j in _leaf_pairs(a, b):
                evals += 1
                key = dist_pow(points[i], points[j], p)
                if key > best:
                    best, pair = key, (min(i, j), max(i, j))
        else:
            for x, y in _expand(a, b):
                heapq.heappush(heap, (-_bbox_ub_pow(x, y, p), counter, x, y))
                counter += 1
    return {"pair": pair, "key": best, "evals": evals,
            "method": "dual-kd-tree-farthest"}


# ------------------------------------------------------- all nearest / query

def _nn_search(points, node, query, exclude, p, best, evals):
    # lower bound from query to node bbox, in dist_pow units
    lb = 0
    for d in range(len(query)):
        gap = max(node.lo[d] - query[d], query[d] - node.hi[d], 0)
        if p == 2:
            lb += gap * gap
        elif p == 1:
            lb += gap
        elif p == INF:
            lb = max(lb, gap)
        else:
            lb += gap ** p
    if lb >= best[0]:
        return
    if node.leaf:
        for i in node.idx:
            if i == exclude:
                continue
            evals[0] += 1
            key = dist_pow(points[i], query, p)
            if key < best[0]:
                best[0], best[1] = key, i
        return
    # nearer child first
    def child_lb(child):
        s = 0
        for d in range(len(query)):
            gap = max(child.lo[d] - query[d], query[d] - child.hi[d], 0)
            s += gap * gap if p == 2 else gap
        return s
    kids = sorted((node.left, node.right), key=child_lb)
    for kid in kids:
        _nn_search(points, kid, query, exclude, p, best, evals)


def nearest_neighbor(points, query, p=2, exclude=None):
    root = _build(points, list(range(len(points))), None, None)
    best, evals = [INF, None], [0]
    _nn_search(points, root, query, exclude, p, best, evals)
    return {"index": best[1], "key": best[0],
            "distance": _key_to_dist(best[0], p, False), "evals": evals[0]}


def all_nearest(points, p=2):
    root = _build(points, list(range(len(points))), None, None)
    out, evals = [], [0]
    for i, pt in enumerate(points):
        best = [INF, None]
        _nn_search(points, root, pt, i, p, best, evals)
        out.append({"index": i, "nearest": best[1], "key": best[0],
                    "distance": _key_to_dist(best[0], p, False)})
    return {"neighbors": out, "evals": evals[0], "method": "kd-all-nearest"}


# ------------------------------------------------------------- diameter 2-D

def convex_hull(points):
    """Monotone chain; returns hull vertex indices, CCW, no repeat."""
    idx = sorted(range(len(points)), key=lambda i: (points[i][0], points[i][1]))
    # drop exact duplicates, keep first index
    uniq = []
    for i in idx:
        if uniq and points[uniq[-1]] == points[i]:
            continue
        uniq.append(i)
    if len(uniq) <= 1:
        return uniq

    def cross(o, a, b):
        return ((points[a][0] - points[o][0]) * (points[b][1] - points[o][1])
                - (points[a][1] - points[o][1]) * (points[b][0] - points[o][0]))

    lower = []
    for i in uniq:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], i) <= 0:
            lower.pop()
        lower.append(i)
    upper = []
    for i in reversed(uniq):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], i) <= 0:
            upper.pop()
        upper.append(i)
    return lower[:-1] + upper[:-1]


def diameter_2d(points):
    """Farthest pair by hull + rotating calipers; candidates counted."""
    hull = convex_hull(points)
    h = len(hull)
    if h < 2:
        return {"pair": None, "key": 0, "hull_size": h, "candidates": 0,
                "method": "hull-rotating-calipers"}
    hp = [points[i] for i in hull]
    best, pair, candidates = -1, None, 0

    def consider(a, b):
        nonlocal best, pair, candidates
        candidates += 1
        d2 = (hp[a][0] - hp[b][0]) ** 2 + (hp[a][1] - hp[b][1]) ** 2
        if d2 > best:
            best, pair = d2, (min(hull[a], hull[b]), max(hull[a], hull[b]))

    if h == 2:
        consider(0, 1)
    else:
        j = 1
        for i in range(h):
            ni = (i + 1) % h
            ex, ey = hp[ni][0] - hp[i][0], hp[ni][1] - hp[i][1]
            while True:
                nj = (j + 1) % h
                cur = abs(ex * (hp[j][1] - hp[i][1])
                          - ey * (hp[j][0] - hp[i][0]))
                nxt = abs(ex * (hp[nj][1] - hp[i][1])
                          - ey * (hp[nj][0] - hp[i][0]))
                if nxt > cur:
                    j = nj
                else:
                    break
            consider(i, j)
            consider(ni, j)
    return {"pair": pair, "key": best, "distance": math.sqrt(best),
            "hull_size": h, "candidates": candidates,
            "method": "hull-rotating-calipers"}


# ------------------------------------------------------- dynamic insertions

class IncrementalClosestPair:
    """Insertions only, expected O(1) neighbour checks each on uniform
    data: grid cells of side d (current minimum), 3x3 neighbourhood,
    rebuild when d halves.  Deletion is a declared rebuild."""

    def __init__(self):
        self.points = []
        self.best_d2 = INF
        self.best_pair = None
        self.checks = 0
        self.rebuilds = 0
        self._cell = None
        self._grid = {}
        self._seen = {}

    def _rebuild_grid(self):
        self.rebuilds += 1
        self._cell = math.sqrt(self.best_d2) if self.best_d2 > 0 else None
        self._grid = {}
        if self._cell:
            for i, (x, y) in enumerate(self.points):
                key = (math.floor(x / self._cell), math.floor(y / self._cell))
                self._grid.setdefault(key, []).append(i)

    def insert(self, point):
        pt = (point[0], point[1])
        i = len(self.points)
        if pt in self._seen and self.best_d2 > 0:
            self.best_d2, self.best_pair = 0, (self._seen[pt], i)
            self.points.append(pt)
            self._rebuild_grid()
            return self.best_pair
        self._seen.setdefault(pt, i)
        if self._cell:
            cx = math.floor(pt[0] / self._cell)
            cy = math.floor(pt[1] / self._cell)
            for gx in (cx - 1, cx, cx + 1):
                for gy in (cy - 1, cy, cy + 1):
                    for j in self._grid.get((gx, gy), ()):
                        self.checks += 1
                        d2 = ((pt[0] - self.points[j][0]) ** 2
                              + (pt[1] - self.points[j][1]) ** 2)
                        if d2 < self.best_d2:
                            self.best_d2, self.best_pair = d2, (j, i)
        elif self.points:
            # second point ever: one direct check
            self.checks += 1
            d2 = ((pt[0] - self.points[0][0]) ** 2
                  + (pt[1] - self.points[0][1]) ** 2)
            if d2 < self.best_d2:
                self.best_d2, self.best_pair = d2, (0, i)
        self.points.append(pt)
        if self.best_d2 == 0:
            self._cell, self._grid = None, {}
        elif self._cell is None or math.sqrt(self.best_d2) < self._cell / 2:
            self._rebuild_grid()
        else:
            key = (math.floor(pt[0] / self._cell),
                   math.floor(pt[1] / self._cell))
            self._grid.setdefault(key, []).append(i)
        return self.best_pair

    def delete(self, index):
        """Declared rebuild: exact, O(n log n), no silent approximation."""
        del self.points[index]
        self._seen = {}
        for i, pt in enumerate(self.points):
            self._seen.setdefault(pt, i)
        if len(self.points) < 2:
            self.best_d2, self.best_pair = INF, None
        else:
            r = closest_2d_dc(self.points)
            self.best_d2, self.best_pair = r["key"], r["pair"]
        self._rebuild_grid()
        return self.best_pair


# ------------------------------------------------- toroidal / spherical / bits

def closest_toroidal(points, periods):
    """Periodic box [0,Lx)x[0,Ly): 9 replicas, distinct originals only,
    which is exactly the different-group door with group = original id."""
    lx, ly = periods
    reps, owner = [], []
    for i, (x, y) in enumerate(points):
        x, y = x % lx, y % ly
        for sx in (-lx, 0, lx):
            for sy in (-ly, 0, ly):
                reps.append((x + sx, y + sy))
                owner.append(i)
    r = dual_closest(reps, p=2, groups=owner)
    i, j = owner[r["pair"][0]], owner[r["pair"][1]]
    return {"pair": (min(i, j), max(i, j)), "key": r["key"],
            "distance": math.sqrt(r["key"]), "evals": r["evals"],
            "method": "toroidal-replicas-dual-kd"}


def closest_spherical(latlon_deg, radius=1.0):
    """Great-circle closest pair: chord distance on the unit sphere is
    monotone in the central angle, so the 3-D door decides it."""
    pts = []
    for lat, lon in latlon_deg:
        phi, lam = math.radians(lat), math.radians(lon)
        pts.append((math.cos(phi) * math.cos(lam),
                    math.cos(phi) * math.sin(lam), math.sin(phi)))
    r = dual_closest(pts, p=2) if len(pts) > 48 else brute(pts, p=2)
    chord = math.sqrt(r["key"])
    angle = 2 * math.asin(min(1.0, chord / 2))
    return {"pair": r["pair"], "key": r["key"], "chord": chord,
            "angle_rad": angle, "distance": radius * angle,
            "evals": r["evals"], "method": "spherical-chord"}


def closest_hamming(codes):
    """Exact min Hamming distance between binary codes (ints)."""
    best, pair, evals = None, None, 0
    for i in range(len(codes)):
        for j in range(i + 1, len(codes)):
            evals += 1
            d = (codes[i] ^ codes[j]).bit_count()
            if best is None or d < best:
                best, pair = d, (i, j)
                if best == 0:
                    return {"pair": pair, "key": 0, "distance": 0,
                            "evals": evals, "method": "hamming-brute"}
    return {"pair": pair, "key": best, "distance": best, "evals": evals,
            "method": "hamming-brute"}


def hamming_within(codes, r, bits):
    """Decision door: is there a pair within Hamming distance r?
    Block pigeonhole: split into r+1 blocks; a pair within r agrees
    on at least one whole block, so only block-sharing pairs are
    checked.  Returns a witness pair or None."""
    if r < 0:
        return {"pair": None, "distance": None, "checked": 0,
                "method": "hamming-pigeonhole"}
    blocks = r + 1
    width = (bits + blocks - 1) // blocks
    buckets = {}
    checked = 0
    for i, code in enumerate(codes):
        candidates = set()
        for b in range(blocks):
            shift = b * width
            mask = (1 << width) - 1
            key = (b, (code >> shift) & mask)
            for j in buckets.get(key, ()):
                candidates.add(j)
            buckets.setdefault(key, []).append(i)
        for j in candidates:
            checked += 1
            if (code ^ codes[j]).bit_count() <= r:
                return {"pair": (j, i),
                        "distance": (code ^ codes[j]).bit_count(),
                        "checked": checked, "method": "hamming-pigeonhole"}
    return {"pair": None, "distance": None, "checked": checked,
            "method": "hamming-pigeonhole"}


# ------------------------------------------------------------- certificate

def verify_certificate(points, i, j, claimed_d2):
    """Independent audit of a claimed 2-D Euclidean closest pair.

    Confirms the pair's own squared distance equals the claim and, by
    a sequential grid sweep (cell side = claimed distance), that no
    pair in the set is closer.  A false claim returns the witness
    pair that beats it; δ_cert is 0 exactly on a true claim."""
    if i == j or not (0 <= i < len(points)) or not (0 <= j < len(points)):
        return {"ok": False, "reason": "bad pair", "delta_cert": None}
    own = dist_pow(points[i], points[j], 2)
    tol = 1e-9 * max(1.0, abs(claimed_d2))
    if abs(own - claimed_d2) > tol:
        return {"ok": False, "reason": "claimed distance is not the pair's",
                "pair_d2": own, "delta_cert": None}
    if claimed_d2 == 0:
        return {"ok": True, "delta_cert": 0.0, "checks": 0}
    cell = math.sqrt(claimed_d2)
    grid, checks = {}, 0
    for idx, (x, y) in enumerate(points):
        cx, cy = math.floor(x / cell), math.floor(y / cell)
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                for other in grid.get((gx, gy), ()):
                    checks += 1
                    d2 = dist_pow(points[idx], points[other], 2)
                    if d2 < claimed_d2 - tol:
                        return {"ok": False, "reason": "closer pair exists",
                                "witness": (other, idx), "witness_d2": d2,
                                "checks": checks,
                                "delta_cert": (cell - math.sqrt(d2)) / cell}
        grid.setdefault((cx, cy), []).append(idx)
    return {"ok": True, "delta_cert": 0.0, "checks": checks}


def count_ties(points, d2):
    """How many pairs attain exactly d2 (integer instances: exact)."""
    r = pairs_within(points,
                     math.sqrt(d2) * (1 + 1e-12) if d2 > 0 else 0.0, p=2)
    return sum(1 for e in r["pairs"] if e["key"] == d2)


# ------------------------------------------------------------------- router

def classify(points, p=2, groups=None, weights=None):
    n = len(points)
    if n < 2:
        return "degenerate"
    dim = len(points[0])
    if weights is not None:
        return "weighted-dual-kd"
    if groups is not None:
        return "grouped-dual-kd"
    seen = set()
    for pt in points:
        t = tuple(pt)
        if t in seen:
            return "duplicates"
        seen.add(t)
    if dim == 1 and p == 2:
        return "1d-adjacent"
    if dim == 2 and p == 2:
        return "brute" if n <= 48 else "2d-divide-conquer"
    return "dual-kd-tree"


def solve(points, p=2, groups=None, weights=None):
    """Route any instance to its cheapest exact door."""
    points = [tuple(pt) for pt in points]
    n = len(points)
    door = classify(points, p=p, groups=groups, weights=weights)
    if door == "degenerate":
        return {"pair": None, "distance": None, "method": door, "evals": 0}
    if door == "duplicates":
        seen = {}
        for i, pt in enumerate(points):
            if pt in seen:
                pair = (seen[pt], i)
                break
            seen[pt] = i
        r = {"pair": pair, "key": 0, "evals": 0, "method": door}
    elif door == "1d-adjacent":
        r = closest_1d(points)
    elif door == "2d-divide-conquer":
        r = closest_2d_dc(points)
    elif door == "brute":
        r = brute(points, p=p)
    else:
        r = dual_closest(points, p=p, groups=groups, weights=weights)
        r["method"] = door if door != "dual-kd-tree" else r["method"]
    weighted = weights is not None
    r["distance"] = (_key_to_dist(r["key"], p, weighted)
                     if r["pair"] is not None else None)
    if weighted:
        r["objective"] = r["key"]
    if len(points[0]) == 2 and p == 2 and not weighted and groups is None \
            and r["pair"] is not None:
        r["certificate"] = {"i": r["pair"][0], "j": r["pair"][1],
                            "claimed_d2": r["key"]}
    return r


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    with open(argv[1], encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        points = data["points"]
        groups = data.get("groups")
        weights = data.get("weights")
        p = data.get("p", 2)
        if p == "inf":
            p = INF
    else:
        points, groups, weights, p = data, None, None, 2
    print(json.dumps(solve(points, p=p, groups=groups, weights=weights),
                     indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
