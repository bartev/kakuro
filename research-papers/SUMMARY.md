# Research Papers Summary — Kakuro (and related) Literature

Nine papers from `research-papers/` were reviewed for content on Kakuro puzzle
**solving** and **generation**. Bottom line: this is a solving/complexity-heavy
literature. Only two papers describe an actual puzzle-generation algorithm in
any detail, and neither is Kakuro-specific — the closest is a byproduct of a
Monte Carlo solving method, the other is a generation algorithm for a
different Nikoli puzzle (Evolomino) with a technique that transfers
conceptually. No paper here proposes or evaluates a purpose-built,
Kakuro-specific generation algorithm.

---

## Papers with a generation algorithm

### 1606... no — see below for the two generation papers

### `2401.10431v1.pdf` — Learning a Prior for Monte Carlo Search by Replaying Solutions to Combinatorial Problems
**Cazenave (LAMSADE, Université Paris Dauphine – PSL / CNRS), arXiv 2024.**

Primarily a *solving* paper: learns a move-scoring "prior" for Monte Carlo
playouts (feeding GNRPA) by replaying many randomly-generated solved
instances of Latin Square Completion, Kakuro, and Inverse RNA Folding, and
recording how often each move-type appears in a solution vs. how often it was
merely legal. With the learned prior, GNRPA solves size-10 Kakuro 100/100 at
every playout budget tested (vs. 0/100 for plain sampling).

**Kakuro generation approach it uses (fill-then-carve):**
1. Generate a valid fully-filled grid via a single Monte Carlo playout (the paper notes one playout is "usually enough").
2. Compute row/column sums from the filled grid.
3. Strip the digit values, keeping only the sums as clues.

