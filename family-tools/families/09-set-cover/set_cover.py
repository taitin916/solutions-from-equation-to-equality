#!/usr/bin/env python3
"""Set Cover family — one working tool.

Closure map in one paragraph: minimum-cost set cover is NP-hard in
general, and so are its decision, exact-cover, hitting-set,
maximum-coverage, partial-cover and multicover cells. The polynomial
islands are interval sets (DP), laminar families (DP), set size at
most 1 and frequency 1 (forced), and a small universe (subset DP).
This tool classifies the instance, routes it to its island when it
has one, and otherwise solves it exactly with a branch-and-bound
engine (branch on an uncovered element, packing + dual lower bounds,
essential/dominated reductions). Approximation cells never travel
alone: greedy returns a lower-bound certificate beside its cover.

Standard library only. Costs must be non-negative numbers.

Library use:
    from set_cover import SetCover
    sc = SetCover(universe=[0,1,2], sets=[[0,1],[1,2],[0,2]], costs=[3,3,4])
    sc.min_cost()          -> dict(cost, cover, route, ...)
    sc.decision(k=2)       -> dict(feasible, cover, ...)
    sc.exact_cover()       -> dict(feasible, cost, cover, ...)
    sc.max_coverage(k=2)   -> dict(covered, cover, ...)
    sc.partial(t=2)        -> dict(cost, cover, covered, ...)
    sc.multicover(r=2)     -> dict(cost, cover, ...)
    sc.count_covers()      -> int
    sc.count_min_covers()  -> dict(count, cost)
    sc.greedy()            -> dict(cost, cover, lower_bound, ratio_bound)
    sc.classify()          -> structure report + chosen route

    hitting_set(sets_to_hit, element_costs) -> dict(cost, elements)

CLI use:
    python3 set_cover.py instance.json
    instance.json: {"universe": [...], "sets": [[...], ...],
                    "costs": [...], "mode": "min_cost",
                    "k": 2, "budget": 10, "t": 5, "r": 2}
    modes: min_cost, decision, exact_cover, max_coverage, partial,
           multicover, count_covers, count_min_covers, greedy,
           classify, hitting_set
    For hitting_set the JSON is {"sets": [[...], ...],
    "element_costs": {"a": 3, ...}, "mode": "hitting_set"}.
"""
import json
import math
import sys
from functools import lru_cache

INF = float("inf")


def _bits(mask):
    while mask:
        b = mask & -mask
        yield b.bit_length() - 1
        mask ^= b


