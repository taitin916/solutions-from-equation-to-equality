#!/usr/bin/env python3
"""Clique family — one working tool.

Maximum clique, k-clique, the complement duals (maximum independent
set, minimum vertex cover), weighted forms, maximal-clique
enumeration and counting, clique cover and edge clique cover, the
polynomial islands (chordal, interval, split, bipartite, bounded
degeneracy), parameterised k-clique counting, reductions, small
Ramsey numbers, clique percolation, Turan/Mantel bound certificates,
and a heuristic that always carries its certified gap.

Graphs are adjacency bitmasks: adj[v] is an int whose bit u is set
iff {v, u} is an edge.  No self loops.  Python 3 standard library
only.

Exactness is the contract: a heuristic clique is only ever a lower
bound beside a certified colouring upper bound, and a search that
exceeds its node budget returns the certified interval with
censored=True instead of approximating silently.
"""
from itertools import combinations


# ---------------------------------------------------------------- basics

def make_graph(n, edges):
    adj = [0] * n
    for u, v in edges:
        if u == v:
            continue
        adj[u] |= 1 << v
        adj[v] |= 1 << u
    return adj


def edges_of(adj):
    n = len(adj)
    return [(u, v) for u in range(n) for v in range(u + 1, n)
            if (adj[u] >> v) & 1]


def complement(adj):
    n = len(adj)
    full = (1 << n) - 1
    return [full & ~adj[v] & ~(1 << v) for v in range(n)]


def is_clique(adj, verts):
    verts = list(verts)
    mask = 0
    for v in verts:
        mask |= 1 << v
    return all(adj[v] & mask == mask & ~(1 << v) for v in verts)


def is_independent(adj, verts):
    verts = list(verts)
    mask = 0
    for v in verts:
        mask |= 1 << v
    return all(adj[v] & mask == 0 for v in verts)


def _bits(mask):
    while mask:
        lsb = mask & -mask
        yield lsb.bit_length() - 1
        mask ^= lsb


def _popcount(x):
    return x.bit_count()


# ------------------------------------------------------- colouring bounds

def greedy_colouring(adj, order=None):
    """Proper colouring, greedy in the given order (default degree
    descending).  Returns (colour list, number of colours).  The
    colour classes are independent sets, so the count is a certified
    upper bound on the clique number."""
    n = len(adj)
    if order is None:
        order = sorted(range(n), key=lambda v: -_popcount(adj[v]))
    colour = [-1] * n
    for v in order:
        used = 0
        for u in _bits(adj[v]):
            if colour[u] >= 0:
                used |= 1 << colour[u]
        c = 0
        while (used >> c) & 1:
            c += 1
        colour[v] = c
    return colour, (max(colour) + 1 if n else 0)


def colouring_partition(adj):
    """Partition into independent sets (greedy colouring classes)."""
    colour, k = greedy_colouring(adj)
    classes = [[] for _ in range(k)]
    for v, c in enumerate(colour):
        classes[c].append(v)
    return classes


def _colour_sort(adj, cand):
    """Tomita colour sort of the candidate mask: vertices in an order
    whose colour numbers are non-decreasing, each colour class an
    independent set.  bounds[i] bounds any clique inside
    order[:i+1]."""
    order = []
    bounds = []
    uncoloured = cand
    colour = 0
    while uncoloured:
        colour += 1
        avail = uncoloured
        while avail:
            lsb = avail & -avail
            v = lsb.bit_length() - 1
            order.append(v)
            bounds.append(colour)
            uncoloured &= ~lsb
            avail &= ~lsb
            avail &= ~adj[v]
    return order, bounds


# ------------------------------------------------------------- heuristic

