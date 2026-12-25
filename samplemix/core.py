"""Exact arithmetic for sample-aggregation rules in two-player zero-sum games.

Model (self-defined lab version of the setting in arXiv:2612.38412, whose
abstract we read; the paper's five rules and proofs are not reproduced):
an agent draws n i.i.d. samples from a fixed distribution pi over its
actions and must play one of the sampled actions.  A rule maps the sample
multiset (plus its own randomness) to a distribution over sampled actions.

Everything is exact: probabilities and payoffs are Fractions, sample-count
vectors are enumerated with multinomial weights, and linear systems are
solved by exact Gaussian elimination.
"""
from fractions import Fraction as F
from itertools import combinations, permutations
from math import comb


# ---------------------------------------------------------------- games

def matching_pennies():
    return [[F(1), F(-1)], [F(-1), F(1)]]


def rock_paper_scissors():
    return [[F(0), F(-1), F(1)], [F(1), F(0), F(-1)], [F(-1), F(1), F(0)]]


def weighted_duel():
    """3 actions, equilibrium (3/8, 3/8, 1/4), value 0 (checked in tests)."""
    return [[F(0), F(-2), F(3)], [F(2), F(0), F(-3)], [F(-3), F(3), F(0)]]


def cyclic4():
    """4-action cyclic game, equilibrium uniform, value 0."""
    A = [[F(0)] * 4 for _ in range(4)]
    for a in range(4):
        A[a][(a + 1) % 4] = F(-1)
        A[a][(a + 3) % 4] = F(1)
    return A


def dominated_third():
    """Equilibrium support {0,1} only; action 2 is strictly worse."""
    return [[F(1), F(-1), F(2)], [F(-1), F(1), F(2)], [F(-2), F(-2), F(0)]]


def payoff_against(A, x, j):
    return sum(x[a] * A[a][j] for a in range(len(x)))


def exploitability(A, x, value):
    """value - worst column payoff of average play x (opponent knows x)."""
    return value - min(payoff_against(A, x, j) for j in range(len(A[0])))


def check_equilibrium(A, x, value):
    """x is a maximin strategy with the stated value (exact check)."""
    if sum(x) != 1 or any(v < 0 for v in x):
        return False
    if min(payoff_against(A, x, j) for j in range(len(A[0]))) != value:
        return False
    # no column gives the row player more than value against best reply mix:
    # value is the game value iff some column mix caps every row at value;
    # here we only verify the row side plus a supplied column witness check
    # is done by callers that know one.  Row-side alone proves expl == 0
    # relative to the stated value.
    return True


# ------------------------------------------------------- sample enumeration

def count_vectors(n, k):
    if k == 1:
        yield (n,)
        return
    for c in range(n + 1):
        for rest in count_vectors(n - c, k - 1):
            yield (c,) + rest


def multinomial_prob(counts, pi):
    p, rem = F(1), sum(counts)
    for c, q in zip(counts, pi):
        p *= comb(rem, c) * q ** c
        rem -= c
    return p


def support(counts):
    return tuple(a for a, c in enumerate(counts) if c > 0)


# ------------------------------------------------------------------- rules
# A rule takes (counts, pi, n, A) and returns a distribution over actions
# supported on the sampled actions.  A may be None for game-free rules.

def rule_plurality(counts, pi, n, A=None):
    m = max(counts)
    w = [a for a, c in enumerate(counts) if c == m]
    return [F(1, len(w)) if a in w else F(0) for a in range(len(counts))]


def rule_plurality_lex(counts, pi, n, A=None):
    """Plurality with deterministic smallest-index tie-break."""
    m = max(counts)
    w = next(a for a, c in enumerate(counts) if c == m)
    return [F(1) if a == w else F(0) for a in range(len(counts))]


def rule_frequency(counts, pi, n, A=None):
    return [F(c, n) for c in counts]


def rule_first(counts, pi, n, A=None):
    """Play a uniformly random one of the n samples (same average as pi)."""
    return rule_frequency(counts, pi, n, A)


def rule_ranking_uniform(counts, pi, n, A=None):
    """Uniform random priority order; play highest-priority sampled action."""
    k = len(counts)
    x = [F(0)] * k
    for perm in permutations(range(k)):
        for a in perm:
            if counts[a] > 0:
                x[a] += 1
                break
    tot = sum(x)
    return [v / tot for v in x]


