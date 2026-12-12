# Modified Earley Parser (radix-tree rule storage) in Python

CS311: Introduction to Theoretical Computer Science, Individual Final Project (Phase 2)

Author: Habiba Ahmed Mohamed (Student ID 24030124)

## Paper

S. Polat, M. Selcuk-Simsek, I. Cicekli, **"A Modified Earley Parser for Huge Natural Language Grammars"**,
*Research in Computing Science* 117 (2016), pp. 23-35, Hacettepe University.
Link / DOI: https://doi.org/10.13053/rcs-117-1-2

## Problem

Earley's algorithm parses **any** context-free grammar (left recursion, ambiguity, epsilon-rules), but its running
time depends on the number of rules `R`. The authors measure `O(R^2 N^3)` for the standard parser, which is too slow for
natural-language grammars with hundreds of thousands of rules.

## What the paper proposes (and what is implemented)

| Paper idea | Where in the code |
|---|---|
| Nullable nonterminals computed once (Aycock-Horspool, Fig. 2 part i) | `find_nullable()` |
| Modified PREDICTOR: if `B` is nullable also advance the dot over `B` (Fig. 2 part ii) | predictor step in both parsers |
| No look-ahead (LR(0)-style parser) | neither parser uses look-ahead |
| Rules stored in a radix tree; one chart item per shared prefix (Sec. 3.3, Fig. 3) | `build_tries()`, `radix_earley()` |
| Baseline: standard Earley with rules in lists | `standard_earley()` |

In `radix_earley()` a chart item is `(nonterminal, tree_node, origin)`. A tree node stands for "the dot position shared
by every rule with the same prefix", so PREDICT adds **one** item instead of one per rule, SCAN follows a child pointer
and COMPLETE fires when `node.is_end` is true.

## How to run

Python 3.8+ and the standard library only (`requirements.txt` is included but lists no external packages).

```bash
python earley_radix.py --tests     # 14 known cases, both parsers must agree
python earley_radix.py --demo      # the paper's "black car" example (Table 2 / Fig. 3)
python earley_radix.py --bench     # standard vs radix-tree on phrase grammars
python -m unittest -v              # 7 unit tests (incl. 300 random grammars)
```

Use it from your own code:

```python
from earley_radix import radix_earley
grammar = {"S": [["a", "S", "b"], []]}          # keys = nonterminals, [] = epsilon rule
accepted, items = radix_earley(grammar, list("aabb"))
print(accepted, items)                           # True <number of chart items>
```

## Sample input / output

```
test                               expected standard  radix  items(std/radix)
parens ok                              True     True   True  29/22  PASS
epsilon: b b c                        False    False  False  10/8  PASS
paper Table 2: black car               True     True   True  11/3  PASS
ALL TESTS PASSED
```

Full output of every command is in [`sample_output.txt`](sample_output.txt).

## Test cases

* `CASES` in `earley_radix.py`: balanced parentheses, left recursion, ambiguity, epsilon-rules, the paper's Table 2 grammar.
* `test_earley.py`: nullable sets, prefix sharing in the tree (9 symbols stored in 5 nodes), the 14 known cases, a
  differential test of both parsers on 300 random grammars, and generated phrase grammars.

## Simplifications / differences from the paper

* Python instead of Java.
* **Recognizer only**: it answers accept/reject and counts chart items; it does not build parse trees or translations.
* The tree is an uncompressed trie (a radix tree without path compression); prefix sharing is the same.
* Synthetic phrase grammars are used for benchmarks, not the authors' English-Turkish EBMT rules (not public).
* Benchmarks measure small grammars (up to 3,000 rules); I did not reproduce the paper's `O(log(R) N^3)` claim, and the
  paper's numbers are Java timings on different data.
* The standard parser uses Python sets to avoid duplicate items, as is usual for Earley sets.

## Files

```
earley_radix.py     implementation, known test cases, demo, benchmark
test_earley.py      unit tests (unittest)
sample_output.txt   outputs of all commands
requirements.txt    no external packages (standard library only)
.gitignore
README.md
```