def heuristic_clique(adj, restarts=64, seed=12345):
    """Greedy clique from many deterministic starts plus 1-swap local
    search.  Always a lower bound, never presented alone: callers
    pair it with colouring_partition's upper bound."""
    import random
    n = len(adj)
    if n == 0:
        return []
    rng = random.Random(seed)
    if n > 2000:
        restarts = min(restarts, 2)
    degree = [mask.bit_count() for mask in adj]
    best = []

    def expand(clique, cand):
        while cand:
            v = max(_bits(cand), key=lambda x: _popcount(adj[x] & cand))
            clique.append(v)
            cand &= adj[v]
        return clique

    starts = sorted(range(n), key=degree.__getitem__,
                    reverse=True)[:min(n, 16 if n <= 2000 else 4)]
    for s in starts:
        c = expand([s], adj[s])
        if len(c) > len(best):
            best = c
    for _ in range(restarts):
        order = list(range(n))
        rng.shuffle(order)
        if n > 2000:
            # Stable sort by degree: randomness survives among ties,
            # without a Python key call per vertex.
            order.sort(key=degree.__getitem__, reverse=True)
        else:
            order.sort(key=lambda v: -degree[v] + rng.uniform(0, n / 4))
        cand = (1 << n) - 1
        clique = []
        for v in order:
            if (cand >> v) & 1:
                clique.append(v)
                cand &= adj[v]
                if not cand:
                    break
        if len(clique) > len(best):
            best = clique
    # 1-swap local search on the incumbent: swap one vertex out for
    # one that is adjacent to all the rest, then re-expand.
    improved = True
    rounds = 0
    while improved and rounds < 200:
        improved = False
        rounds += 1
        clique_mask = 0
        for v in best:
            clique_mask |= 1 << v
        # A swap candidate is adjacent to all but at most one clique
        # vertex, so it neighbours the clique: scan only those.
        neighbour_mask = 0
        for u in best:
            neighbour_mask |= adj[u]
        for v in _bits(neighbour_mask & ~clique_mask):
            missing = [u for u in best if not (adj[v] >> u) & 1]
            if len(missing) == 1:
                trial = [u for u in best if u != missing[0]] + [v]
                cand = (1 << n) - 1
                for u in trial:
                    cand &= adj[u]
                cand &= ~clique_mask
                trial = expand(list(trial), cand)
                if len(trial) > len(best):
                    best = trial
                    improved = True
                    break
            elif len(missing) == 0:
                best = best + [v]
                improved = True
                break
    return sorted(best)


def certified_gap(adj):
    """Heuristic lower bound beside the colouring upper bound.
    Returns dict with clique, lower, upper, delta_cert, partition."""
    lower_clique = heuristic_clique(adj)
    partition = colouring_partition(adj)
    lower, upper = len(lower_clique), len(partition)
    return {
        "clique": lower_clique,
        "lower": lower,
        "upper": upper,
        "delta_cert": (upper - lower) / upper if upper else 0.0,
        "partition": partition,
    }


# ------------------------------------------------------- exact max clique

class _Censored(Exception):
    pass


def max_clique(adj, node_budget=None):
    """Exact maximum clique (Tomita-style branch and bound, greedy
    colouring bound, bitsets).  Vertices are relabelled by decreasing
    degree internally; the returned clique uses original labels.

    Returns dict: clique, size, upper (certified), censored, nodes.
    With a node budget exceeded, size is a lower bound, upper the
    colouring bound, censored True, delta_cert the certified gap."""
    n = len(adj)
    if n == 0:
        return {"clique": [], "size": 0, "upper": 0, "censored": False,
                "nodes": 0, "delta_cert": 0.0}
    order = sorted(range(n), key=lambda v: -_popcount(adj[v]))
    pos = {v: i for i, v in enumerate(order)}
    radj = [0] * n
    for i, v in enumerate(order):
        mask = 0
        for u in _bits(adj[v]):
            mask |= 1 << pos[u]
        radj[i] = mask
    incumbent = heuristic_clique(adj)
    best = [pos[v] for v in incumbent]
    upper = len(colouring_partition(adj))
    nodes = [0]
    current = []

    def expand(cand, depth):
        nodes[0] += 1
        if node_budget is not None and nodes[0] > node_budget:
            raise _Censored
        verts, bounds = _colour_sort(radj, cand)
        for i in range(len(verts) - 1, -1, -1):
            if depth + bounds[i] <= len(best):
                return
            v = verts[i]
            new_cand = cand & radj[v]
            current.append(v)
            if new_cand:
                expand(new_cand, depth + 1)
            elif depth + 1 > len(best):
                best[:] = list(current)
            current.pop()
            cand &= ~(1 << v)

    censored = False
    if len(best) < upper:
        try:
            expand((1 << n) - 1, 0)
        except _Censored:
            censored = True
    clique = sorted(order[i] for i in best)
    if not censored:
        upper = len(clique)
    return {
        "clique": clique,
        "size": len(clique),
        "upper": upper,
        "censored": censored,
        "nodes": nodes[0],
        "delta_cert": (upper - len(clique)) / upper if upper else 0.0,
    }


def k_clique(adj, k, node_budget=None):
    """Decide whether a k-clique exists.  Returns dict: found,
    clique (witness or None), certificate ('colouring' when the
    colouring bound already excludes k, with the partition;
    'search' when exhaustive search decided; 'witness'), nodes,
    censored."""
    n = len(adj)
    if k <= 0:
        return {"found": True, "clique": [], "certificate": "witness",
                "nodes": 0, "censored": False}
    partition = colouring_partition(adj)
    if len(partition) < k:
        return {"found": False, "clique": None,
                "certificate": "colouring", "partition": partition,
                "nodes": 0, "censored": False}
    heur = heuristic_clique(adj)
    if len(heur) >= k:
        return {"found": True, "clique": heur[:k],
                "certificate": "witness", "nodes": 0, "censored": False}
    nodes = [0]
    current = []
    found = []

    def expand(cand, depth):
        nodes[0] += 1
        if node_budget is not None and nodes[0] > node_budget:
            raise _Censored
        verts, bounds = _colour_sort(adj, cand)
        for i in range(len(verts) - 1, -1, -1):
            if depth + bounds[i] < k:
                return False
            v = verts[i]
            current.append(v)
            if depth + 1 == k:
                found[:] = list(current)
                return True
            if expand(cand & adj[v], depth + 1):
                return True
            current.pop()
            cand &= ~(1 << v)
        return False

    try:
        ok = expand((1 << n) - 1, 0) if n else False
    except _Censored:
        return {"found": None, "clique": None, "certificate": "budget",
                "nodes": nodes[0], "censored": True}
    return {"found": ok, "clique": sorted(found) if ok else None,
            "certificate": "witness" if ok else "search",
            "nodes": nodes[0], "censored": False}


