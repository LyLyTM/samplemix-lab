import unittest
from fractions import Fraction as F

from samplemix.core import (
    RULES, average_play, average_play_shock, check_equilibrium, cyclic4,
    dominated_third, exploitability, exploitability_sees_samples,
    matching_pennies, min_budget, min_budget_shock, multinomial_prob,
    count_vectors, reachable_slack, restricted_equilibrium,
    rock_paper_scissors, rule_frequency, rule_plurality, rule_ranking_uniform,
    rule_restricted, tuned_ranking, weighted_duel,
)

MP_PI = (F(9, 10), F(1, 10))
RPS_PI = (F(1, 2), F(1, 3), F(1, 6))


class TestGames(unittest.TestCase):
    def test_equilibria(self):
        self.assertTrue(check_equilibrium(matching_pennies(), [F(1, 2)] * 2, F(0)))
        self.assertTrue(check_equilibrium(rock_paper_scissors(), [F(1, 3)] * 3, F(0)))
        self.assertTrue(check_equilibrium(weighted_duel(),
                                          [F(3, 8), F(3, 8), F(1, 4)], F(0)))
        self.assertTrue(check_equilibrium(cyclic4(), [F(1, 4)] * 4, F(0)))
        self.assertTrue(check_equilibrium(dominated_third(),
                                          [F(1, 2), F(1, 2), F(0)], F(0)))

    def test_restricted_equilibrium(self):
        A = rock_paper_scissors()
        x, v = restricted_equilibrium(A, (0, 1, 2))
        self.assertEqual(x, [F(1, 3)] * 3)
        self.assertEqual(v, F(0))
        x, v = restricted_equilibrium(A, (0, 1))
        self.assertEqual(v, F(-1, 3))  # x=(1/3,2/3,0): cols give 2/3,-1/3,-1/3
        x, v = restricted_equilibrium(matching_pennies(), (0,))
        self.assertEqual((x, v), ([F(1), F(0)], F(-1)))


class TestSampling(unittest.TestCase):
    def test_multinomial_sums_to_one(self):
        for pi, n in [(MP_PI, 7), (RPS_PI, 9)]:
            total = sum(multinomial_prob(c, pi)
                        for c in count_vectors(n, len(pi)))
            self.assertEqual(total, F(1))

    def test_frequency_average_is_pi(self):
        for n in range(1, 10):
            self.assertEqual(average_play(rule_frequency, RPS_PI, n),
                             list(RPS_PI))

    def test_plurality_worsens_mp(self):
        A = matching_pennies()
        expl = [exploitability(A, average_play(rule_plurality, MP_PI, n), F(0))
                for n in range(1, 17)]
        self.assertEqual(expl[0], F(4, 5))
        self.assertTrue(all(b >= a for a, b in zip(expl, expl[1:])))
        self.assertGreater(expl[-1], F(99, 100))

    def test_ranking_improves_mp(self):
        A = matching_pennies()
        expl = [exploitability(A, average_play(rule_ranking_uniform, MP_PI, n), F(0))
                for n in range(1, 17)]
        self.assertTrue(all(b <= a for a, b in zip(expl, expl[1:])))
        self.assertLess(expl[-1], expl[0] / 4)

    def test_restricted_equals_uniform_ranking_mp(self):
        # both depend only on the sampled support, identically
        A = matching_pennies()
        for n in range(1, 13):
            self.assertEqual(average_play(rule_restricted, MP_PI, n, A),
                             average_play(rule_ranking_uniform, MP_PI, n, A))
            self.assertEqual(
                exploitability_sees_samples(rule_restricted, MP_PI, n, A, F(0)),
                exploitability_sees_samples(rule_ranking_uniform, MP_PI, n, A, F(0)))

    def test_sees_at_least_model(self):
        A = weighted_duel()
        pi = (F(1, 10), F(3, 10), F(3, 5))
        for rule in RULES.values():
            for n in range(1, 10):
                model = exploitability(A, average_play(rule, pi, n, A), F(0))
                sees = exploitability_sees_samples(rule, pi, n, A, F(0))
                self.assertGreaterEqual(sees, model)


