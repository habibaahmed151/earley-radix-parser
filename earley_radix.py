"""
Modified Earley parser (radix-tree / trie rule storage) -- CS311 project.

Paper: Polat, Selcuk-Simsek, Cicekli, "A Modified Earley Parser for Huge
Natural Language Grammars", Research in Computing Science 117 (2016), pp. 23-35.

What is implemented
  1. standard_earley()  : textbook Earley recognizer (rules kept in lists)
                          + Aycock-Horspool fix for epsilon rules.
  2. radix_earley()     : modified recognizer. The RHS of all rules of a
                          nonterminal are stored in a prefix tree; one chart
                          item = (nonterminal, tree node, origin), so rules
                          that share a prefix share ONE item (paper, Sec. 3.3).
  3. find_nullable()    : preprocessing step (paper, Fig. 2, part i).
  4. tests + benchmark  : python earley_radix.py --tests / --demo / --bench

Grammar format: dict  {"S": [["a", "S", "b"], []], ...}
  - keys are nonterminals, every other symbol is a terminal
  - [] is an epsilon rule

Simplifications vs. the paper: Python (paper: Java); recognizer only (no
translation output); the tree is an uncompressed trie (a radix tree without
path compression, same prefix sharing); synthetic grammars are used instead of
the authors' English-Turkish EBMT rules (not available).
"""
import random
import sys
import time


# ----------------------------------------------------------------------------
# Preprocessing: nullable nonterminals (paper Fig. 2, part i)
# ----------------------------------------------------------------------------
def find_nullable(grammar):
    """Return the set of nonterminals A with A =>* epsilon (fixed point)."""
    nullable = set()
    changed = True
    while changed:
        changed = False
        for lhs, rules in grammar.items():
            if lhs in nullable:
                continue
            for rhs in rules:
                # terminals can never be empty, so they fail this test at once
                if all(sym in nullable for sym in rhs):
                    nullable.add(lhs)
                    changed = True
                    break
    return nullable


# ----------------------------------------------------------------------------
# Standard Earley (list representation)
# ----------------------------------------------------------------------------
def standard_earley(grammar, tokens, start="S"):
    """Standard Earley recognizer. Item = (lhs, rule_index, dot, origin).
    Returns (accepted, total_items_created)."""
    nullable = find_nullable(grammar)
    n = len(tokens)
    chart = [[] for _ in range(n + 1)]
    seen = [set() for _ in range(n + 1)]

    def add(i, item):
        if item not in seen[i]:
            seen[i].add(item)
            chart[i].append(item)

    for r in range(len(grammar[start])):
        add(0, (start, r, 0, 0))

    for i in range(n + 1):
        k = 0
        while k < len(chart[i]):
            lhs, r, dot, origin = chart[i][k]
            k += 1
            rhs = grammar[lhs][r]
            if dot < len(rhs):
                sym = rhs[dot]
                if sym in grammar:                       # PREDICTOR
                    for r2 in range(len(grammar[sym])):
                        add(i, (sym, r2, 0, i))
                    if sym in nullable:                  # Aycock-Horspool fix
                        add(i, (lhs, r, dot + 1, origin))
                elif i < n and tokens[i] == sym:         # SCANNER
                    add(i + 1, (lhs, r, dot + 1, origin))
            else:                                        # COMPLETER
                for (p, pr, pd, po) in list(chart[origin]):
                    prhs = grammar[p][pr]
                    if pd < len(prhs) and prhs[pd] == lhs:
                        add(i, (p, pr, pd + 1, po))

    accepted = any(lhs == start and dot == len(grammar[lhs][r]) and o == 0
                   for (lhs, r, dot, o) in chart[n])
    return accepted, sum(len(c) for c in chart)


# ----------------------------------------------------------------------------
# Modified Earley (prefix tree representation)
# ----------------------------------------------------------------------------
class TrieNode:
    """Node of the rule tree. A node = 'dot position shared by all rules
    having the same prefix'."""
    __slots__ = ("children", "is_end")

    def __init__(self):
        self.children = {}     # symbol -> TrieNode
        self.is_end = False    # some rule ends exactly here


def build_tries(grammar):
    """One tree per nonterminal; every RHS is inserted symbol by symbol."""
    tries = {}
    for lhs, rules in grammar.items():
        root = TrieNode()
        for rhs in rules:
            node = root
            for sym in rhs:
                node = node.children.setdefault(sym, TrieNode())
            node.is_end = True
        tries[lhs] = root
    return tries


def radix_earley(grammar, tokens, start="S", tries=None):
    """Earley recognizer over rule trees. Item = (lhs, node, origin).
    Returns (accepted, total_items_created)."""
    if tries is None:
        tries = build_tries(grammar)
    nullable = find_nullable(grammar)
    n = len(tokens)
    chart = [[] for _ in range(n + 1)]
    seen = [set() for _ in range(n + 1)]

    def add(i, item):
        if item not in seen[i]:
            seen[i].add(item)
            chart[i].append(item)

    add(0, (start, tries[start], 0))

    for i in range(n + 1):
        k = 0
        while k < len(chart[i]):
            lhs, node, origin = chart[i][k]
            k += 1
            for sym, child in node.children.items():
                if sym in grammar:                       # PREDICTOR
                    add(i, (sym, tries[sym], i))         # ONE item for all rules
                    if sym in nullable:
                        add(i, (lhs, child, origin))
                elif i < n and tokens[i] == sym:         # SCANNER
                    add(i + 1, (lhs, child, origin))
            if node.is_end:                              # COMPLETER
                for (p, pnode, po) in list(chart[origin]):
                    nxt = pnode.children.get(lhs)
                    if nxt is not None:
                        add(i, (p, nxt, po))

    accepted = any(lhs == start and node.is_end and o == 0
                   for (lhs, node, o) in chart[n])
    return accepted, sum(len(c) for c in chart)


