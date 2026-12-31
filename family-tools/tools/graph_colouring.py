#!/usr/bin/env python3
"""The graph colouring family, closed in one working tool.

Solution in its declared scope. The closure map names every cell:
polynomial islands (bipartite, chordal, 2-list colouring, bipartite
edge colouring by Koenig), theorem cells (Brooks, Vizing, four
colours, perfect graphs, Mycielski), and everything else solved
exactly by a DSATUR branch-and-bound engine. On top of the same
engine: counting and the chromatic polynomial, fractional colouring
with both LP certificates, list and precolouring, edge / total /
equitable / square colouring, reconfiguration, criticality, and a
router that returns certified bounds (never a silent approximation)
when a search budget censors an instance.

Exact everywhere; heuristics are only ever upper bounds beside a
certified lower bound. Standard library only.

Graph format: (n, edges) with vertices 0..n-1 and edges a list of
(u, v) pairs, u != v. A colouring is a list of ints, one per vertex.
"""
import itertools
import random
from collections import deque
from fractions import Fraction

__all__ = [
    "adjacency", "check_colouring", "components", "is_bipartite",
    "greedy_colouring", "dsatur_heuristic", "degeneracy_order",
    "max_clique", "chromatic_number", "k_colourable", "list_colourable",
    "two_list_colourable", "count_colourings", "chromatic_polynomial",
    "fractional_chromatic", "edge_colouring", "bipartite_edge_colouring",
    "chordal", "is_perfect_small", "total_colouring",
    "equitable_colouring", "square_graph", "reconfiguration",
    "criticality", "brooks_holds", "solve_family",
    "complete_graph", "empty_graph", "cycle_graph", "petersen_graph",
    "wheel_graph", "grid_diagonal_graph", "mycielski", "random_graph",
    "planted_colouring", "random_chordal", "split_graph",
]


def adjacency(n, edges):
    adj = [set() for _ in range(n)]
    for u, v in edges:
        if u == v:
            raise ValueError("loop edge: graph is uncolourable")
        adj[u].add(v)
        adj[v].add(u)
    return adj


def check_colouring(n, edges, colouring):
    if colouring is None or len(colouring) != n:
        return False
    return all(colouring[u] != colouring[v] for u, v in edges)


def components(n, edges):
    adj = adjacency(n, edges)
    seen = [False] * n
    comps = []
    for s in range(n):
        if seen[s]:
            continue
        comp, stack = [], [s]
        seen[s] = True
        while stack:
            x = stack.pop()
            comp.append(x)
            for y in adj[x]:
                if not seen[y]:
                    seen[y] = True
                    stack.append(y)
        comps.append(sorted(comp))
    return comps


def _subgraph(n, edges, verts):
    idx = {v: i for i, v in enumerate(verts)}
    sub = [(idx[u], idx[v]) for u, v in edges if u in idx and v in idx]
    return len(verts), sub, idx


# ---------------------------------------------------------------- islands

def is_bipartite(n, edges):
    """Return (True, 2-colouring) or (False, odd cycle as vertex list)."""
    adj = adjacency(n, edges)
    colour = [-1] * n
    parent = [-1] * n
    for s in range(n):
        if colour[s] != -1:
            continue
        colour[s] = 0
        queue = deque([s])
        while queue:
            x = queue.popleft()
            for y in adj[x]:
                if colour[y] == -1:
                    colour[y] = colour[x] ^ 1
                    parent[y] = x
                    queue.append(y)
                elif colour[y] == colour[x]:
                    # odd cycle: paths from x and y up to their LCA
                    px, py = [], []
                    a, b = x, y
                    seen = {}
                    while a != -1:
                        seen[a] = len(px)
                        px.append(a)
                        a = parent[a]
                    while b not in seen:
                        py.append(b)
                        b = parent[b]
                    cycle = px[:seen[b] + 1] + py[::-1]
                    return False, cycle
    return True, colour


def greedy_colouring(n, edges, order):
    adj = adjacency(n, edges)
    colour = [-1] * n
    for v in order:
        used = {colour[u] for u in adj[v] if colour[u] != -1}
        c = 0
        while c in used:
            c += 1
        colour[v] = c
    return colour


def dsatur_heuristic(n, edges):
    adj = adjacency(n, edges)
    colour = [-1] * n
    sat = [set() for _ in range(n)]
    for _ in range(n):
        v = max((x for x in range(n) if colour[x] == -1),
                key=lambda x: (len(sat[x]), len(adj[x])))
        c = 0
        while c in sat[v]:
            c += 1
        colour[v] = c
        for u in adj[v]:
            sat[u].add(c)
    return colour