class TestReachableAndBudget(unittest.TestCase):
    def test_rules_satisfy_reachable_constraints(self):
        A = rock_paper_scissors()
        for rule in RULES.values():
            for n in range(1, 9):
                x = average_play(rule, RPS_PI, n, A)
                slack, _ = reachable_slack(x, RPS_PI, n)
                self.assertGreaterEqual(slack, 0)

    def test_min_budget_mp(self):
        self.assertEqual(min_budget([F(1, 2)] * 2, MP_PI), (7, (0,)))
        self.assertEqual(min_budget([F(1, 2)] * 2, (F(99, 100), F(1, 100)))[0], 69)
        self.assertEqual(min_budget([F(1, 2)] * 2, (F(1, 2), F(1, 2)))[0], 1)

    def test_min_budget_rps_binding_pair(self):
        n, binding = min_budget([F(1, 3)] * 3, RPS_PI)
        self.assertEqual(n, 3)
        self.assertEqual(binding, (0, 1))  # pair constraint, not singleton

    def test_support_mismatch_impossible(self):
        n, B = min_budget([F(1, 2), F(1, 2), F(0)], (F(1, 3),) * 3)
        self.assertIsNone(n)
        self.assertEqual(B, (2,))

    def test_zero_pi_action_needed_impossible(self):
        # equilibrium needs action 2 but pi never samples it
        n, B = min_budget([F(1, 3)] * 3, (F(1, 2), F(1, 2), F(0)))
        self.assertIsNone(n)


class TestTunedRanking(unittest.TestCase):
    def test_feasible_exactly_from_budget(self):
        cases = [(MP_PI, [F(1, 2)] * 2), (RPS_PI, [F(1, 3)] * 3),
                 ((F(2, 5), F(3, 10), F(1, 5), F(1, 10)), [F(1, 4)] * 4)]
        for pi, xs in cases:
            ns, _ = min_budget(xs, pi)
            self.assertIsNone(tuned_ranking(pi, ns - 1, xs))
            q = tuned_ranking(pi, ns, xs)
            self.assertIsNotNone(q)
            self.assertEqual(sum(q.values()), F(1))

    def test_uniform_ranking_not_equilibrium_at_budget(self):
        A = matching_pennies()
        x = average_play(rule_ranking_uniform, MP_PI, 7)
        self.assertGreater(exploitability(A, x, F(0)), F(2, 5))


class TestShock(unittest.TestCase):
    def test_shock_budget(self):
        xs = [F(1, 2)] * 2
        self.assertEqual(min_budget_shock(xs, MP_PI, F(0))[0], 7)
        self.assertEqual(min_budget_shock(xs, MP_PI, F(1, 4))[0], 10)
        self.assertEqual(min_budget_shock(xs, MP_PI, F(1, 2))[0], 22)
        # rho >= 5/9: limit rho*pi({0}) >= 1/2, equilibrium unreachable
        self.assertIsNone(min_budget_shock(xs, MP_PI, F(5, 9))[0])
        self.assertIsNone(min_budget_shock(xs, MP_PI, F(3, 5))[0])

    def test_shock_average_play_rho1(self):
        A = matching_pennies()
        x = average_play_shock(rule_plurality, MP_PI, 8, F(1), A)
        self.assertEqual(x, list(MP_PI))  # all samples equal one draw


class TestDominated(unittest.TestCase):
    def test_restricted_decays_geometrically(self):
        A, pi = dominated_third(), (F(1, 3),) * 3
        for n in [1, 2, 3, 5, 8]:
            e = exploitability(A, average_play(rule_restricted, pi, n, A), F(0))
            self.assertEqual(e, F(2, 3 ** n))

    def test_plurality_stuck(self):
        A, pi = dominated_third(), (F(1, 3),) * 3
        for n in [1, 2, 3, 5, 8, 12]:
            e = exploitability(A, average_play(rule_plurality, pi, n, A), F(0))
            self.assertEqual(e, F(2, 3))


if __name__ == "__main__":
    unittest.main()