# ------------------------------------------------------------- duals

def max_independent_set(adj, node_budget=None):
    """Exact maximum independent set, the complement dual."""
    res = max_clique(complement(adj), node_budget=node_budget)
    res["set"] = res.pop("clique")
    return res


def min_vertex_cover(adj, node_budget=None):
    """Exact minimum vertex cover: complement of a maximum
    independent set.  Bipartite instances are routed to König's
    constructive route."""
    bip = bipartite_partition(adj)
    if bip is not None:
        cover, matching = konig_vertex_cover(adj, bip)
        return {"cover": sorted(cover), "size": len(cover),
                "route": "konig", "matching": matching,
                "censored": False, "nodes": 0}
    mis = max_independent_set(adj, node_budget=node_budget)
    cover = [v for v in range(len(adj)) if v not in set(mis["set"])]
    return {"cover": cover, "size": len(cover), "route": "complement",
            "censored": mis["censored"], "nodes": mis["nodes"]}


# ------------------------------------------------------------- weighted

def weighted_max_clique(adj, weights):
    """Exact maximum weight clique (weights may be any reals;
    non-positive vertices never help and are dropped, the empty
    clique with weight 0 is always available).  Branch and bound
    with a colouring bound: partition candidates into independent
    sets, bound by the sum of class maxima."""
    n = len(adj)
    cand0 = 0
    for v in range(n):
        if weights[v] > 0:
            cand0 |= 1 << v
    best = {"clique": [], "weight": 0.0}
    nodes = [0]

    def colour_classes(cand):
        classes = []
        rest = cand
        while rest:
            cls = []
            avail = rest
            while avail:
                v = max(_bits(avail), key=lambda x: weights[x])
                cls.append(v)
                rest &= ~(1 << v)
                avail &= ~(1 << v)
                avail &= ~adj[v]
            classes.append(cls)
        return classes

    def expand(cand, current, cur_w):
        nodes[0] += 1
        if cur_w > best["weight"]:
            best["clique"] = sorted(current)
            best["weight"] = cur_w
        if not cand:
            return
        classes = colour_classes(cand)
        bound = cur_w + sum(max(weights[v] for v in cls) for cls in classes)
        if bound <= best["weight"] + 1e-12:
            return
        v = max(_bits(cand), key=lambda x: weights[x])
        expand(cand & adj[v], current + [v], cur_w + weights[v])
        expand(cand & ~(1 << v), current, cur_w)

    expand(cand0, [], 0.0)
    return {"clique": best["clique"], "weight": best["weight"],
            "nodes": nodes[0], "censored": False}


def weighted_max_independent_set(adj, weights):
    res = weighted_max_clique(complement(adj), weights)
    res["set"] = res.pop("clique")
    return res


def min_weight_vertex_cover(adj, weights):
    """Minimum weight vertex cover for non-negative weights:
    total weight minus maximum weight independent set."""
    mis = weighted_max_independent_set(adj, weights)
    cover = [v for v in range(len(adj)) if v not in set(mis["set"])]
    return {"cover": cover,
            "weight": sum(weights[v] for v in cover),
            "nodes": mis["nodes"], "censored": False}


# ------------------------------------------- enumeration and counting

def degeneracy_ordering(adj):
    """Ordering in which each vertex has few later neighbours, and
    the degeneracy.  Returns (order, degeneracy); order[0] is
    removed first, so later neighbours of order[i] are its neighbours
    among order[i+1:]."""
    n = len(adj)
    degree = [mask.bit_count() for mask in adj]
    removed = [False] * n
    order = []
    degeneracy = 0
    # Bucket queue by current degree, so large sparse graphs stay
    # linear instead of rescanning every vertex each round.
    max_deg = max(degree) if n else 0
    buckets = [set() for _ in range(max_deg + 1)]
    for v in range(n):
        buckets[degree[v]].add(v)
    current = 0
    for _ in range(n):
        while current <= max_deg and not buckets[current]:
            current += 1
        v = buckets[current].pop()
        if degree[v] > degeneracy:
            degeneracy = degree[v]
        removed[v] = True
        order.append(v)
        mask = adj[v]
        while mask:
            lsb = mask & -mask
            u = lsb.bit_length() - 1
            mask ^= lsb
            if not removed[u]:
                buckets[degree[u]].discard(u)
                degree[u] -= 1
                buckets[degree[u]].add(u)
                if degree[u] < current:
                    current = degree[u]
    return order, degeneracy


