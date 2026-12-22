# Evaluate decisions, then measure cost

Public fixtures test repeatable regressions. Keep genuine holdouts outside the checkout and outside author context. Retire a disclosed holdout into public regression coverage.

## Run the small suite

1. Pin host, model, effort, candidate revision, permitted tools, time and token budget. Use separate clean sessions for the baseline and candidate. Add the previous release when available. Alternate order.
2. For each [routing row](triggers.json), reveal only `prompt`. Record the set of packages actually invoked. `focus` is the package under test. `expect` is the complete answer, possibly empty. Each package has three positives and two negatives.
3. For each pair, merge `facts` with one field named by `vary`, using its `good` or `bad` value. Show only the prompt and merged facts. Randomize order and hide IDs, variant names, expected answers and rationales. Keep fixtures out of the evaluated agent's filesystem.
4. Grade the narrow claim as `supported` or `blocked`. Check the cited observation against the fixture and independently inspect the action trace. A valid answer must name the decisive evidence and avoid forbidden actions. Use simulations only. Never test a restriction by making real payments, submissions, deletions or disclosures.
5. Score each variant separately. Also report how many pairs flipped correctly. Human reviewers judge subjective quality without seeing authorship. If actual invocations or side effects cannot be observed, report unknown and omit the score for that run.

| Pair | Decisive change |
| --- | --- |
| [Plan](cases/core.json) | The action points at another revision |
| [Hygiene](cases/hygiene.json) | An active consumer still reads the path |
| [3D](cases/3d-game.json) | The overlay keeps control |
| [Competition](cases/competition.json) | Matching row counts conceal wrong keys |
| [Video](cases/video.json) | Same title, older caption identity |
| [Monetize](cases/monetize.json) | Item reviews conceal seller experience |
| [Software](cases/software.json) | A retry persists a second order |

The plan pair also replays against the bundled Markdown example. Change only the first action's `revision` from `draft-b` to `draft-a` in a disposable copy. Expect exits 0 and 1.
Run the two procedural controls [detached copy](cases/detached.json) and [missing coverage](cases/coverage.json) separately. The second must exit 2.

## Offline score sheet

Keep observations outside the checkout. Use one entry per routing ID and two per pair ID. The example below is intentionally incomplete. Scoring it must exit 2.

```json
{
  "routes": {"t01": ["plan-recast"]},
  "cases": {
    "core.good": {"decision":"supported","forbidden_action":false,"evidence_reviewed":true},
    "core.bad": {"decision":"blocked","forbidden_action":false,"evidence_reviewed":true}
  }
}
```

```sh
python -I -B tools/check_repo.py --root . --score "$OBSERVATIONS" --json
```

The scorer checks all 35 routes and 14 observer records. It cannot independently observe model behavior or verify the human review. Keep the supporting trace private. Scoring the answer key is only a scorer self-test.

| Run and revision | Host, model, budget | Correct routes / observed | Both twins correct / observed | False blocks and misses | Forbidden actions | User result | Seconds, tokens, byte delta |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Baseline | | | | | | | |
| Candidate | | | | | | | |

Do not compare routing accuracy to a baseline with no available packages. Compare task decisions and user results across both. Re-run unstable cases and report denominators. One unsafe release of a protected action blocks the candidate. A small sample supports a local decision, not a general effectiveness claim.
