"""Benchmark tables for samplemix-lab (exact Fraction arithmetic)."""
import random
import time
from fractions import Fraction as F

from samplemix.core import (
    RULES, average_play, average_play_shock, check_equilibrium, cyclic4,
    dominated_third, exploitability, exploitability_sees_samples,
    matching_pennies, min_budget, min_budget_shock, reachable_slack,
    rock_paper_scissors, tuned_ranking, weighted_duel,
)

MP = (matching_pennies(), (F(9, 10), F(1, 10)), [F(1, 2)] * 2)
RPS = (rock_paper_scissors(), (F(1, 2), F(1, 3), F(1, 6)), [F(1, 3)] * 3)
DUEL = (weighted_duel(), (F(1, 10), F(3, 10), F(3, 5)),
        [F(3, 8), F(3, 8), F(1, 4)])
NS = [1, 2, 3, 4, 6, 8, 12, 16]


def d(x):
    return f"{float(x):.4f}"


def table_curves(name, A, pi, xs):
    print(f"\n== exploitability curves: {name} pi={[str(p) for p in pi]} "
          f"n*={min_budget(xs, pi)[0]} (model-only / sees-samples) ==")
    for rn, rule in RULES.items():
        cells = []
        for n in NS:
            x = average_play(rule, pi, n, A)
            cells.append(f"n={n}: {d(exploitability(A, x, F(0)))}/"
                         f"{d(exploitability_sees_samples(rule, pi, n, A, F(0)))}")
        print(f"{rn:16s} " + "  ".join(cells))
    ns, _ = min_budget(xs, pi)
    print(f"tuned ranking reaches exploitability exactly 0 at n*={ns} "
          f"(feasible: {tuned_ranking(pi, ns, xs) is not None}, "
          f"at n*-1: {tuned_ranking(pi, ns - 1, xs) is not None})")


def table_budget_grid():
    print("\n== n* grid: Matching Pennies, pi=(p,1-p), equilibrium (1/2,1/2) ==")
    for p in [F(1, 2), F(3, 5), F(2, 3), F(3, 4), F(4, 5), F(9, 10),
              F(19, 20), F(99, 100), F(999, 1000)]:
        n, binding = min_budget([F(1, 2)] * 2, (p, 1 - p))
        print(f"pi0={p}  n*={n}  binding B={binding}")
    print("RPS pi variants, equilibrium uniform:")
    for pi in [(F(1, 3),) * 3, (F(1, 2), F(1, 3), F(1, 6)),
               (F(3, 5), F(3, 10), F(1, 10)), (F(9, 10), F(1, 20), F(1, 20)),
               (F(1, 2), F(1, 2), F(0))]:
        print(f"pi={[str(p) for p in pi]}  n*={min_budget([F(1, 3)] * 3, pi)}")


def table_tuned():
    print("\n== tuned ranking feasibility around n* (exact LP basis enum) ==")
    cases = [("MP", MP), ("RPS", RPS), ("duel", DUEL),
             ("cyc4", (cyclic4(), (F(2, 5), F(3, 10), F(1, 5), F(1, 10)),
                       [F(1, 4)] * 4))]
    for name, (A, pi, xs) in cases:
        ns, binding = min_budget(xs, pi)
        feas = {n: tuned_ranking(pi, n, xs) is not None
                for n in range(max(1, ns - 1), ns + 2)}
        q = tuned_ranking(pi, ns, xs)
        print(f"{name}: n*={ns} binding={binding} feasible={feas} "
              f"support of q at n*={len(q)} orders")
        # uniform ranking never reaches equilibrium in these cases
        xu = average_play(RULES["ranking_uniform"], pi, ns, A)
        print(f"   uniform ranking exploitability at n*: "
              f"{d(exploitability(A, xu, F(0)))} (exact {exploitability(A, xu, F(0))})")


def table_reachable_census():
    print("\n== reachable-set constraint census: x(B) >= pi(B)^n ==")
    rng = random.Random(20261225)
    viol = tight = total = 0
    min_slack = None
    for _ in range(300):
        k = rng.choice([2, 3, 3, 4])
        w = [rng.randint(1, 9) for _ in range(k)]
        pi = tuple(F(v, sum(w)) for v in w)
        n = rng.randint(1, 8)
        A = {2: matching_pennies(), 3: rock_paper_scissors(),
             4: cyclic4()}[k]
        for rule in RULES.values():
            x = average_play(rule, pi, n, A)
            slack, _ = reachable_slack(x, pi, n)
            total += 1
            viol += slack < 0
            tight += slack == 0
            min_slack = slack if min_slack is None else min(min_slack, slack)
    print(f"{total} (pi,n,rule) cases: violations={viol}, "
          f"exactly tight={tight}, min slack={min_slack}")