def maximal_cliques(adj):
    """All maximal cliques, Bron–Kerbosch with pivot under the
    degeneracy ordering.  Returns a sorted list of tuples."""
    n = len(adj)
    if n == 0:
        return []
    order, _ = degeneracy_ordering(adj)
    position = {v: i for i, v in enumerate(order)}
    out = []

    def bk(r_mask, p_mask, x_mask):
        if not p_mask and not x_mask:
            out.append(tuple(sorted(_bits(r_mask))))
            return
        union = p_mask | x_mask
        pivot = max(_bits(union), key=lambda u: _popcount(p_mask & adj[u]))
        for v in list(_bits(p_mask & ~adj[pivot])):
            bk(r_mask | (1 << v), p_mask & adj[v], x_mask & adj[v])
            p_mask &= ~(1 << v)
            x_mask |= 1 << v

    for v in order:
        later = 0
        earlier = 0
        for u in _bits(adj[v]):
            if position[u] > position[v]:
                later |= 1 << u
            else:
                earlier |= 1 << u
        bk(1 << v, later, earlier)
    return sorted(set(out))


def all_maximum_cliques(adj):
    """Every maximum clique, with the count."""
    omega = max_clique(adj)["size"]
    cliques = [c for c in maximal_cliques(adj) if len(c) == omega]
    return {"omega": omega, "count": len(cliques), "cliques": cliques}


def k_cliques(adj, k):
    """All k-cliques by degeneracy orientation: each k-clique is
    enumerated once, rooted at its earliest vertex in the ordering,
    extending only through common later neighbours."""
    n = len(adj)
    if k <= 0:
        return [()]
    order, _ = degeneracy_ordering(adj)
    position = {v: i for i, v in enumerate(order)}
    later = [0] * n
    for v in range(n):
        mask = 0
        for u in _bits(adj[v]):
            if position[u] > position[v]:
                mask |= 1 << u
        later[v] = mask
    out = []

    def extend(chosen, cand_list):
        if len(chosen) == k:
            out.append(tuple(sorted(chosen)))
            return
        need = k - len(chosen)
        for i, v in enumerate(cand_list):
            if len(cand_list) - i < need:
                break
            nxt = [u for u in cand_list[i + 1:] if (later[v] >> u) & 1]
            extend(chosen + [v], nxt)

    for v in order:
        cand = sorted(_bits(later[v]), key=lambda u: position[u])
        extend([v], cand)
    return sorted(set(out))


def count_k_cliques(adj, k):
    return len(k_cliques(adj, k))


# ------------------------------------------------------------- covers

def exact_colouring(adj):
    """Exact chromatic number and colouring (DSATUR branch and
    bound).  Used on the complement for clique cover."""
    n = len(adj)
    if n == 0:
        return {"colours": [], "k": 0, "nodes": 0}
    _, ub = greedy_colouring(adj)
    best = {"k": ub, "colours": greedy_colouring(adj)[0]}
    colour = [-1] * n
    nodes = [0]

    def search(coloured, used):
        nodes[0] += 1
        if used >= best["k"]:
            return
        if coloured == n:
            best["k"] = used
            best["colours"] = list(colour)
            return
        # DSATUR choice: most saturated uncoloured vertex.
        choice, choice_sat, choice_forbidden = None, -1, 0
        for v in range(n):
            if colour[v] >= 0:
                continue
            forbidden = 0
            for u in _bits(adj[v]):
                if colour[u] >= 0:
                    forbidden |= 1 << colour[u]
            sat = _popcount(forbidden)
            if sat > choice_sat:
                choice, choice_sat, choice_forbidden = v, sat, forbidden
        v = choice
        for c in range(used):
            if not (choice_forbidden >> c) & 1:
                colour[v] = c
                search(coloured + 1, used)
                colour[v] = -1
        if used + 1 < best["k"]:
            colour[v] = used
            search(coloured + 1, used + 1)
            colour[v] = -1

    search(0, 0)
    return {"colours": best["colours"], "k": best["k"], "nodes": nodes[0]}


def min_clique_cover(adj):
    """Minimum partition of the vertices into cliques: colouring of
    the complement.  Returns the cover classes and their number."""
    res = exact_colouring(complement(adj))
    classes = [[] for _ in range(res["k"])]
    for v, c in enumerate(res["colours"]):
        classes[c].append(v)
    return {"cover": classes, "size": res["k"], "nodes": res["nodes"]}


