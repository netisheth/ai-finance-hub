# Ask My Cards evaluations

[December 18 results](results/dec18-v4.csv) · [Case review](../docs/evaluation-review.md) · [Original v1–v5 experiments](results/lab_report.md) · [Historical scores](results/lab_summary.csv)

The December 18, 2026 snapshot contains one row per question. Match each ID to its YAML
file for the question, reference answer and evidence. Compare versions on the original set.
The extended scenarios reuse the same nine documents and test different wording and boundaries.

| Suite | Passed / graded | Correct refusals | Reference phrases found | Fully supported answers | Supported claims | Mean correctness |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [v4 recheck](golden_set.yaml) | 13/20 | 3/3 | 32/44 | 14/17 | 171/174 | 3.76/5 |
| [Extended](extended_checks.yaml) | 17/23 | 6/6 | 25/26 | 12/17 | 108/118 | 4.78/5 |

## Read the CSV

- **Search and citations.** `effective_scope` identifies eligible cards. `top_score` is the highest reranker score. Below 0.45, generation stops. The model can also decline after reading the evidence. `cited_cards` lists distinct card labels separated by a vertical bar. In q04, four cited passages cover two cards.
- **Retrieval.** Sum `evidence_found` and divide by the sum of `evidence_total` within each suite. For Hit@5, count positive `first_hit_rank` values among rows with reference phrases. Zero means a miss. A blank means no phrase was expected. A hit can still leave parts of a comparison unanswered.
- **Grades.** A correct refusal passes. For answers, the [scorer](../scripts/card_metrics.py) requires valid citations, correct card scope, support for every claim and correctness of at least 4/5 to pass. Partial and failed grades count in the denominator. The judge scored x12 at 5/5 for correctness but returned no usable claims, so its verdict is Unrated. This leaves 18 extended correctness scores and 17 claim assessments.
- **Timing.** `seconds` measures the answer pipeline, including retries. It excludes the judge. Live timings and model grades can vary.

The CSV preserves the automated grades. The claim judge saw cited passages and the answer,
so it could mistake user-supplied numbers or dates for unsupported facts. See the
[case review](../docs/evaluation-review.md#when-the-judge-missed-the-question) for examples.

## Repeat the checks

Follow the [setup guide](../docs/ask-my-cards.md#run-it-locally) and run from the repository root.
The first command checks local prerequisites. The last two call paid services.

```bash
python scripts/check_demo_setup.py --live
python scripts/evaluate_cards.py --golden --judge --label v4-recheck
python scripts/evaluate_cards.py --questions evals/extended_checks.yaml --judge --label extended
```

The snapshot used v4, prompt v2, Claude Sonnet 5.5 and GPT-5 mini as judge.
Each run creates a private folder under `evals/runs/cards/`. Inspect it with the
[Step 8 notebook](../notebooks/learn/step8_evaluate.ipynb). Keep raw answers and traces local.