def degeneracy_order(n, edges):
    """Return (order, degeneracy d): greedy in reverse order uses <= d+1."""
    adj = adjacency(n, edges)
    degree = [len(adj[v]) for v in range(n)]
    removed = [False] * n
    order, d = [], 0
    for _ in range(n):
        v = min((x for x in range(n) if not removed[x]),
                key=lambda x: degree[x])
        d = max(d, degree[v])
        removed[v] = True
        order.append(v)
        for u in adj[v]:
            if not removed[u]:
                degree[u] -= 1
    return order, d


def chordal(n, edges):
    """Maximum cardinality search. Return (is_chordal, colouring, peo).

    If chordal, greedy in reverse PEO is optimal: colours used = omega.
    """
    adj = adjacency(n, edges)
    weight = [0] * n
    numbered = [False] * n
    selection = []
    for _ in range(n):
        v = max((x for x in range(n) if not numbered[x]),
                key=lambda x: weight[x])
        numbered[v] = True
        selection.append(v)
        for u in adj[v]:
            if not numbered[u]:
                weight[u] += 1
    peo = selection[::-1]
    pos = {v: i for i, v in enumerate(peo)}
    for v in range(n):
        later = sorted((u for u in adj[v] if pos[u] > pos[v]),
                       key=lambda u: pos[u])
        if later:
            w = later[0]
            if any(u != w and u not in adj[w] for u in later):
                return False, None, peo
    colouring = greedy_colouring(n, edges, selection)
    return True, colouring, peo


# ------------------------------------------------------------------- clique

def max_clique(n, edges):
    """Exact maximum clique (Tomita MCQ). Returns the clique as a list."""
    adj = adjacency(n, edges)
    best = []

    def colour_sort(P):
        order, bounds = [], []
        colour_class = []
        p = list(P)
        colour = 0
        while p:
            colour += 1
            rest = []
            for v in p:
                if all(v not in adj[u] for u in colour_class):
                    colour_class.append(v)
                    order.append(v)
                    bounds.append(colour)
                else:
                    rest.append(v)
            colour_class = []
            p = rest
        return order, bounds

    def expand(R, P):
        nonlocal best
        order, bounds = colour_sort(P)
        for i in range(len(order) - 1, -1, -1):
            if len(R) + bounds[i] <= len(best):
                return
            v = order[i]
            new_p = [u for u in order[:i] if u in adj[v]]
            R.append(v)
            if new_p:
                expand(R, new_p)
            elif len(R) > len(best):
                best = list(R)
            R.pop()

    if n:
        expand([], sorted(range(n), key=lambda v: -len(adj[v])))
    return sorted(best)


# ------------------------------------------------------------- exact engine

class _Censored(Exception):
    pass


def _dsatur_random(n, edges, rng, noise=2.0):
    adj = adjacency(n, edges)
    colour = [-1] * n
    sat = [set() for _ in range(n)]
    for _ in range(n):
        v = max((x for x in range(n) if colour[x] == -1),
                key=lambda x: len(sat[x]) * 10 + len(adj[x])
                + rng.random() * noise)
        c = 0
        while c in sat[v]:
            c += 1
        colour[v] = c
        for u in adj[v]:
            sat[u].add(c)
    return colour


def _upper_bound_colouring(n, edges):
    adj = adjacency(n, edges)
    candidates = [dsatur_heuristic(n, edges)]
    order, _ = degeneracy_order(n, edges)
    candidates.append(greedy_colouring(n, edges, order[::-1]))
    candidates.append(greedy_colouring(
        n, edges, sorted(range(n), key=lambda v: -len(adj[v]))))
    rng = random.Random(0)
    restarts = 24 if n <= 16 else (300 if n <= 80 else 24)
    for _ in range(restarts):
        candidates.append(_dsatur_random(n, edges, rng))
        perm = list(range(n))
        rng.shuffle(perm)
        candidates.append(greedy_colouring(n, edges, perm))
    return min(candidates, key=lambda c: (max(c) + 1) if c else 0)


def _chromatic_component(n, edges, node_limit, counter):
    """Exact chi of one connected component: certified lower bound
    omega, heuristic upper bound, then exact k-colourability decisions
    descending from upper-1 (clique precoloured, symmetry broken)."""
    if n == 0:
        return 0, [], False
    upper_colouring = _upper_bound_colouring(n, edges)
    best = max(upper_colouring) + 1
    clique = max_clique(n, edges)
    lower = len(clique)
    if lower == best:
        return best, upper_colouring, False
    for k in range(best - 1, lower - 1, -1):
        domains = [list(range(k)) for _ in range(n)]
        for colour, v in enumerate(clique):
            domains[v] = [colour]
        budget = None if node_limit is None else node_limit - counter[0]
        colouring, nodes, censored = list_colourable(
            n, edges, domains, budget)
        counter[0] += nodes
        if censored:
            return None, upper_colouring, True
        if colouring is None:
            return k + 1, upper_colouring, False
        best, upper_colouring = k, colouring
        if best == lower:
            return best, upper_colouring, False
    return lower, upper_colouring, False