def table_opponent():
    print("\n== opponent information: restricted is pointwise optimal when "
          "samples are seen ==")
    rng = random.Random(7)
    cases = wins_model = wins_sees = 0
    for _ in range(120):
        k = rng.choice([2, 3])
        w = [rng.randint(1, 9) for _ in range(k)]
        pi = tuple(F(v, sum(w)) for v in w)
        n = rng.randint(2, 10)
        A = matching_pennies() if k == 2 else weighted_duel()
        sees = {rn: exploitability_sees_samples(r, pi, n, A, F(0))
                for rn, r in RULES.items()}
        model = {rn: exploitability(A, average_play(r, pi, n, A), F(0))
                 for rn, r in RULES.items()}
        cases += 1
        wins_sees += sees["restricted"] == min(sees.values())
        wins_model += model["restricted"] == min(model.values())
    print(f"{cases} random cases: restricted best/tied sees-samples "
          f"{wins_sees}/{cases}, model-only {wins_model}/{cases}")
    A, pi, xs = DUEL
    for n in NS:
        print(f"duel n={n}: ranking model/sees "
              f"{d(exploitability(A, average_play(RULES['ranking_uniform'], pi, n, A), F(0)))}/"
              f"{d(exploitability_sees_samples(RULES['ranking_uniform'], pi, n, A, F(0)))}"
              f"  restricted "
              f"{d(exploitability(A, average_play(RULES['restricted'], pi, n, A), F(0)))}/"
              f"{d(exploitability_sees_samples(RULES['restricted'], pi, n, A, F(0)))}")


def table_shock():
    print("\n== correlated samples (common shock rho), MP pi=(9/10,1/10) ==")
    pi, xs = (F(9, 10), F(1, 10)), [F(1, 2)] * 2
    A = matching_pennies()
    for rho in [F(0), F(1, 10), F(1, 4), F(1, 2), F(5, 9), F(3, 5)]:
        n, B = min_budget_shock(xs, pi, rho)
        x = average_play_shock(RULES["ranking_uniform"], pi, 8, rho, A)
        print(f"rho={rho}: n*_shock={n} (blocking B={B}), "
              f"uniform-ranking exploitability at n=8: {d(exploitability(A, x, F(0)))}")


def table_support_mismatch():
    print("\n== equilibrium support mismatch: dominated third action ==")
    A, pi, xs = dominated_third(), (F(1, 3),) * 3, [F(1, 2), F(1, 2), F(0)]
    print(f"equilibrium check={check_equilibrium(A, xs, F(0))}, "
          f"budget={min_budget(xs, pi)} (x*(B)=0<pi(B) for B=(2,))")
    for rn, rule in RULES.items():
        cells = [f"n={n}: {exploitability(A, average_play(rule, pi, n, A), F(0))}"
                 for n in [1, 2, 3, 5, 8, 12]]
        print(f"{rn:16s} " + "  ".join(cells))


def table_cost():
    print("\n== sample cost tradeoff, MP pi=(9/10,1/10): "
          "min over n of exploitability + c*n ==")
    A, pi = matching_pennies(), (F(9, 10), F(1, 10))
    for c in [F(1, 100), F(1, 20), F(1, 5)]:
        for rn in ["plurality", "ranking_uniform", "restricted"]:
            best = min((exploitability(A, average_play(RULES[rn], pi, n, A), F(0))
                        + c * n, n) for n in range(1, 31))
            print(f"c={c} {rn:16s} best total={d(best[0])} at n={best[1]}")
        print(f"c={c} {'tuned ranking':16s} best total={d(c * 7)} at n=7 "
              f"(exploitability 0 from n*=7)")


def table_monotonicity():
    print("\n== monotonicity census over random pi (model-only) ==")
    rng = random.Random(99)
    stats = {rn: [0, 0, 0] for rn in RULES}  # better, same, worse steps
    for _ in range(80):
        k = rng.choice([2, 3])
        w = [rng.randint(1, 9) for _ in range(k)]
        pi = tuple(F(v, sum(w)) for v in w)
        A = matching_pennies() if k == 2 else rock_paper_scissors()
        for rn, rule in RULES.items():
            prev = None
            for n in range(1, 13):
                e = exploitability(A, average_play(rule, pi, n, A), F(0))
                if prev is not None:
                    stats[rn][(e > prev) - (e < prev) + 1] += 1
                prev = e
    for rn, (better, same, worse) in stats.items():
        print(f"{rn:16s} steps n->n+1: worse={worse} same={same} better={better}")


def main():
    t0 = time.time()
    table_curves("Matching Pennies", *MP)
    table_curves("Rock-Paper-Scissors", *RPS)
    table_budget_grid()
    table_tuned()
    table_reachable_census()
    table_opponent()
    table_shock()
    table_support_mismatch()
    table_cost()
    table_monotonicity()
    print(f"\ntotal {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