class SetCover:
    def __init__(self, universe, sets, costs=None):
        self.universe = list(universe)
        self.index = {e: i for i, e in enumerate(self.universe)}
        if len(self.index) != len(self.universe):
            raise ValueError("universe has duplicate elements")
        self.n = len(self.universe)
        self.full = (1 << self.n) - 1
        self.sets = [list(s) for s in sets]
        self.m = len(self.sets)
        self.costs = [1] * self.m if costs is None else list(costs)
        if len(self.costs) != self.m:
            raise ValueError("costs length must match sets")
        if any(c < 0 for c in self.costs):
            raise ValueError("costs must be non-negative")
        self.masks = []
        for s in self.sets:
            mask = 0
            for e in s:
                if e not in self.index:
                    raise ValueError(f"element {e!r} not in universe")
                mask |= 1 << self.index[e]
            self.masks.append(mask)
        self.sizes = [bin(mask).count("1") for mask in self.masks]
        self.union = 0
        for mask in self.masks:
            self.union |= mask
        # element -> sets containing it
        self.by_element = [[] for _ in range(self.n)]
        for j, mask in enumerate(self.masks):
            for i in _bits(mask):
                self.by_element[i].append(j)

    # ---------- structure ----------
    def is_interval(self):
        """Every set consecutive in the given universe order."""
        for mask in self.masks:
            if mask == 0:
                continue
            lo = (mask & -mask).bit_length() - 1
            hi = mask.bit_length() - 1
            if mask != ((1 << (hi - lo + 1)) - 1) << lo:
                return False
        return True

    def is_laminar(self):
        # Two sets cross iff some element lies in both while neither
        # contains the other; so per element, the sets containing it
        # must form a chain under inclusion.
        size_of = dict(zip(self.masks, self.sizes))
        for i in range(self.n):
            chain = sorted({self.masks[j] for j in self.by_element[i]},
                           key=lambda mask: size_of[mask])
            for a, b in zip(chain, chain[1:]):
                if a & ~b:
                    return False
        return True

    def classify(self):
        sizes = [bin(mask).count("1") for mask in self.masks]
        freqs = [len(v) for v in self.by_element]
        seen = {}
        duplicates = 0
        for mask in self.masks:
            if mask in seen:
                duplicates += 1
            seen[mask] = True
        dominated = len(self._dominated()) if self.m <= 700 else None
        essential = sum(1 for v in self.by_element if len(v) == 1)
        interval = self.is_interval()
        laminar = self.is_laminar()
        if self.union != self.full:
            route = "infeasible"
        elif interval:
            route = "interval-dp"
        elif laminar:
            route = "laminar-dp"
        elif self.n <= 20 and self.m <= 400:
            route = "subset-dp"
        else:
            route = "branch-and-bound"
        return {
            "n": self.n, "m": self.m,
            "max_set_size": max(sizes, default=0),
            "max_frequency": max(freqs, default=0),
            "interval": interval, "laminar": laminar,
            "duplicates": duplicates, "dominated_sets": dominated,
            "essential_elements": essential,
            "empty_sets": sum(1 for mask in self.masks if mask == 0),
            "zero_cost_sets": sum(1 for c in self.costs if c == 0),
            "feasible": self.union == self.full,
            "uncoverable": [self.universe[i] for i in _bits(self.full & ~self.union)],
            "route": route,
        }

    def _dominated(self):
        """Set j is dominated if some i covers a superset at no more cost
        (ties broken by index so exactly one of two identical sets stays)."""
        dom = set()
        for j in range(self.m):
            for i in range(self.m):
                if i == j or self.masks[j] & ~self.masks[i]:
                    continue
                if self.costs[i] < self.costs[j] or (
                    self.costs[i] == self.costs[j]
                    and (self.masks[i] != self.masks[j] or i < j)
                ):
                    dom.add(j)
                    break
        return dom

    # ---------- lower bounds / certificates ----------
    def packing_lower_bound(self, uncovered=None):
        """Greedy maximal set of pairwise-incompatible uncovered elements
        (no single set covers two of them): each needs its own set, so the
        sum of the cheapest covering set per packed element is a bound."""
        if uncovered is None:
            uncovered = self.full
        remaining = uncovered
        bound = 0
        packed = []
        # cheapest-first order tends to pack more elements
        order = sorted(_bits(uncovered),
                       key=lambda i: min((self.costs[j] for j in self.by_element[i]),
                                         default=INF))
        for i in order:
            if not (remaining >> i) & 1:
                continue
            if not self.by_element[i]:
                return INF, packed
            bound += min(self.costs[j] for j in self.by_element[i])
            packed.append(i)
            # remove every element that shares a set with i
            kill = 0
            for j in self.by_element[i]:
                kill |= self.masks[j]
            remaining &= ~kill
        return bound, packed

    def dual_lower_bound(self, uncovered=None):
        """Fractional packing: raise a dual weight on uncovered elements
        until some covering set is tight. Any such weight vector with
        sum_{i in S} y_i <= cost(S) for all S bounds OPT from below."""
        if uncovered is None:
            uncovered = self.full
        residual = list(self.costs)
        total = 0.0
        # rarest elements first: they constrain the dual least wastefully
        order = sorted(_bits(uncovered), key=lambda i: len(self.by_element[i]))
        for i in order:
            if not self.by_element[i]:
                return INF
            raise_by = min(residual[j] for j in self.by_element[i])
            if raise_by <= 0:
                continue
            total += raise_by
            for j in self.by_element[i]:
                residual[j] -= raise_by
        return total

    def lower_bound(self, uncovered=None):
        return max(self.packing_lower_bound(uncovered)[0],
                   self.dual_lower_bound(uncovered))

    # ---------- greedy + certificate ----------
    def greedy(self):
        if self.union != self.full:
            return {"feasible": False, "cost": None, "cover": None,
                    "lower_bound": None, "ratio_bound": None,
                    "uncoverable": [self.universe[i]
                                     for i in _bits(self.full & ~self.union)]}
        import heapq
        uncovered = self.full
        cover = []
        cost = 0
        gain = [bin(mask).count("1") for mask in self.masks]
        heap = [(self.costs[j] / gain[j], j) for j in range(self.m) if gain[j]]
        heapq.heapify(heap)
        while uncovered:
            key, j = heapq.heappop(heap)
            if gain[j] == 0:
                continue
            if key != self.costs[j] / gain[j]:
                heapq.heappush(heap, (self.costs[j] / gain[j], j))
                continue
            new_mask = self.masks[j] & uncovered
            cover.append(j)
            cost += self.costs[j]
            uncovered &= ~self.masks[j]
            for i in _bits(new_mask):
                for other in self.by_element[i]:
                    gain[other] -= 1
        d = max((bin(mask).count("1") for mask in self.masks), default=1)
        h_d = sum(1.0 / t for t in range(1, d + 1)) if d else 1.0
        # dual fitting: element prices / H_d are dual feasible, so
        # cost / H_d bounds OPT; packing/dual bounds may be stronger
        lb = max(cost / h_d if h_d else cost, self.lower_bound())
        return {"feasible": True, "cost": cost, "cover": cover,
                "lower_bound": lb,
                "ratio_bound": (cost / lb if lb > 0 else 1.0),
                "harmonic_bound": h_d}

    def _prune_redundant(self, cover):
        cover = list(cover)
        changed = True
        while changed:
            changed = False
            for j in list(cover):
                rest = 0
                for k in cover:
                    if k != j:
                        rest |= self.masks[k]
                if rest == self.full:
                    cover.remove(j)
                    changed = True
        return cover

    # ---------- exact routes ----------
    def _interval_dp(self):
        # f(i) = min cost to cover elements i..n-1; a set covering i is
        # an interval, so it covers i..r for its right end r.
        covering = [[] for _ in range(self.n)]
        for j, mask in enumerate(self.masks):
            if mask:
                lo = (mask & -mask).bit_length() - 1
                hi = mask.bit_length() - 1
                for i in range(lo, hi + 1):
                    covering[i].append((j, hi))
        choice = [None] * (self.n + 1)
        f = [INF] * (self.n + 1)
        f[self.n] = 0
        for i in range(self.n - 1, -1, -1):
            for j, hi in covering[i]:
                val = self.costs[j] + f[hi + 1]
                if val < f[i]:
                    f[i] = val
                    choice[i] = (j, hi)
        if f[0] == INF:
            return None
        cover, i = [], 0
        while i < self.n:
            j, hi = choice[i]
            cover.append(j)
            i = hi + 1
        return f[0], cover

    def _laminar_dp(self):
        # dedupe: cheapest set per mask, nodes numbered for speed
        cheapest = {}
        for j, mask in enumerate(self.masks):
            if mask and (mask not in cheapest
                         or self.costs[j] < self.costs[cheapest[mask]]):
                cheapest[mask] = j
        nodes = sorted(cheapest, key=lambda mask: bin(mask).count("1"))
        node_of = {mask: t for t, mask in enumerate(nodes)}
        sizes = [bin(mask).count("1") for mask in nodes]
        children = [[] for _ in nodes]
        parent = [-1] * len(nodes)
        for t, mask in enumerate(nodes):
            # a strict superset must contain mask's first element, so
            # only sets through that element are candidates
            first = (mask & -mask).bit_length() - 1
            best_p = -1
            for j in self.by_element[first]:
                o = self.masks[j]
                if o != mask and mask & ~o == 0:
                    p = node_of[o]
                    if best_p < 0 or sizes[p] < sizes[best_p]:
                        best_p = p
            if best_p >= 0:
                parent[t] = best_p
                children[best_p].append(t)
        roots = [t for t in range(len(nodes)) if parent[t] < 0]

        sys.setrecursionlimit(max(10000, self.n * 4 + 100))

        @lru_cache(maxsize=None)
        def solve(t):
            """(cost, cover tuple) to cover node t from inside it."""
            j = cheapest[nodes[t]]
            best = (self.costs[j], (j,))
            child_union = 0
            total, cover = 0, []
            for c in children[t]:
                child_union |= nodes[c]
                cc, cv = solve(c)
                total += cc
                cover.extend(cv)
            private = nodes[t] & ~child_union
            if not private and total < best[0]:
                best = (total, tuple(cover))
            return best

        total, cover = 0, []
        covered = 0
        for r in roots:
            covered |= nodes[r]
            cc, cv = solve(r)
            total += cc
            cover.extend(cv)
        if covered != self.full:
            return None
        return total, cover

    def _subset_dp(self):
        size = 1 << self.n
        dp = [INF] * size
        dp[0] = 0
        pred = [None] * size  # mask -> (set taken, previous mask)
        usable = [j for j in range(self.m) if self.masks[j]]
        for mask in range(size):
            if dp[mask] == INF:
                continue
            for j in usable:
                nm = mask | self.masks[j]
                if dp[mask] + self.costs[j] < dp[nm]:
                    dp[nm] = dp[mask] + self.costs[j]
                    pred[nm] = (j, mask)
        if dp[self.full] == INF:
            return None
        cover, mask = [], self.full
        while mask:
            j, mask = pred[mask]
            cover.append(j)
        return dp[self.full], cover

    def _branch_and_bound(self):
        greedy = self.greedy()
        best_cost = greedy["cost"]
        best_cover = self._prune_redundant(greedy["cover"])
        best_cost = sum(self.costs[j] for j in best_cover)
        dominated = self._dominated()
        allowed = [j for j in range(self.m)
                   if self.masks[j] and j not in dominated]
        allowed_set = set(allowed)
        by_el = [[j for j in self.by_element[i] if j in allowed_set]
                 for i in range(self.n)]
        nodes = [0]

        def search(uncovered, cost_so_far, chosen):
            nonlocal best_cost, best_cover
            nodes[0] += 1
            if uncovered == 0:
                if cost_so_far < best_cost:
                    best_cost = cost_so_far
                    best_cover = list(chosen)
                return
            if cost_so_far + self.lower_bound(uncovered) >= best_cost:
                return
            # branch on the uncovered element with fewest covering sets
            i = min(_bits(uncovered), key=lambda e: len(by_el[e]))
            cands = sorted(by_el[i],
                           key=lambda j: self.costs[j] /
                           max(1, bin(self.masks[j] & uncovered).count("1")))
            for j in cands:
                chosen.append(j)
                search(uncovered & ~self.masks[j],
                       cost_so_far + self.costs[j], chosen)
                chosen.pop()

        search(self.full, 0, [])
        return best_cost, best_cover, nodes[0]

    def min_cost(self):
        info = self.classify()
        if not info["feasible"]:
            return {"feasible": False, "cost": None, "cover": None,
                    "route": "infeasible",
                    "uncoverable": info["uncoverable"]}
        if self.n == 0:
            return {"feasible": True, "cost": 0, "cover": [],
                    "route": info["route"]}
        route = info["route"]
        nodes = None
        if route == "interval-dp":
            cost, cover = self._interval_dp()
        elif route == "laminar-dp":
            cost, cover = self._laminar_dp()
        elif route == "subset-dp":
            cost, cover = self._subset_dp()
        else:
            cost, cover, nodes = self._branch_and_bound()
        return {"feasible": True, "cost": cost, "cover": cover,
                "route": route, "nodes": nodes,
                "lower_bound": self.lower_bound()}

    # ---------- decision / parameterized ----------
    def decision(self, k=None, budget=None):
        """Cover with at most k sets, or within budget. Small k is
        decided by branching on an element (bounded search tree);
        budget goes through the exact optimum."""
        if k is not None and budget is None:
            if self.union != self.full:
                return {"feasible": False, "cover": None, "route": "infeasible"}
            found = []

            def search(uncovered, depth_left, chosen):
                if found:
                    return True
                if uncovered == 0:
                    found.extend(chosen)
                    return True
                if depth_left == 0:
                    return False
                # unit-cost packing bound: packed elements need distinct sets
                unit = SetCover.__new__(SetCover)
                unit.__dict__.update(self.__dict__)
                unit.costs = [1] * self.m
                if unit.packing_lower_bound(uncovered)[0] > depth_left:
                    return False
                i = min(_bits(uncovered),
                        key=lambda e: len(self.by_element[e]))
                for j in self.by_element[i]:
                    chosen.append(j)
                    if search(uncovered & ~self.masks[j],
                              depth_left - 1, chosen):
                        return True
                    chosen.pop()
                return False

            ok = search(self.full, k, [])
            return {"feasible": ok, "cover": list(found) if ok else None,
                    "route": "parameterized-branching"}
        opt = self.min_cost()
        limit = budget if budget is not None else INF
        if k is not None:  # both given: one cover meeting both lines
            if not opt["feasible"] or opt["cost"] > limit:
                return {"feasible": False, "cover": None,
                        "route": opt["route"]}
            found = []

            def search2(uncovered, depth_left, spent, chosen):
                if found:
                    return True
                if uncovered == 0:
                    if spent > limit:
                        return False
                    found.extend(chosen)
                    return True
                if depth_left == 0 or spent > limit:
                    return False
                if spent + self.lower_bound(uncovered) > limit:
                    return False
                i = min(_bits(uncovered),
                        key=lambda e: len(self.by_element[e]))
                for j in self.by_element[i]:
                    chosen.append(j)
                    if search2(uncovered & ~self.masks[j], depth_left - 1,
                               spent + self.costs[j], chosen):
                        return True
                    chosen.pop()
                return False

            ok = search2(self.full, k, 0, [])
            return {"feasible": ok, "cover": list(found) if ok else None,
                    "route": "parameterized-branching"}
        ok = opt["feasible"] and opt["cost"] <= limit
        return {"feasible": bool(ok), "cover": opt["cover"] if ok else None,
                "route": opt["route"]}

    # ---------- exact cover ----------
    def exact_cover(self):
        """Minimum-cost subfamily partitioning the universe, or infeasible."""
        best = [INF, None]

        def search(uncovered, cost_so_far, chosen):
            if cost_so_far >= best[0]:
                return
            if uncovered == 0:
                best[0] = cost_so_far
                best[1] = list(chosen)
                return
            i = min(_bits(uncovered), key=lambda e: len(self.by_element[e]))
            for j in self.by_element[i]:
                if self.masks[j] & ~uncovered == 0:
                    chosen.append(j)
                    search(uncovered & ~self.masks[j],
                           cost_so_far + self.costs[j], chosen)
                    chosen.pop()

        search(self.full, 0, [])
        if best[1] is None:
            return {"feasible": False, "cost": None, "cover": None,
                    "route": "exact-cover-branching"}
        return {"feasible": True, "cost": best[0], "cover": best[1],
                "route": "exact-cover-branching"}

    # ---------- maximum coverage ----------
    def max_coverage(self, k=None, budget=None):
        """Exact: most elements coverable with at most k sets (or within
        budget). Branch include/exclude with a union bound."""
        order = sorted(range(self.m),
                       key=lambda j: -bin(self.masks[j]).count("1"))
        suffix_union = [0] * (self.m + 1)
        for t in range(self.m - 1, -1, -1):
            suffix_union[t] = suffix_union[t + 1] | self.masks[order[t]]
        best = [-1, None]

        def search(t, covered, used, spent, chosen):
            potential = bin(covered | suffix_union[t]).count("1")
            if potential <= best[0]:
                return
            if t == self.m:
                c = bin(covered).count("1")
                if c > best[0]:
                    best[0], best[1] = c, list(chosen)
                return
            j = order[t]
            can_take = (k is None or used < k) and \
                       (budget is None or spent + self.costs[j] <= budget)
            if can_take:
                chosen.append(j)
                search(t + 1, covered | self.masks[j], used + 1,
                       spent + self.costs[j], chosen)
                chosen.pop()
            search(t + 1, covered, used, spent, chosen)

        search(0, 0, 0, 0, [])
        return {"covered": best[0], "cover": best[1],
                "route": "max-coverage-branch-and-bound"}

    def max_coverage_greedy(self, k):
        covered, chosen = 0, []
        for _ in range(min(k, self.m)):
            best_j, best_gain = None, -1
            for j in range(self.m):
                if j in chosen:
                    continue
                gain = bin(self.masks[j] & ~covered).count("1")
                if gain > best_gain:
                    best_j, best_gain = j, gain
            if best_j is None or best_gain == 0:
                break
            chosen.append(best_j)
            covered |= self.masks[best_j]
        return {"covered": bin(covered).count("1"), "cover": chosen,
                "route": "max-coverage-greedy"}

    # ---------- partial cover ----------
    def partial(self, t):
        """Minimum cost to cover at least t elements."""
        if t <= 0:
            return {"feasible": True, "cost": 0, "cover": [], "covered": 0,
                    "route": "partial-branching"}
        if bin(self.union).count("1") < t:
            return {"feasible": False, "cost": None, "cover": None,
                    "covered": bin(self.union).count("1"),
                    "route": "infeasible"}
        best = [INF, None]

        def search(covered, abandoned, cost_so_far, chosen):
            if cost_so_far >= best[0]:
                return
            have = bin(covered).count("1")
            if have >= t:
                best[0], best[1] = cost_so_far, list(chosen)
                return
            undecided = self.full & ~covered & ~abandoned
            if have + bin(undecided).count("1") < t:
                return
            i = next(_bits(undecided))
            # cover i: branch over sets containing it
            for j in self.by_element[i]:
                chosen.append(j)
                search(covered | self.masks[j], abandoned,
                       cost_so_far + self.costs[j], chosen)
                chosen.pop()
            # or abandon i
            search(covered, abandoned | (1 << i), cost_so_far, chosen)

        search(0, 0, 0, [])
        covered_mask = 0
        for j in best[1]:
            covered_mask |= self.masks[j]
        return {"feasible": True, "cost": best[0], "cover": best[1],
                "covered": bin(covered_mask).count("1"),
                "route": "partial-branching"}

    # ---------- multicover ----------
    def multicover(self, r):
        """Minimum cost so every element is covered at least r times
        (each set taken at most once)."""
        if any(len(v) < r for v in self.by_element):
            return {"feasible": False, "cost": None, "cover": None,
                    "route": "infeasible"}
        demand = [r] * self.n
        best = [INF, None]
        # greedy upper bound
        greedy_cover, d = [], list(demand)
        while any(x > 0 for x in d):
            best_j, best_key = None, None
            for j in range(self.m):
                if j in greedy_cover:
                    continue
                gain = sum(1 for i in _bits(self.masks[j]) if d[i] > 0)
                if gain and (best_key is None
                             or self.costs[j] / gain < best_key):
                    best_j, best_key = j, self.costs[j] / gain
            greedy_cover.append(best_j)
            for i in _bits(self.masks[best_j]):
                d[i] -= 1
        best[0] = sum(self.costs[j] for j in greedy_cover)
        best[1] = list(greedy_cover)

        def search(demand_left, cost_so_far, chosen, used):
            if cost_so_far >= best[0]:
                return
            needy = [i for i in range(self.n) if demand_left[i] > 0]
            if not needy:
                best[0], best[1] = cost_so_far, list(chosen)
                return
            i = min(needy, key=lambda e: len(self.by_element[e]))
            for j in self.by_element[i]:
                if j in used:
                    continue
                nd = list(demand_left)
                for e in _bits(self.masks[j]):
                    nd[e] -= 1
                chosen.append(j)
                used.add(j)
                search(nd, cost_so_far + self.costs[j], chosen, used)
                used.discard(j)
                chosen.pop()

        search(demand, 0, [], set())
        return {"feasible": True, "cost": best[0], "cover": best[1],
                "route": "multicover-branching"}

    # ---------- counting ----------
    def count_covers(self):
        """Number of subfamilies covering the universe.
        Inclusion-exclusion over the universe when n <= 20, else
        enumeration over subfamilies when m <= 24."""
        if self.n <= 20:
            total = 0
            for x in range(1 << self.n):
                disjoint = sum(1 for mask in self.masks if mask & x == 0)
                term = 1 << disjoint
                total += -term if bin(x).count("1") % 2 else term
            return total
        if self.m > 24:
            raise ValueError("counting needs n <= 20 or m <= 24")
        count = 0
        for sub in range(1 << self.m):
            u = 0
            for j in _bits(sub):
                u |= self.masks[j]
            if u == self.full:
                count += 1
        return count

    def count_min_covers(self):
        """Number of minimum-cost covers, with the optimum.
        Subset DP when n <= 20, else enumeration when m <= 24."""
        if self.union != self.full:
            return {"count": 0, "cost": None}
        if self.n <= 20:
            size = 1 << self.n
            dp = [INF] * size
            ways = [0] * size
            dp[0], ways[0] = 0, 1
            # count subfamilies by their union: iterate sets outer loop
            # (0/1 knapsack over masks) so each subfamily counts once
            for j in range(self.m):
                if not self.masks[j]:
                    continue
                ndp, nways = list(dp), list(ways)
                for mask in range(size):
                    if dp[mask] == INF:
                        continue
                    nm = mask | self.masks[j]
                    val = dp[mask] + self.costs[j]
                    if val < ndp[nm]:
                        ndp[nm], nways[nm] = val, ways[mask]
                    elif val == ndp[nm]:
                        nways[nm] += ways[mask]
                dp, ways = ndp, nways
            # only zero-cost empty sets may join a minimum cover freely
            empty = sum(1 for j, mask in enumerate(self.masks)
                        if mask == 0 and self.costs[j] == 0)
            return {"count": ways[self.full] * (1 << empty),
                    "cost": dp[self.full]}
        if self.m > 24:
            raise ValueError("counting needs n <= 20 or m <= 24")
        best, count = INF, 0
        for sub in range(1 << self.m):
            u, c = 0, 0
            for j in _bits(sub):
                u |= self.masks[j]
                c += self.costs[j]
            if u == self.full:
                if c < best:
                    best, count = c, 1
                elif c == best:
                    count += 1
        return {"count": count, "cost": best}