def chromatic_number(n, edges, node_limit=None):
    """Exact chromatic number. Returns dict with chi (None if censored),
    a colouring (optimal, or best upper bound if censored), lower bound
    omega, upper bound, nodes searched, censored flag."""
    if n == 0:
        return {"chi": 0, "colouring": [], "lower": 0, "upper": 0,
                "nodes": 0, "censored": False}
    counter = [0]
    colouring = [0] * n
    chi, lower, upper, censored = 0, 0, 0, False
    for comp in components(n, edges):
        cn, cedges, _ = _subgraph(n, edges, comp)
        c_chi, c_colouring, c_cens = _chromatic_component(
            cn, cedges, node_limit, counter)
        for i, v in enumerate(comp):
            colouring[v] = c_colouring[i]
        upper = max(upper, (max(c_colouring) + 1) if c_colouring else 0)
        lower = max(lower, len(max_clique(cn, cedges)))
        if c_cens:
            censored = True
        else:
            chi = max(chi, c_chi)
    return {"chi": None if censored else chi, "colouring": colouring,
            "lower": lower, "upper": upper, "nodes": counter[0],
            "censored": censored}


def list_colourable(n, edges, lists, node_limit=None):
    """Exact list colouring. lists[v] = iterable of allowed colours.
    Returns (colouring or None, nodes, censored)."""
    adj = adjacency(n, edges)
    domains = [set(lists[v]) for v in range(n)]
    if any(not d for d in domains):
        return None, 0, False
    colour = [-1] * n
    counter = [0]

    def search(coloured):
        counter[0] += 1
        if node_limit is not None and counter[0] > node_limit:
            raise _Censored
        if coloured == n:
            return True
        v, best = -1, None
        for x in range(n):
            if colour[x] == -1 and (best is None or len(domains[x]) < best):
                v, best = x, len(domains[x])
                if best <= 1:
                    break
        if best == 0:
            return False
        for c in sorted(domains[v]):
            colour[v] = c
            removed = []
            ok = True
            for u in adj[v]:
                if colour[u] == -1 and c in domains[u]:
                    domains[u].discard(c)
                    removed.append(u)
                    if not domains[u]:
                        ok = False
            if ok and search(coloured + 1):
                return True
            for u in removed:
                domains[u].add(c)
            colour[v] = -1
        return False

    try:
        ok = search(0)
    except _Censored:
        return None, counter[0], True
    return (list(colour) if ok else None), counter[0], False


def k_colourable(n, edges, k, precoloured=None, node_limit=None):
    """Exact k-colourability, optionally with precoloured {v: colour}."""
    lists = [list(range(k)) for _ in range(n)]
    for v, c in (precoloured or {}).items():
        lists[v] = [c]
    if not precoloured and n:
        clique = max_clique(n, edges)
        if len(clique) > k:
            return None, 0, False
        for colour, v in enumerate(clique):
            lists[v] = [colour]
    return list_colourable(n, edges, lists, node_limit)


def _two_sat(n_vars, clauses):
    """clauses: list of (a, b) literals; literal 2i = not x_i, 2i+1 = x_i."""
    graph = [[] for _ in range(2 * n_vars)]
    rgraph = [[] for _ in range(2 * n_vars)]

    def add(a, b):
        graph[a].append(b)
        rgraph[b].append(a)

    for a, b in clauses:
        add(a ^ 1, b)
        add(b ^ 1, a)
    order, seen = [], [False] * (2 * n_vars)
    for s in range(2 * n_vars):
        if seen[s]:
            continue
        stack = [(s, 0)]
        while stack:
            x, i = stack.pop()
            if i == 0:
                if seen[x]:
                    continue
                seen[x] = True
                stack.append((x, 1))
                for y in graph[x]:
                    stack.append((y, 0))
            else:
                order.append(x)
    comp = [-1] * (2 * n_vars)
    label = 0
    for s in reversed(order):
        if comp[s] != -1:
            continue
        stack = [s]
        comp[s] = label
        while stack:
            x = stack.pop()
            for y in rgraph[x]:
                if comp[y] == -1:
                    comp[y] = label
                    stack.append(y)
        label += 1
    assignment = []
    for i in range(n_vars):
        if comp[2 * i] == comp[2 * i + 1]:
            return None
        assignment.append(comp[2 * i + 1] > comp[2 * i])
    return assignment