- **Pros:** Extremely cheap — described as "almost as easy as" generating a Latin square, essentially one playout.
- **Cons:** No uniqueness guarantee, no control over aesthetics/symmetry, and no real difficulty tuning (the paper's one difficulty lever — removing ~42% of cells at the empirically-found phase-transition point — is applied to Latin Squares, not adapted for Kakuro; for Kakuro the "hardest" case is just described qualitatively as the fully-blank/all-sums-given variant).
- No generation-specific runtime/complexity numbers are reported (only downstream solving numbers).

### `2603.09483v2.pdf` — An Integer Linear Programming Model for the Evolomino Puzzle
**Nikolaev & Myasnikov, arXiv 2026.**

Not about Kakuro (it's about Evolomino, a different Nikoli puzzle), but this
is the most detailed **generation algorithm** found across all nine papers,
and the design pattern is directly relevant/comparable to this repo's own
generator:

1. **Random-walk layout construction:** biased random walk (prefers going straight over turning) lays down structure, backtracking on failure.
2. **Block placement:** weighted reservoir sampling picks anchor positions; block/shape counts drawn from a geometric distribution; backtracks on conflicts.
3. **`CarveToUnique`:** shade all remaining free cells to fix one full solution, then greedily remove clues in random (Fisher–Yates) order, each time re-invoking the **ILP solver** to check whether removal still yields a unique solution (via a "no-good" constraint excluding the current solution); revert the removal if not unique.

- **Pros:** Rigorous, ILP-verified uniqueness guarantee; produces graded puzzle sizes (5×5–18×18) as a public benchmark set.
- **Cons:** The uniqueness-verification step (re-solving with an ILP solver after every candidate removal) is expensive — for 15×15–18×18 grids the authors had to **abandon** the uniqueness-guaranteed carving and fall back to unguarded random clue removal because repeated solver calls were too slow.

**Relevance to this repo:** your `generator.py` solves the same core problem
(carve/build layout → fill → strip clues while preserving uniqueness) but
avoids this paper's main weakness — instead of "remove a clue, fully
re-solve, revert if ambiguous" (expensive, and what this paper had to give up
on for larger grids), your `_resolve_uniqueness`/`_reroll_run` approach
**locally repairs** just the ambiguous run's digit set rather than re-solving
the whole grid — a cheaper method that only gets more valuable as grid size
grows, exactly where the ILP-based approach in this paper broke down.

### `2607.05185v1.pdf` — ClassicLogic: A Knowledge-Driven Benchmark of Classic Puzzle Games
**Shahid & Rothe (Universität Duisburg-Essen), arXiv 2026.**

An AI-benchmark paper (testing compositional generalization of neuro-symbolic
solvers on Sudoku/KenKen/Kakuro/Futoshiki), but it also describes a
**two-stage generation pipeline** used to build its benchmark puzzles,
explicitly motivated by the same problem noted above: "standard
reverse-solving algorithms, which iteratively remove clues from a solved
grid, are often computationally intractable."

1. **Stage 1 — offline template generation:** from a full solution grid, shuffle clue-removal order; accept a removal only if (a) a full solver confirms the resulting puzzle still has exactly one solution, **and** (b) a difficulty-limited solver (restricted to strategies of bounded "compositional depth" from a hand-built knowledge base) can still solve it. This produces an abstract template tagged with a calibrated difficulty.
2. **Stage 2 — real-time instantiation:** at request time, pick a template matching the desired difficulty from the pre-built library, instantiate concrete values via randomized backtracking, then apply a symmetry-preserving transform (rotation/reflection/value permutation) for variety.

- **Pros:** Splits the expensive part (proving a *logical structure* is uniquely/difficulty-solvable) from a cheap real-time part (filling in values), giving fast per-request generation with a calibrated difficulty guarantee.
- **Cons:** Requires a hand-curated strategy knowledge base per puzzle type (not claimed exhaustive); the difficulty-calibration validation (Spearman ρ=0.98) was only done for Sudoku, not verified for Kakuro specifically; Kakuro was in fact the *worst*-performing puzzle for downstream neural solvers in their benchmark (15–20% success on "Hard" instances), though that's a solver-quality result, not a flaw in the generator itself.

---

## Papers that are solving/complexity-only (no generation content)

| Paper | Topic | Kakuro relevance |
|---|---|---|
| `1304.1628v1.pdf` — Berthier, *Pattern-Based Constraint Satisfaction and Logic Puzzles* (book, 2012) | General CSP theory producing human-readable "chain" solving techniques (whips, braids, g-labels), primarily for Sudoku | Ch. 15 gives a full Kakuro **solving/modeling** treatment: reformulates Kakuro's non-binary sum constraints as a binary CSP with auxiliary sector variables, proves this reformulation is equivalent to the original (Thm 15.1), and extends chain-based solving rules to it. Generation is discussed only for Sudoku/Futoshiki (a "controlled-bias" top-down clue-removal generator); Kakuro generation is explicitly flagged as unaddressed future work. |
| `1606.01045v1.pdf` — Bultel, Dreier, Dumas, Lafourcade, *Physical ZKPs for Akari, Takuzu, Kakuro and KenKen* (2016) | Card-based zero-knowledge proofs that a prover knows a solution, without revealing it | Kakuro section (§4) gives a card-and-envelope protocol to **verify** a claimed solution's validity in zero-knowledge (soundness error (1/4)^κ after κ repetitions). No generation content at all. |
| `2110.00091v3.pdf` — Streicher & du Preez, *Purge-and-Merge* (IEEE Access, 2021) | A probabilistic-graphical-model CSP solving algorithm (loopy belief propagation + factor merging toward a tree structure) | Kakuro is one of five benchmark puzzle types (6,360 instances) used to evaluate the solver; 100% solved. No Kakuro-specific modeling or any generation content. |
| `2503.07611v2.pdf` — Nikolaev, *Evolomino is NP-complete* (2025) | NP-completeness proof for Evolomino via 3-SAT reduction | Kakuro mentioned only in passing citations (prior NP-completeness results); not analyzed. No generation content. |
| `2603.03098v2.pdf` — Susukita & Teruyama, *Required-edge Cycle Cover Problem* (2026) | A general ASP-completeness (NP-complete + #P-complete counting) framework via a new graph problem, applied to several Nikoli puzzles | New Kakuro hardness result: **(N,2,3)-Kakuro is ASP-complete for all N≥3**, completing a full complexity dichotomy over (max digit, max run length). Purely a hardness proof — no generation content. |
| `2508.01958v2.pdf` — Mata Ali, *QUDO, Tensor QUDO and HOBO formulations* (2026) | Tutorial on quantum-optimization cost-function encodings (QUDO/T-QUDO/HOBO) for combinatorial problems, aimed at quantum annealing/QAOA | Kakuro is one worked example: encodes sum constraints as QUDO and non-repetition constraints as T-QUDO cost terms. Purely a solving/encoding formulation; no generation content. |

---

## Takeaways for this repo

1. **No paper here beats or even directly addresses what `generator.py` already does.** The literature's default generation pattern (fill valid grid → strip clues → verify uniqueness by full re-solve, revert on failure) is explicitly noted as expensive and had to be *abandoned at scale* in the one paper (`2603.09483v2`) that implements it rigorously. This repo's local-repair strategy (`_reroll_run` / `_resolve_uniqueness`, only re-solving the one ambiguous run) sidesteps exactly that scaling problem.
2. **Kakuro-specific generation research is essentially absent.** What exists is (a) a cheap-but-uncontrolled byproduct of a general CSP-solving method (`2401.10431v1`), and (b) generation techniques built for a different puzzle (Evolomino) or benchmarked across multiple puzzle types with hand-built difficulty knowledge bases (`2607.05185v1`) — neither is a peer-reviewed, Kakuro-native generation algorithm.
3. **Complexity results are relevant background, not actionable for generation directly:** Kakuro solving is confirmed NP-complete/ASP-complete even under fairly restrictive parameters (digits {1,2,3}, run lengths 2–3, per `2603.03098v2`) — this is why every generation approach surveyed treats "verify uniqueness" as the expensive step and tries to avoid full re-solves, which is precisely the design tension your local-repair approach already resolves.