def solve_linear(rows, rhs):
    """Exact Gaussian elimination; returns solution list or None."""
    m = len(rows)
    aug = [list(rows[i]) + [rhs[i]] for i in range(m)]
    piv_cols = []
    r = 0
    for c in range(len(rows[0])):
        piv = next((i for i in range(r, m) if aug[i][c] != 0), None)
        if piv is None:
            continue
        aug[r], aug[piv] = aug[piv], aug[r]
        d = aug[r][c]
        aug[r] = [v / d for v in aug[r]]
        for i in range(m):
            if i != r and aug[i][c] != 0:
                f = aug[i][c]
                aug[i] = [v - f * w for v, w in zip(aug[i], aug[r])]
        piv_cols.append(c)
        r += 1
        if r == m:
            break
    for i in range(r, m):
        if all(aug[i][c] == 0 for c in range(len(rows[0]))) and aug[i][-1] != 0:
            return None
    if len(piv_cols) < len(rows[0]):
        return None  # underdetermined: caller enumerates bases instead
    x = [F(0)] * len(rows[0])
    for i, c in enumerate(piv_cols):
        x[c] = aug[i][-1]
    return x


_RESTRICTED_CACHE = {}


def restricted_equilibrium(A, rows):
    key = (tuple(tuple(r) for r in A), tuple(rows))
    if key in _RESTRICTED_CACHE:
        return _RESTRICTED_CACHE[key]
    out = _restricted_equilibrium_uncached(A, rows)
    _RESTRICTED_CACHE[key] = out
    return out


def _restricted_equilibrium_uncached(A, rows):
    """Maximin strategy of the row player restricted to `rows` (exact).

    Support enumeration: equal-size row/column supports, indifference
    equations, feasibility check; pure strategies included as size 1.
    Returns (strategy over all actions, restricted value).
    """
    k, cols = len(A), len(A[0])
    best = None
    for size in range(1, min(len(rows), cols) + 1):
        for R in combinations(rows, size):
            for C in combinations(range(cols), size):
                # unknowns x_R (size) and v; equations: payoff vs each
                # column in C equals v, sum x = 1  -> size+1 eqs, size+1 unk
                mat, rhs = [], []
                for j in C:
                    mat.append([A[a][j] for a in R] + [F(-1)])
                    rhs.append(F(0))
                mat.append([F(1)] * size + [F(0)])
                rhs.append(F(1))
                sol = solve_linear(mat, rhs)
                if sol is None:
                    continue
                xr, v = sol[:size], sol[size]
                if any(t < 0 for t in xr):
                    continue
                x = [F(0)] * k
                for a, t in zip(R, xr):
                    x[a] = t
                if min(payoff_against(A, x, j) for j in range(cols)) < v:
                    continue
                if best is None or v > best[1]:
                    best = (x, v)
    if best is None:
        raise ValueError("no restricted equilibrium found")
    return best


def rule_restricted(counts, pi, n, A):
    """Solve the game restricted to sampled actions, play its equilibrium."""
    x, _ = restricted_equilibrium(A, support(counts))
    return x


RULES = {
    "plurality": rule_plurality,
    "plurality_lex": rule_plurality_lex,
    "frequency": rule_frequency,
    "ranking_uniform": rule_ranking_uniform,
    "restricted": rule_restricted,
}


def average_play(rule, pi, n, A=None):
    """Exact average mixed strategy of a rule over i.i.d. samples."""
    k = len(pi)
    x = [F(0)] * k
    for counts in count_vectors(n, k):
        p = multinomial_prob(counts, pi)
        if p == 0:
            continue
        dist = rule(counts, pi, n, A)
        for a in range(k):
            x[a] += p * dist[a]
    return x


def exploitability_sees_samples(rule, pi, n, A, value):
    """Opponent sees the realised samples before best-responding."""
    total = F(0)
    for counts in count_vectors(n, len(pi)):
        p = multinomial_prob(counts, pi)
        if p == 0:
            continue
        dist = rule(counts, pi, n, A)
        total += p * exploitability(A, dist, value)
    return total


# ------------------------------------------- reachable set and budget n*

def subsets(k):
    for mask in range(1, 1 << k):
        yield tuple(a for a in range(k) if mask >> a & 1)


def reachable_slack(x, pi, n):
    """min over nonempty B of x(B) - pi(B)^n; >= 0 iff x is reachable
    by some rule playing sampled actions (characterisation in abstract)."""
    worst, arg = None, None
    for B in subsets(len(pi)):
        if len(B) == len(pi):
            continue  # full set is always exactly tight
        slack = sum(x[a] for a in B) - sum(pi[a] for a in B) ** n
        if worst is None or slack < worst:
            worst, arg = slack, B
    return worst, arg


def min_budget(x_star, pi, cap=100000):
    """Least n with x*(B) >= pi(B)^n for all B, or None if impossible
    (some B with x*(B) == 0 < pi(B)) / beyond cap.  Returns (n, binding B
    at n-1) where binding is the most violated set just below budget."""
    for B in subsets(len(pi)):
        if sum(x_star[a] for a in B) == 0 and sum(pi[a] for a in B) > 0:
            return None, B
    # incremental powers pi(B)^n to avoid recomputing huge Fractions
    data = [(B, sum(x_star[a] for a in B), sum(pi[a] for a in B))
            for B in subsets(len(pi))]
    powers = [F(1)] * len(data)
    prev_binding = None
    for n in range(1, cap + 1):
        powers = [p * data[i][2] for i, p in enumerate(powers)]
        violated = [(data[i][1] - powers[i], data[i][0])
                    for i in range(len(data)) if powers[i] > data[i][1]]
        if not violated:
            return n, prev_binding
        prev_binding = min(violated)[1]
    return None, None