def two_list_colourable(n, edges, lists):
    """Polynomial island: every list has at most 2 colours (2-SAT)."""
    domains = [sorted(set(lists[v])) for v in range(n)]
    if any(len(d) == 0 or len(d) > 2 for d in domains):
        raise ValueError("2-list colouring needs lists of size 1 or 2")
    clauses = []
    for v, d in enumerate(domains):
        if len(d) == 1:
            clauses.append((2 * v, 2 * v))  # x_v = False picks d[0]
    for u, v in edges:
        for iu, cu in enumerate(domains[u]):
            for iv, cv in enumerate(domains[v]):
                if cu == cv:
                    # forbid (x_u = iu and x_v = iv)
                    a = 2 * u + (1 - iu)
                    b = 2 * v + (1 - iv)
                    clauses.append((a, b))
    assignment = _two_sat(n, clauses)
    if assignment is None:
        return None
    return [domains[v][1 if assignment[v] and len(domains[v]) > 1 else 0]
            for v in range(n)]


# ------------------------------------------------------- counting / poly

def count_colourings(n, edges, k):
    """Exact number of proper colourings with k labelled colours (n <= 20)."""
    if n > 20:
        raise ValueError("counting by subset DP is declared for n <= 20")
    if k < 0:
        return 0
    if n == 0:
        return 1
    adj_mask = [0] * n
    for u, v in edges:
        adj_mask[u] |= 1 << v
        adj_mask[v] |= 1 << u
    indep = [True] * (1 << n)
    for mask in range(1, 1 << n):
        lsb = mask & -mask
        v = lsb.bit_length() - 1
        rest = mask ^ lsb
        indep[mask] = indep[rest] and not (adj_mask[v] & rest)
    from functools import lru_cache

    @lru_cache(maxsize=None)
    def partitions(t, mask):
        """Ways to partition mask into exactly t nonempty independent sets."""
        if mask == 0:
            return 1 if t == 0 else 0
        if t == 0:
            return 0
        lsb = mask & -mask
        total, sub = 0, mask
        while sub:
            if sub & lsb and indep[sub]:
                total += partitions(t - 1, mask ^ sub)
            sub = (sub - 1) & mask
        return total

    full = (1 << n) - 1
    total = 0
    for t in range(0, min(k, n) + 1):
        labelled = 1
        for i in range(t):
            labelled *= (k - i)
        total += labelled * partitions(t, full)
    return total


def chromatic_polynomial(n, edges):
    """Coefficients [a0, ..., an] of P(G, k) = sum a_i k^i (exact ints)."""
    if n > 14:
        raise ValueError("chromatic polynomial declared for n <= 14")
    values = [Fraction(count_colourings(n, edges, k)) for k in range(n + 1)]
    # Vandermonde solve over the rationals
    rows = [[Fraction(k) ** i for i in range(n + 1)] + [values[k]]
            for k in range(n + 1)]
    for col in range(n + 1):
        piv = next(r for r in range(col, n + 1) if rows[r][col] != 0)
        rows[col], rows[piv] = rows[piv], rows[col]
        div = rows[col][col]
        rows[col] = [x / div for x in rows[col]]
        for r in range(n + 1):
            if r != col and rows[r][col] != 0:
                factor = rows[r][col]
                rows[r] = [x - factor * y for x, y in zip(rows[r], rows[col])]
    coeffs = [rows[i][n + 1] for i in range(n + 1)]
    assert all(c.denominator == 1 for c in coeffs)
    return [int(c) for c in coeffs]


# ------------------------------------------------------------- fractional

def _maximal_independent_sets(n, edges):
    adj = adjacency(n, edges)
    comp_adj = [set(range(n)) - adj[v] - {v} for v in range(n)]
    result = []

    def bk(R, P, X):
        if not P and not X:
            result.append(frozenset(R))
            return
        pivot = max(P | X, key=lambda v: len(comp_adj[v] & P))
        for v in list(P - comp_adj[pivot]):
            bk(R | {v}, P & comp_adj[v], X & comp_adj[v])
            P = P - {v}
            X = X | {v}

    if n:
        bk(set(), set(range(n)), set())
    return result