def edge_clique_cover(adj):
    """Exact minimum edge clique cover at small n: set cover over
    the maximal cliques, branching on an uncovered edge."""
    edges = edges_of(adj)
    if not edges:
        return {"cover": [], "size": 0, "nodes": 0}
    cliques = [c for c in maximal_cliques(adj) if len(c) >= 2]
    edge_index = {e: i for i, e in enumerate(edges)}
    covers = []
    for c in cliques:
        mask = 0
        for u, v in combinations(sorted(c), 2):
            mask |= 1 << edge_index[(u, v)]
        covers.append(mask)
    full = (1 << len(edges)) - 1
    best = {"cover": list(range(len(cliques)))}
    # Greedy incumbent first.
    uncovered, greedy = full, []
    while uncovered:
        i = max(range(len(cliques)),
                key=lambda i: _popcount(covers[i] & uncovered))
        greedy.append(i)
        uncovered &= ~covers[i]
    best["cover"] = greedy
    nodes = [0]

    def search(uncovered, chosen):
        nodes[0] += 1
        if not uncovered:
            if len(chosen) < len(best["cover"]):
                best["cover"] = list(chosen)
            return
        if len(chosen) + 1 >= len(best["cover"]):
            # One more clique could still tie, never beat, unless it
            # finishes: handled by the check above on entry.
            if _popcount(uncovered) > max(
                    _popcount(covers[i] & uncovered)
                    for i in range(len(cliques))):
                return
            if len(chosen) + 1 >= len(best["cover"]):
                return
        e = (uncovered & -uncovered).bit_length() - 1
        for i in range(len(cliques)):
            if (covers[i] >> e) & 1:
                search(uncovered & ~covers[i], chosen + [i])

    search(full, [])
    return {"cover": [cliques[i] for i in best["cover"]],
            "size": len(best["cover"]), "nodes": nodes[0]}


# ------------------------------------------------------------- islands

def _mcs_ordering(adj):
    """Maximum cardinality search ordering, bucket queue by weight
    so large graphs stay linear."""
    n = len(adj)
    weight = [0] * n
    visited = [False] * n
    order = []
    max_deg = max((_popcount(adj[v]) for v in range(n)), default=0)
    buckets = [set() for _ in range(max_deg + 1)]
    buckets[0] = set(range(n))
    current = 0
    for _ in range(n):
        while current >= 0 and not buckets[current]:
            current -= 1
        if current < 0:
            current = 0
            while not buckets[current]:
                current += 1
        v = buckets[current].pop()
        visited[v] = True
        order.append(v)
        for u in _bits(adj[v]):
            if not visited[u]:
                buckets[weight[u]].discard(u)
                weight[u] += 1
                buckets[weight[u]].add(u)
                if weight[u] > current:
                    current = weight[u]
    return order


def chordal_max_clique(adj):
    """Chordal island: MCS gives a perfect elimination ordering iff
    the graph is chordal.  Returns None when not chordal, else dict
    with omega, a maximum clique, the ordering, and all maximal
    cliques read off the ordering."""
    n = len(adj)
    if n == 0:
        return {"omega": 0, "clique": [], "ordering": [],
                "maximal_cliques": []}
    peo = list(reversed(_mcs_ordering(adj)))
    position = {v: i for i, v in enumerate(peo)}
    later_sets = []
    for v in peo:
        later = 0
        for u in _bits(adj[v]):
            if position[u] > position[v]:
                later |= 1 << u
        # Later neighbours of v must form a clique.
        for u in _bits(later):
            if adj[u] & later != later & ~(1 << u):
                return None
        later_sets.append((v, later))
    best_v, best_later = max(later_sets, key=lambda t: _popcount(t[1]))
    clique = sorted([best_v] + list(_bits(best_later)))
    # C_v = {v} plus later neighbours.  It fails to be maximal only
    # when an earlier neighbour u of v already covers it inside C_u,
    # so only earlier neighbours need checking.
    maximal_masks = set()
    for v, later in later_sets:
        mask = later | (1 << v)
        covered = False
        for u in _bits(adj[v]):
            if position[u] < position[v] and \
                    mask & ~(adj[u] | (1 << u)) == 0:
                covered = True
                break
        if not covered:
            maximal_masks.add(mask)
    maximal = [tuple(sorted(_bits(mask))) for mask in maximal_masks]
    return {"omega": len(clique), "clique": clique, "ordering": peo,
            "maximal_cliques": sorted(maximal)}


def interval_max_clique(intervals):
    """Interval island: closed intervals, touching counts as
    overlap.  Sweep line; omega is the maximum overlap, returned
    with the clique of intervals active at that point."""
    events = []
    for i, (lo, hi) in enumerate(intervals):
        events.append((lo, 0, i))   # starts before ends at a point
        events.append((hi, 1, i))
    events.sort()
    active = set()
    best = []
    for _, kind, i in events:
        if kind == 0:
            active.add(i)
            if len(active) > len(best):
                best = sorted(active)
        else:
            active.discard(i)
    return {"omega": len(best), "clique": best}