def _solve_float(rows, rhs):
    m = len(rows)
    aug = [list(rows[i]) + [rhs[i]] for i in range(m)]
    for c in range(m):
        piv = max(range(c, m), key=lambda i: abs(aug[i][c]))
        if abs(aug[piv][c]) < 1e-12:
            return None
        aug[c], aug[piv] = aug[piv], aug[c]
        d = aug[c][c]
        aug[c] = [v / d for v in aug[c]]
        for i in range(m):
            if i != c and aug[i][c] != 0:
                f = aug[i][c]
                aug[i] = [v - f * w for v, w in zip(aug[i], aug[c])]
    return [aug[i][-1] for i in range(m)]


# ------------------------------------------------------- tuned ranking LP

def ranking_play_prob(perm, pi, n):
    """P(play each action) under a fixed priority order `perm`:
    a is played iff a is sampled and no earlier action is sampled."""
    k = len(pi)
    x = [F(0)] * k
    before = F(0)
    for a in perm:
        x[a] = (1 - before) ** n - (1 - before - pi[a]) ** n
        before += pi[a]
    return x


def tuned_ranking(pi, n, x_target):
    """Find a distribution q over priority orders whose average play is
    exactly x_target, by exact basis enumeration.  Returns dict
    perm -> q (positive entries) or None if infeasible for rankings."""
    k = len(pi)
    perms = list(permutations(range(k)))
    cols = [ranking_play_prob(p, pi, n) for p in perms]
    # equations: play probs for actions 0..k-2 and sum q = 1 (k equations)
    basis_size = k
    for basis in combinations(range(len(perms)), basis_size):
        # float prefilter: skip bases whose float solution is clearly
        # infeasible; surviving bases are still solved and checked exact
        fmat = [[float(cols[i][a]) for i in basis] for a in range(k - 1)]
        fmat.append([1.0] * basis_size)
        frhs = [float(x_target[a]) for a in range(k - 1)] + [1.0]
        fsol = _solve_float(fmat, frhs)
        if fsol is None or min(fsol) < -1e-9:
            continue
        mat, rhs = [], []
        for a in range(k - 1):
            mat.append([cols[i][a] for i in basis])
            rhs.append(x_target[a])
        mat.append([F(1)] * basis_size)
        rhs.append(F(1))
        sol = solve_linear(mat, rhs)
        if sol is None or any(t < 0 for t in sol):
            continue
        q = {perms[i]: t for i, t in zip(basis, sol) if t > 0}
        # verify full target including last action
        x = [sum(q[p] * ranking_play_prob(p, pi, n)[a] for p in q)
             for a in range(k)]
        if x == list(x_target):
            return q
    return None


# ------------------------------------------------------- correlated samples

def shock_all_in_prob(pi_B, n, rho):
    """Common-shock samples: with prob rho all n samples equal one draw,
    else i.i.d.  P(all samples in B) = rho*pi(B) + (1-rho)*pi(B)^n, a
    lower bound on x(B) for any rule playing sampled actions."""
    return rho * pi_B + (1 - rho) * pi_B ** n


def min_budget_shock(x_star, pi, rho, cap=100000):
    data = [(B, sum(x_star[a] for a in B), sum(pi[a] for a in B))
            for B in subsets(len(pi))]
    for B, xb, pb in data:
        # limit of shock bound is rho*pi(B), approached from above when
        # 0 < pi(B) < 1 and rho < 1: equality in the limit is not enough
        if xb < rho * pb or (xb == rho * pb and 0 < pb < 1 and rho < 1):
            return None, B
    powers = [F(1)] * len(data)
    for n in range(1, cap + 1):
        powers = [p * data[i][2] for i, p in enumerate(powers)]
        if all(data[i][1] >= rho * data[i][2] + (1 - rho) * powers[i]
               for i in range(len(data))):
            return n, None
    return None, None


def average_play_shock(rule, pi, n, rho, A=None):
    """Average play under common-shock sampling (exact mixture)."""
    k = len(pi)
    x_iid = average_play(rule, pi, n, A)
    x_shock = [F(0)] * k
    for a in range(k):
        counts = tuple(n if b == a else 0 for b in range(k))
        dist = rule(counts, pi, n, A)
        for b in range(k):
            x_shock[b] += pi[a] * dist[b]
    return [rho * x_shock[a] + (1 - rho) * x_iid[a] for a in range(k)]