# ----------------------------------------------------------------------------
# Test grammars and tests
# ----------------------------------------------------------------------------
G_PARENS = {"S": [["(", "S", ")", "S"], []]}                 # balanced ( )
G_LEFTREC = {"S": [["S", "+", "a"], ["a"]]}                  # left recursion
G_AMBIG = {"S": [["S", "+", "S"], ["a"]]}                    # ambiguous
G_EPS = {"S": [["A", "B", "c"]], "A": [["a"], []], "B": [["A"], ["b"]]}
G_TABLE2 = {"S": [["black"], ["red"], ["black", "hair"], ["black", "car"],
                  ["black", "car", "comes"]]}                # paper Table 2

CASES = [  # (name, grammar, tokens, expected)
    ("parens ok", G_PARENS, list("(()())"), True),
    ("parens empty", G_PARENS, [], True),
    ("parens bad", G_PARENS, list("(()"), False),
    ("left-recursion ok", G_LEFTREC, "a + a + a".split(), True),
    ("left-recursion bad", G_LEFTREC, "a + + a".split(), False),
    ("ambiguous ok", G_AMBIG, "a + a + a + a".split(), True),
    ("epsilon: only c", G_EPS, ["c"], True),
    ("epsilon: a b c", G_EPS, "a b c".split(), True),
    ("epsilon: b c", G_EPS, "b c".split(), True),
    ("epsilon: a a c", G_EPS, "a a c".split(), True),
    ("epsilon: b b c", G_EPS, "b b c".split(), False),
    ("paper Table 2: black car", G_TABLE2, "black car".split(), True),
    ("paper Table 2: black car comes", G_TABLE2, "black car comes".split(), True),
    ("paper Table 2: red car", G_TABLE2, "red car".split(), False),
]


def run_tests():
    ok = True
    print(f"{'test':34}{'expected':>9}{'standard':>9}{'radix':>7}  items(std/radix)")
    for name, g, toks, exp in CASES:
        s, si = standard_earley(g, toks)
        r, ri = radix_earley(g, toks)
        good = (s == exp) and (r == exp)
        ok &= good
        print(f"{name:34}{str(exp):>9}{str(s):>9}{str(r):>7}  {si}/{ri}  "
              f"{'PASS' if good else 'FAIL'}")
    print("ALL TESTS PASSED" if ok else "SOME TESTS FAILED")
    return ok


# ----------------------------------------------------------------------------
# Benchmark: grammar of phrase rules  S -> w1 w2 ... wk  (like the paper)
# ----------------------------------------------------------------------------
def make_phrase_grammar(num_rules, vocab=60, max_len=6, seed=1):
    rnd = random.Random(seed)
    words = [f"w{i}" for i in range(vocab)]
    rules = set()
    while len(rules) < num_rules:
        k = rnd.randint(1, max_len)
        rules.add(tuple(rnd.choice(words) for _ in range(k)))
    rules = [list(r) for r in sorted(rules)]
    return {"S": rules}, rules


def run_benchmark(sizes=(100, 300, 1000, 3000)):
    print(f"{'rules':>7}{'std time(s)':>13}{'radix time(s)':>15}"
          f"{'std items':>11}{'radix items':>13}")
    for size in sizes:
        g, rules = make_phrase_grammar(size)
        # input = a sentence that wraps one rule inside S -> S S ... is not
        # in this grammar, so we parse one full rule (always in the language)
        toks = rules[len(rules) // 2]
        t0 = time.perf_counter()
        a, si = standard_earley(g, toks)
        t1 = time.perf_counter()
        tries = build_tries(g)                  # built once, as in the paper
        t2 = time.perf_counter()
        b, ri = radix_earley(g, toks, tries=tries)
        t3 = time.perf_counter()
        assert a and b
        print(f"{size:>7}{t1 - t0:>13.4f}{t3 - t2:>15.4f}{si:>11}{ri:>13}")


def run_demo():
    print("Paper Fig. 3 example: grammar of Table 2, input 'black car'")
    ok, items = radix_earley(G_TABLE2, ["black", "car"])
    print("accepted:", ok, "| chart items:", items)
    print("nullable set of epsilon grammar:", sorted(find_nullable(G_EPS)))


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "--tests"
    if arg == "--tests":
        sys.exit(0 if run_tests() else 1)
    elif arg == "--demo":
        run_demo()
    elif arg == "--bench":
        run_benchmark()
    else:
        print("usage: python earley_radix.py [--tests | --demo | --bench]")