def interval_graph(intervals):
    n = len(intervals)
    edges = []
    for i, j in combinations(range(n), 2):
        if intervals[i][0] <= intervals[j][1] and \
                intervals[j][0] <= intervals[i][1]:
            edges.append((i, j))
    return make_graph(n, edges)


def split_partition(adj):
    """Split island: Hammer–Simeone degree-sequence recognition.
    Returns (C, I) with C a clique and I independent, or None when
    the graph is not split."""
    n = len(adj)
    if n == 0:
        return ([], [])
    degrees = sorted(((_popcount(adj[v]), v) for v in range(n)),
                     reverse=True)
    d = [deg for deg, _ in degrees]
    m = max(i for i in range(1, n + 1) if d[i - 1] >= i - 1)
    lhs = sum(d[:m])
    rhs = m * (m - 1) + sum(min(d[i], m) for i in range(m, n))
    if lhs != rhs:
        return None
    clique_part = sorted(v for _, v in degrees[:m])
    indep_part = sorted(v for _, v in degrees[m:])
    if not is_clique(adj, clique_part):
        return None
    if not is_independent(adj, indep_part):
        return None
    return (clique_part, indep_part)


def split_max_clique(adj):
    part = split_partition(adj)
    if part is None:
        return None
    clique_part, indep_part = part
    best = list(clique_part)
    for v in indep_part:
        cand = [v] + [u for u in clique_part if (adj[v] >> u) & 1]
        if len(cand) > len(best):
            best = cand
    return {"omega": len(best), "clique": sorted(best),
            "partition": part}


def bipartite_partition(adj):
    """Two-colouring by BFS.  Returns (left, right) lists, or None
    when an odd cycle exists."""
    n = len(adj)
    side = [-1] * n
    for start in range(n):
        if side[start] >= 0:
            continue
        side[start] = 0
        queue = [start]
        while queue:
            v = queue.pop()
            for u in _bits(adj[v]):
                if side[u] < 0:
                    side[u] = side[v] ^ 1
                    queue.append(u)
                elif side[u] == side[v]:
                    return None
    return ([v for v in range(n) if side[v] == 0],
            [v for v in range(n) if side[v] == 1])


def _max_matching(adj, left, right):
    """Hopcroft–Karp maximum matching across the bipartition."""
    from collections import deque
    match_l = {v: None for v in left}
    match_r = {v: None for v in right}
    dist = {}

    def bfs():
        queue = deque()
        for v in left:
            if match_l[v] is None:
                dist[v] = 0
                queue.append(v)
            else:
                dist[v] = -1
        found = False
        while queue:
            v = queue.popleft()
            for u in _bits(adj[v]):
                w = match_r.get(u)
                if w is None:
                    found = True
                elif dist[w] < 0:
                    dist[w] = dist[v] + 1
                    queue.append(w)
        return found

    def dfs(v):
        for u in _bits(adj[v]):
            w = match_r.get(u)
            if w is None or (dist[w] == dist[v] + 1 and dfs(w)):
                match_l[v] = u
                match_r[u] = v
                return True
        dist[v] = -1
        return False

    matching = 0
    while bfs():
        for v in left:
            if match_l[v] is None and dfs(v):
                matching += 1
    pairs = [(v, match_l[v]) for v in left if match_l[v] is not None]
    return pairs, match_l, match_r


def konig_vertex_cover(adj, partition=None):
    """König's theorem, constructive: minimum vertex cover of a
    bipartite graph from a maximum matching by alternating
    reachability.  Returns (cover set, matching pairs)."""
    if partition is None:
        partition = bipartite_partition(adj)
    left, right = partition
    pairs, match_l, match_r = _max_matching(adj, left, right)
    # Z: vertices reachable from free left vertices by alternating
    # paths (non-matching edges left->right, matching edges back).
    seen_l = set(v for v in left if match_l[v] is None)
    seen_r = set()
    stack = list(seen_l)
    while stack:
        v = stack.pop()
        for u in _bits(adj[v]):
            if match_l[v] == u or u in seen_r:
                continue
            seen_r.add(u)
            w = match_r.get(u)
            if w is not None and w not in seen_l:
                seen_l.add(w)
                stack.append(w)
    cover = set(v for v in left if v not in seen_l) | seen_r
    return cover, pairs


def bipartite_clique(adj):
    """Bipartite island: omega is 0, 1 or 2, with the edge as
    witness.  Returns None when not bipartite."""
    partition = bipartite_partition(adj)
    if partition is None:
        return None
    edges = edges_of(adj)
    if not adj:
        return {"omega": 0, "clique": [], "partition": partition}
    if not edges:
        return {"omega": 1, "clique": [0], "partition": partition}
    return {"omega": 2, "clique": list(edges[0]),
            "partition": partition}