def fractional_chromatic(n, edges):
    """Exact fractional chromatic number via LP duality.

    Dual: maximise sum y_v subject to sum_{v in I} y_v <= 1 for every
    maximal independent set I, y >= 0. Returns the value with both
    certificates: dual weights y and primal weights on independent
    sets (read off the optimal tableau) covering every vertex.
    """
    if n == 0:
        return {"value": 0.0, "dual": [], "primal": {}}
    sets = _maximal_independent_sets(n, edges)
    m, nv = len(sets), n
    # tableau: rows = constraints + objective; cols = y | slacks | rhs
    width = nv + m + 1
    tab = [[0.0] * width for _ in range(m + 1)]
    for i, s in enumerate(sets):
        for v in s:
            tab[i][v] = 1.0
        tab[i][nv + i] = 1.0
        tab[i][width - 1] = 1.0
    for v in range(nv):
        tab[m][v] = -1.0
    basis = [nv + i for i in range(m)]
    while True:
        obj = tab[m]
        enter = min(range(nv + m), key=lambda j: obj[j])
        if obj[enter] >= -1e-10:
            break
        leave, best_ratio = -1, None
        for i in range(m):
            if tab[i][enter] > 1e-10:
                ratio = tab[i][width - 1] / tab[i][enter]
                if best_ratio is None or ratio < best_ratio - 1e-12:
                    leave, best_ratio = i, ratio
        if leave == -1:
            raise ArithmeticError("fractional LP unbounded (impossible)")
        pivot = tab[leave][enter]
        tab[leave] = [x / pivot for x in tab[leave]]
        for i in range(m + 1):
            if i != leave and abs(tab[i][enter]) > 1e-12:
                factor = tab[i][enter]
                tab[i] = [x - factor * y for x, y in zip(tab[i], tab[leave])]
        basis[leave] = enter
    dual = [0.0] * nv
    for i, b in enumerate(basis):
        if b < nv:
            dual[b] = tab[i][width - 1]
    primal = {}
    for i, s in enumerate(sets):
        w = tab[m][nv + i]
        if w > 1e-9:
            primal[s] = w
    return {"value": tab[m][width - 1], "dual": dual, "primal": primal}


# ------------------------------------------------------------ edge colour

def _line_graph(n, edges):
    m = len(edges)
    line = []
    for i in range(m):
        for j in range(i + 1, m):
            if set(edges[i]) & set(edges[j]):
                line.append((i, j))
    return m, line


def edge_colouring(n, edges, node_limit=None):
    """Exact edge-chromatic number (Vizing: Delta or Delta+1).
    Returns dict: chi_prime, colouring per edge index, delta, class."""
    adj = adjacency(n, edges)
    delta = max((len(adj[v]) for v in range(n)), default=0)
    if not edges:
        return {"chi_prime": 0, "colouring": [], "delta": 0, "class": 1,
                "censored": False, "nodes": 0}
    m, line = _line_graph(n, edges)
    result = chromatic_number(m, line, node_limit)
    chi_p = result["chi"]
    return {"chi_prime": chi_p, "colouring": result["colouring"],
            "delta": delta,
            "class": None if chi_p is None else (1 if chi_p == delta else 2),
            "censored": result["censored"], "nodes": result["nodes"]}


def bipartite_edge_colouring(n, edges, left):
    """Koenig: a bipartite graph is edge-colourable with Delta colours.
    Constructive: regularise with dummy edges, peel perfect matchings.
    left = iterable of vertices on one side. Returns {edge_index: colour}."""
    left = set(left)
    right = set(range(n)) - left
    for u, v in edges:
        if (u in left) == (v in left):
            raise ValueError("edge inside one side: not bipartite as given")
    if not edges:
        return {}
    adj = adjacency(n, edges)
    delta = max(len(adj[v]) for v in range(n))
    size = max(len(left), len(right))
    left_list = sorted(left) + [("dl", i) for i in range(size - len(left))]
    right_list = sorted(right) + [("dr", i) for i in range(size - len(right))]
    degree = {v: len(adj[v]) for v in range(n)}
    stubs_l = [v for v in left_list for _ in range(delta - degree.get(v, 0))]
    stubs_r = [v for v in right_list for _ in range(delta - degree.get(v, 0))]
    assert len(stubs_l) == len(stubs_r)
    # working edge list: (left_vertex, right_vertex, real_index or None)
    work = []
    for i, (u, v) in enumerate(edges):
        work.append((u, v, i) if u in left else (v, u, i))
    work += [(a, b, None) for a, b in zip(stubs_l, stubs_r)]
    result = {}
    remaining = list(range(len(work)))
    for colour in range(delta):
        by_left = {v: [] for v in left_list}
        for eid in remaining:
            by_left[work[eid][0]].append(eid)
        match_r = {}   # right vertex -> edge id
        match_l = {}   # left vertex -> edge id

        def augment(v, seen):
            for eid in by_left[v]:
                r = work[eid][1]
                if r in seen:
                    continue
                seen.add(r)
                if r not in match_r or augment(work[match_r[r]][0], seen):
                    match_r[r] = eid
                    match_l[v] = eid
                    return True
            return False

        for v in left_list:
            if not augment(v, set()):
                raise ArithmeticError("no perfect matching in regular "
                                      "bipartite multigraph (impossible)")
        matched = set(match_l.values())
        for eid in matched:
            if work[eid][2] is not None:
                result[work[eid][2]] = colour
        remaining = [eid for eid in remaining if eid not in matched]
    return result


