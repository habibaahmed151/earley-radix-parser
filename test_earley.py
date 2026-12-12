"""Unit tests (standard library only): python -m unittest -v"""
import random
import unittest

from earley_radix import (CASES, G_EPS, G_TABLE2, build_tries, find_nullable,
                          make_phrase_grammar, radix_earley, standard_earley)


class TestNullable(unittest.TestCase):
    def test_epsilon_grammar(self):
        self.assertEqual(find_nullable(G_EPS), {"A", "B"})

    def test_no_epsilon(self):
        self.assertEqual(find_nullable({"S": [["a"]]}), set())


class TestTree(unittest.TestCase):
    def test_prefix_sharing(self):
        root = build_tries(G_TABLE2)["S"]
        self.assertEqual(set(root.children), {"black", "red"})          # 5 rules, 2 branches
        self.assertEqual(set(root.children["black"].children), {"hair", "car"})
        nodes = 0
        stack = [root]
        while stack:
            n = stack.pop()
            for c in n.children.values():
                nodes += 1
                stack.append(c)
        self.assertEqual(nodes, 5)                                       # 9 symbols -> 5 nodes


class TestKnownCases(unittest.TestCase):
    def test_cases(self):
        for name, g, toks, expected in CASES:
            with self.subTest(name):
                self.assertEqual(standard_earley(g, toks)[0], expected)
                self.assertEqual(radix_earley(g, toks)[0], expected)

    def test_radix_uses_fewer_items(self):
        _, std = standard_earley(G_TABLE2, ["black", "car"])
        _, rad = radix_earley(G_TABLE2, ["black", "car"])
        self.assertLess(rad, std)


class TestRandomAgreement(unittest.TestCase):
    """Both parsers must always agree (random grammars incl. epsilon-rules)."""
    def test_random(self):
        rnd = random.Random(7)
        nts, ts = ["S", "A", "B"], ["a", "b"]
        for _ in range(300):
            g = {nt: [[rnd.choice(nts + ts) for _ in range(rnd.randint(0, 3))]
                      for _ in range(rnd.randint(1, 3))] for nt in nts}
            toks = [rnd.choice(ts) for _ in range(rnd.randint(0, 5))]
            self.assertEqual(standard_earley(g, toks)[0], radix_earley(g, toks)[0], (g, toks))

    def test_phrase_grammar_accepts_its_rules(self):
        g, rules = make_phrase_grammar(200)
        for r in rules[:20]:
            self.assertTrue(radix_earley(g, r)[0])
            self.assertFalse(radix_earley(g, r + ["zzz"])[0])


if __name__ == "__main__":
    unittest.main()