def max_clique_degeneracy(adj):
    """Bounded-degeneracy route (Eppstein): search only inside the
    later-neighbour set of each vertex in the degeneracy ordering,
    each of size at most the degeneracy."""
    n = len(adj)
    order, degeneracy = degeneracy_ordering(adj)
    position = {v: i for i, v in enumerate(order)}
    best = heuristic_clique(adj)
    nodes = 0
    for v in order:
        later = []
        mask = adj[v]
        pv = position[v]
        while mask:
            lsb = mask & -mask
            u = lsb.bit_length() - 1
            mask ^= lsb
            if position[u] > pv:
                later.append(u)
        if len(later) + 1 <= len(best):
            continue
        index = {u: i for i, u in enumerate(later)}
        sub = [0] * len(later)
        for u in later:
            mask = 0
            for w in _bits(adj[u]):
                if w in index:
                    mask |= 1 << index[w]
            sub[index[u]] = mask
        res = max_clique(sub)
        nodes += res["nodes"]
        cand = [v] + [later[i] for i in res["clique"]]
        if len(cand) > len(best):
            best = cand
    return {"clique": sorted(best), "size": len(best),
            "degeneracy": degeneracy, "nodes": nodes,
            "censored": False}


# ------------------------------------------------------------- reductions

def sat_encoding(adj, k):
    """k-clique as SAT clauses over variables 1..n (x_v true means v
    is chosen): a binary clause forbidding each non-edge pair, and
    for every subset S of size n-k+1 a positive clause over S
    forcing at least k chosen.  Satisfying assignments are exactly
    the cliques of size at least k."""
    n = len(adj)
    if k <= 0:
        return []
    if k > n:
        return [[]]
    clauses = []
    for u, v in combinations(range(n), 2):
        if not (adj[u] >> v) & 1:
            clauses.append([-(u + 1), -(v + 1)])
    for subset in combinations(range(n), n - k + 1):
        clauses.append([v + 1 for v in subset])
    return clauses


# ------------------------------------------------------------- Ramsey

def ramsey_free(s, t, n, node_budget=None):
    """Search for an (s, t)-Ramsey-free graph on n vertices: no
    K_s and no independent t-set.  Backtracking over pairs with
    unit propagation (a subset one pair short of a forbidden
    configuration forces that pair).  Returns dict with found,
    edges (when found), nodes, censored."""
    pairs = [(u, v) for u in range(n) for v in range(u + 1, n)]
    pair_index = {p: i for i, p in enumerate(pairs)}
    # Forbidden configurations as lists of pair indices.
    configs = []
    for subset in combinations(range(n), s):
        configs.append(([pair_index[(u, v)]
                          for u, v in combinations(subset, 2)], True))
    for subset in combinations(range(n), t):
        configs.append(([pair_index[(u, v)]
                          for u, v in combinations(subset, 2)], False))
    nodes = [0]
    # Degree bounds from smaller Ramsey numbers (theorems, used only
    # as necessary conditions): N(v) is (s-1, t)-free and the
    # non-neighbourhood of v is (s, t-1)-free.  The bounds never use
    # R(s, t) itself, so proving R(3, 4) rests on R(2, 4) and
    # R(3, 3), not on itself.
    known = {(3, 3): 6, (3, 4): 9, (3, 5): 14, (3, 6): 18,
             (3, 7): 23, (3, 8): 28, (3, 9): 36, (4, 4): 18,
             (4, 5): 25}

    def ramsey_bound(a, b):
        if a <= 2:
            return b
        if b <= 2:
            return a
        return known.get((a, b)) or known.get((b, a))

    hi_bound = ramsey_bound(s - 1, t)
    lo_bound = ramsey_bound(s, t - 1)
    deg_hi = hi_bound - 1 if hi_bound else n - 1
    deg_lo = n - lo_bound if lo_bound else 0
    incident = [[] for _ in range(n)]
    for i, (u, v) in enumerate(pairs):
        incident[u].append(i)
        incident[v].append(i)

    def propagate(state):
        """state: list of None/True/False per pair.  Returns a new
        state with forced pairs filled, or None on conflict."""
        state = list(state)
        changed = True
        while changed:
            changed = False
            # Degree bounds: force incident pairs at the limits, and
            # reject when the degree sum is forced to an odd number.
            min_sum = 0
            max_sum = 0
            for v in range(n):
                deg = sum(1 for i in incident[v] if state[i] is True)
                unknown = [i for i in incident[v] if state[i] is None]
                if deg > deg_hi or deg + len(unknown) < deg_lo:
                    return None
                min_sum += max(deg, deg_lo)
                max_sum += min(deg + len(unknown), deg_hi)
                if deg == deg_hi and unknown:
                    for i in unknown:
                        state[i] = False
                    changed = True
                elif deg + len(unknown) == deg_lo and unknown:
                    for i in unknown:
                        state[i] = True
                    changed = True
            if min_sum == max_sum and min_sum % 2 == 1:
                return None
            for idxs, want in configs:
                unknown = []
                ok = False
                for i in idxs:
                    if state[i] is None:
                        unknown.append(i)
                    elif state[i] != want:
                        ok = True
                        break
                if ok:
                    continue
                if not unknown:
                    return None
                if len(unknown) == 1:
                    state[unknown[0]] = not want
                    changed = True
        return state

    def search(state):
        nodes[0] += 1
        if node_budget is not None and nodes[0] > node_budget:
            raise _Censored
        state = propagate(state)
        if state is None:
            return None
        unknown = [i for i, x in enumerate(state) if x is None]
        if not unknown:
            return state
        # Branch on the unknown pair appearing in the most nearly
        # complete configurations.
        score = {i: 0 for i in unknown}
        for idxs, want in configs:
            unk = [i for i in idxs if state[i] is None]
            if len(unk) <= 2 and all(
                    state[i] is None or state[i] == want for i in idxs):
                for i in unk:
                    score[i] += 1
        branch = max(unknown, key=lambda i: score[i])
        for value in (True, False):
            nxt = list(state)
            nxt[branch] = value
            result = search(nxt)
            if result is not None:
                return result
        return None

    try:
        result = search([None] * len(pairs))
    except _Censored:
        return {"found": None, "edges": None, "nodes": nodes[0],
                "censored": True}
    if result is None:
        return {"found": False, "edges": None, "nodes": nodes[0],
                "censored": False}
    edges = [pairs[i] for i, x in enumerate(result) if x]
    return {"found": True, "edges": edges, "nodes": nodes[0],
            "censored": False}