def hitting_set(sets_to_hit, element_costs=None):
    """Minimum-cost set of elements hitting every given set: the dual
    of set cover, solved by transposing the instance."""
    elements = sorted({e for s in sets_to_hit for e in s}, key=repr)
    costs = None
    if element_costs is not None:
        costs = [element_costs[e] for e in elements]
    # universe = the sets to hit; each element covers the sets it lies in
    transposed = [[t for t, s in enumerate(sets_to_hit) if e in s]
                  for e in elements]
    sc = SetCover(list(range(len(sets_to_hit))), transposed, costs)
    res = sc.min_cost()
    if not res["feasible"]:
        return {"feasible": False, "cost": None, "elements": None,
                "route": "hitting-set-dual"}
    return {"feasible": True, "cost": res["cost"],
            "elements": [elements[j] for j in res["cover"]],
            "route": "hitting-set-dual via " + res["route"]}


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    with open(argv[1], encoding="utf-8") as fh:
        spec = json.load(fh)
    mode = spec.get("mode", "min_cost")
    if mode == "hitting_set":
        ec = spec.get("element_costs")
        if ec is not None:
            ec = {k: v for k, v in ec.items()}
            # JSON keys are strings; element identity follows the sets
            sample = {e for s in spec["sets"] for e in s}
            if sample and not isinstance(next(iter(sample)), str):
                ec = {type(next(iter(sample)))(k): v for k, v in ec.items()}
        print(json.dumps(hitting_set(spec["sets"], ec), ensure_ascii=False))
        return 0
    sc = SetCover(spec["universe"], spec["sets"], spec.get("costs"))
    if mode == "min_cost":
        out = sc.min_cost()
    elif mode == "decision":
        out = sc.decision(k=spec.get("k"), budget=spec.get("budget"))
    elif mode == "exact_cover":
        out = sc.exact_cover()
    elif mode == "max_coverage":
        out = sc.max_coverage(k=spec.get("k"), budget=spec.get("budget"))
    elif mode == "partial":
        out = sc.partial(spec["t"])
    elif mode == "multicover":
        out = sc.multicover(spec["r"])
    elif mode == "count_covers":
        out = {"count": sc.count_covers()}
    elif mode == "count_min_covers":
        out = sc.count_min_covers()
    elif mode == "greedy":
        out = sc.greedy()
    elif mode == "classify":
        out = sc.classify()
    else:
        print(f"unknown mode {mode!r}")
        return 2
    print(json.dumps(out, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