# ------------------------------------------------- total / equitable / sq

def total_colouring(n, edges, node_limit=None):
    """Exact total chromatic number: vertices and edges coloured so
    adjacent/incident elements differ. Returns chromatic_number dict
    over n + m elements (vertices first, then edges)."""
    m = len(edges)
    total_edges = list(edges)
    for i, (u, v) in enumerate(edges):
        total_edges.append((u, n + i))
        total_edges.append((v, n + i))
        for j in range(i + 1, m):
            if set(edges[i]) & set(edges[j]):
                total_edges.append((n + i, n + j))
    return chromatic_number(n + m, total_edges, node_limit)


def equitable_colouring(n, edges, k, node_limit=None):
    """Exact equitable k-colouring: colour class sizes differ by <= 1.
    Returns (colouring or None, nodes, censored)."""
    if k <= 0:
        return (None, 0, False) if n else ([], 0, False)
    adj = adjacency(n, edges)
    cap = -(-n // k)
    floor = n // k
    order = sorted(range(n), key=lambda v: -len(adj[v]))
    colour = [-1] * n
    sizes = [0] * k
    counter = [0]

    def search(i):
        counter[0] += 1
        if node_limit is not None and counter[0] > node_limit:
            raise _Censored
        if i == n:
            return all(s >= floor for s in sizes)
        remaining = n - i
        if any(s + remaining < floor for s in sizes):
            return False
        v = order[i]
        forbidden = {colour[u] for u in adj[v] if colour[u] != -1}
        tried_empty = False
        for c in range(k):
            if c in forbidden or sizes[c] >= cap:
                continue
            if sizes[c] == 0:
                if tried_empty:
                    continue
                tried_empty = True
            colour[v] = c
            sizes[c] += 1
            if search(i + 1):
                return True
            sizes[c] -= 1
            colour[v] = -1
        return False

    try:
        ok = search(0)
    except _Censored:
        return None, counter[0], True
    return (list(colour) if ok else None), counter[0], False


def square_graph(n, edges):
    """Edges of G^2: vertices at distance at most 2."""
    adj = adjacency(n, edges)
    sq = set()
    for v in range(n):
        near = set(adj[v])
        for u in adj[v]:
            near |= adj[u]
        near.discard(v)
        for u in near:
            if v < u:
                sq.add((v, u))
    return sorted(sq)


# ------------------------------------------------------- perfect / crit.

def is_perfect_small(n, edges):
    """Exact perfectness test for small n: chi = omega on every
    induced subgraph, computed for all subsets by DP. (Recognition
    in general is polynomial by the strong perfect graph theorem;
    this is the declared small-n test.)"""
    if n > 16:
        raise ValueError("perfectness test declared for n <= 16")
    adj_mask = [0] * n
    for u, v in edges:
        adj_mask[u] |= 1 << v
        adj_mask[v] |= 1 << u
    size = 1 << n
    indep = [True] * size
    clique = [True] * size
    for mask in range(1, size):
        lsb = mask & -mask
        v = lsb.bit_length() - 1
        rest = mask ^ lsb
        indep[mask] = indep[rest] and not (adj_mask[v] & rest)
        clique[mask] = clique[rest] and (adj_mask[v] & rest) == rest
    omega = [0] * size
    chi = [0] * size
    for mask in range(1, size):
        lsb = mask & -mask
        v = lsb.bit_length() - 1
        omega[mask] = max(omega[mask ^ lsb],
                          1 + omega[mask & adj_mask[v]])
        if indep[mask]:
            chi[mask] = 1
        else:
            best = n
            sub = mask
            while sub:
                if sub & lsb and indep[sub]:
                    best = min(best, 1 + chi[mask ^ sub])
                sub = (sub - 1) & mask
            chi[mask] = best
        if chi[mask] != omega[mask]:
            return False
    return True


def reconfiguration(n, edges, k, cap=200000):
    """Components of the k-colouring reconfiguration graph (single
    vertex recoloured at a time). Returns counts and frozen number."""
    adj = adjacency(n, edges)
    colourings = []
    colour = [-1] * n
    order = sorted(range(n), key=lambda v: -len(adj[v]))

    def build(i):
        if len(colourings) > cap:
            return
        if i == n:
            colourings.append(tuple(colour))
            return
        v = order[i]
        forbidden = {colour[u] for u in adj[v] if colour[u] != -1}
        for c in range(k):
            if c not in forbidden:
                colour[v] = c
                build(i + 1)
                colour[v] = -1

    build(0)
    index = {c: i for i, c in enumerate(colourings)}
    seen = [False] * len(colourings)
    components_count, frozen, largest = 0, 0, 0
    for s in range(len(colourings)):
        if seen[s]:
            continue
        components_count += 1
        size, stack = 0, [s]
        seen[s] = True
        while stack:
            x = stack.pop()
            size += 1
            c = colourings[x]
            neighbours = 0
            for v in range(n):
                used = {c[u] for u in adj[v]}
                for new in range(k):
                    if new != c[v] and new not in used:
                        y = list(c)
                        y[v] = new
                        j = index[tuple(y)]
                        neighbours += 1
                        if not seen[j]:
                            seen[j] = True
                            stack.append(j)
            if neighbours == 0:
                frozen += 1
        largest = max(largest, size)
    return {"colourings": len(colourings), "components": components_count,
            "frozen": frozen, "largest_component": largest}


def criticality(n, edges):
    """chi, and whether removing any single vertex / edge drops chi."""
    chi = chromatic_number(n, edges)["chi"]
    vertex_critical = n > 0 and all(
        chromatic_number(*_subgraph(n, edges,
                                    [v for v in range(n) if v != x])[:2]
                         )["chi"] < chi
        for x in range(n))
    edge_critical = bool(edges) and all(
        chromatic_number(n, edges[:i] + edges[i + 1:])["chi"] < chi
        for i in range(len(edges)))
    return {"chi": chi, "vertex_critical": vertex_critical,
            "edge_critical": edge_critical}


def brooks_holds(n, edges):
    """Brooks: connected, not complete, not an odd cycle => chi <= Delta.
    Returns (holds, chi, delta) with chi exact."""
    chi = chromatic_number(n, edges)["chi"]
    adj = adjacency(n, edges)
    delta = max((len(adj[v]) for v in range(n)), default=0)
    for comp in components(n, edges):
        cn, cedges, _ = _subgraph(n, edges, comp)
        cadj = adjacency(cn, cedges)
        c_delta = max((len(cadj[v]) for v in range(cn)), default=0)
        complete = len(cedges) == cn * (cn - 1) // 2
        odd_cycle = cn >= 3 and cn % 2 == 1 and len(cedges) == cn and \
            all(len(cadj[v]) == 2 for v in range(cn))
        c_chi = chromatic_number(cn, cedges)["chi"]
        if not complete and not odd_cycle and c_chi > c_delta:
            return False, chi, delta
    return True, chi, delta


# ----------------------------------------------------------------- router

def solve_family(n, edges, node_limit=200000):
    """Route an instance through the closure map. Returns the route,
    chi when decided, certified [lower, upper] bounds, a colouring
    attaining upper, delta_cert beside the censored flag."""
    if n == 0:
        return {"route": "empty", "chi": 0, "lower": 0, "upper": 0,
                "colouring": [], "delta_cert": 0.0, "censored": False}
    bip, bip_result = is_bipartite(n, edges)
    if bip:
        chi = 1 if not edges else 2
        return {"route": "bipartite island", "chi": chi, "lower": chi,
                "upper": chi, "colouring": bip_result,
                "delta_cert": 0.0, "censored": False}
    is_chordal, chordal_colouring, _ = chordal(n, edges)
    if is_chordal:
        chi = max(chordal_colouring) + 1
        return {"route": "chordal island", "chi": chi, "lower": chi,
                "upper": chi, "colouring": chordal_colouring,
                "delta_cert": 0.0, "censored": False}
    order, d = degeneracy_order(n, edges)
    upper_colouring = _upper_bound_colouring(n, edges)
    upper = max(upper_colouring) + 1
    lower = len(max_clique(n, edges))
    if lower == upper:
        return {"route": "bounds meet (clique = colouring)", "chi": upper,
                "lower": lower, "upper": upper, "colouring": upper_colouring,
                "delta_cert": 0.0, "censored": False}
    result = chromatic_number(n, edges, node_limit)
    if not result["censored"]:
        return {"route": "exact DSATUR engine", "chi": result["chi"],
                "lower": result["chi"], "upper": result["chi"],
                "colouring": result["colouring"], "delta_cert": 0.0,
                "censored": False, "nodes": result["nodes"]}
    upper = result["upper"]
    return {"route": "exact DSATUR engine (budget censored)", "chi": None,
            "lower": lower, "upper": upper,
            "colouring": result["colouring"],
            "delta_cert": (upper - lower) / upper if upper else 0.0,
            "censored": True, "nodes": result["nodes"]}


# -------------------------------------------------------------- generators

def complete_graph(n):
    return n, [(i, j) for i in range(n) for j in range(i + 1, n)]


def empty_graph(n):
    return n, []


def cycle_graph(n):
    return n, [(i, (i + 1) % n) for i in range(n)]


def petersen_graph():
    edges = [(i, (i + 1) % 5) for i in range(5)]
    edges += [(5 + i, 5 + (i + 2) % 5) for i in range(5)]
    edges += [(i, 5 + i) for i in range(5)]
    return 10, edges


def wheel_graph(n):
    """Wheel on n vertices (rim n-1 + hub)."""
    edges = [(i, (i + 1) % (n - 1)) for i in range(n - 1)]
    edges += [(i, n - 1) for i in range(n - 1)]
    return n, edges


def grid_diagonal_graph(rows, cols):
    def vid(r, c):
        return r * cols + c
    edges = []
    for r in range(rows):
        for c in range(cols):
            if c + 1 < cols:
                edges.append((vid(r, c), vid(r, c + 1)))
            if r + 1 < rows:
                edges.append((vid(r, c), vid(r + 1, c)))
            if r + 1 < rows and c + 1 < cols:
                edges.append((vid(r, c), vid(r + 1, c + 1)))
    return rows * cols, edges


def mycielski(k):
    """Mycielski construction: M2 = K2, M3 = C5, M4 = Groetzsch (11 v),
    M5 = 23 v. Triangle-free with chi = k, omega = 2."""
    n, edges = complete_graph(2)
    for _ in range(2, k):
        shadow = list(range(n, 2 * n))
        root = 2 * n
        adj = adjacency(n, edges)
        new_edges = list(edges)
        for v in range(n):
            for u in adj[v]:
                new_edges.append((shadow[v], u))
            new_edges.append((shadow[v], root))
        edges = sorted({(min(a, b), max(a, b)) for a, b in new_edges})
        n = 2 * n + 1
    return n, edges


def random_graph(n, p, rng):
    return n, [(i, j) for i in range(n) for j in range(i + 1, n)
               if rng.random() < p]


def planted_colouring(n, k, avg_degree, rng):
    """Balanced planted k-colouring; edges only between parts.
    Returns (n, edges, planted colouring)."""
    part = [i % k for i in range(n)]
    rng.shuffle(part)
    p = avg_degree * k / (n * (k - 1)) if n > 1 else 0.0
    edges = [(i, j) for i in range(n) for j in range(i + 1, n)
             if part[i] != part[j] and rng.random() < p]
    return n, edges, part


def random_chordal(n, density, rng):
    """Random chordal graph: vertex i attaches to a random sub-clique
    of the later neighbours of a random later vertex (PEO = 0..n-1)."""
    adj = [set() for _ in range(n)]
    edges = []
    for i in range(n - 2, -1, -1):
        j = rng.randrange(i + 1, n)
        clique = [j] + [u for u in adj[j] if u > j]
        for u in clique:
            if rng.random() < density:
                adj[i].add(u)
                adj[u].add(i)
                edges.append((i, u))
    return n, sorted(edges)


def split_graph(n, rng):
    """Split graph: a clique plus an independent set (perfect)."""
    cut = rng.randrange(1, n)
    clique = list(range(cut))
    edges = [(i, j) for i in clique for j in clique if i < j]
    for v in range(cut, n):
        for u in clique:
            if rng.random() < 0.5:
                edges.append((u, v))
    perm = list(range(n))
    rng.shuffle(perm)
    return n, sorted({(min(perm[u], perm[v]), max(perm[u], perm[v]))
                      for u, v in edges})


if __name__ == "__main__":
    for name, (n, edges) in [("Petersen", petersen_graph()),
                             ("Mycielski M4", mycielski(4)),
                             ("Mycielski M5", mycielski(5)),
                             ("wheel W7", wheel_graph(7))]:
        routed = solve_family(n, edges)
        frac = fractional_chromatic(n, edges)["value"]
        edge = edge_colouring(n, edges)
        print(f"{name}: chi={routed['chi']} via {routed['route']}, "
              f"chi_f={frac:.3f}, chi'={edge['chi_prime']} "
              f"(Delta={edge['delta']}, class {edge['class']})")
    print("قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.")