# ------------------------------------------------- percolation, bounds

def clique_percolation(adj, k=3):
    """k-clique percolation communities: k-cliques sharing k-1
    vertices are adjacent; each component's vertex union is a
    community.  Returns a sorted list of sorted vertex lists."""
    cliques = k_cliques(adj, k)
    parent = list(range(len(cliques)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    by_face = {}
    for i, c in enumerate(cliques):
        for face in combinations(c, k - 1):
            if face in by_face:
                a, b = find(i), find(by_face[face])
                if a != b:
                    parent[a] = b
            else:
                by_face[face] = i
    communities = {}
    for i, c in enumerate(cliques):
        communities.setdefault(find(i), set()).update(c)
    return sorted(sorted(v) for v in communities.values())


def turan_edges(n, r):
    """Edges in the Turán graph T(n, r): the most edges an n-vertex
    graph with omega at most r can have."""
    if r <= 0:
        return 0
    sizes = [n // r + (1 if i < n % r else 0) for i in range(r)]
    total = n * n - sum(s * s for s in sizes)
    return total // 2


def turan_lower_bound(adj):
    """Certified lower bound on omega from the edge count alone
    (Turán's theorem): more edges than the Turán graph T(n, r) can
    hold forces omega at least r + 1.  Returns the largest such
    r + 1.  Mantel's theorem is the r = 2 case: more than
    floor(n^2/4) edges forces a triangle."""
    n = len(adj)
    m = len(edges_of(adj))
    if n == 0:
        return 0
    r = 1
    while r < n and m > turan_edges(n, r):
        r += 1
    return r


def edge_count_upper_bound(adj):
    """Certified upper bound on omega from the edge count alone: a
    k-clique already contains k(k-1)/2 edges, so omega is at most
    the largest k with k(k-1)/2 at most m (and at most n).  Note
    the direction: Turán bounds omega from below by density, this
    bounds it from above by concentration."""
    n = len(adj)
    m = len(edges_of(adj))
    k = 0
    while k < n and (k + 1) * k // 2 <= m:
        k += 1
    return k


def turan_bound(adj):
    """Both edge-count certificates: (lower, upper) with
    lower <= omega <= upper."""
    return (turan_lower_bound(adj), edge_count_upper_bound(adj))


def is_triangle_free(adj):
    return count_k_cliques(adj, 3) == 0


# ------------------------------------------------------------------ demo

def _demo():
    petersen = make_graph(10, [
        (0, 1), (1, 2), (2, 3), (3, 4), (4, 0),
        (5, 7), (7, 9), (9, 6), (6, 8), (8, 5),
        (0, 5), (1, 6), (2, 7), (3, 8), (4, 9)])
    print("Petersen omega:", max_clique(petersen)["size"],
          "alpha:", max_independent_set(petersen)["size"],
          "vertex cover:", min_vertex_cover(petersen)["size"])
    print("Petersen maximal cliques:", len(maximal_cliques(petersen)),
          "clique cover:", min_clique_cover(petersen)["size"],
          "edge clique cover:", edge_clique_cover(petersen)["size"])
    print("R(3,3) free on 5:", ramsey_free(3, 3, 5)["found"],
          "on 6:", ramsey_free(3, 3, 6)["found"])
    print("R(3,4) free on 8:", ramsey_free(3, 4, 8)["found"],
          "on 9:", ramsey_free(3, 4, 9)["found"])


if __name__ == "__main__":
    _demo()
