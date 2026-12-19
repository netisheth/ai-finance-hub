# Ask My Cards: experiment results

Answer model: `anthropic/claude-sonnet-5.5` · judge: `openai/gpt-5-mini` (judge v2)

[Try live or saved questions on Streamlit](https://ask-my-cards.streamlit.app/) · [Public demo limits](../../docs/ask-my-cards.md#public-demo-limits) · [Follow the fee and trip delay questions](../../docs/ask-my-cards.md#try-two-questions)

## Versions side by side

| name             | prompt   | card_filter   |   min_score |   k | per_card   |   hit@k |   evidence@k |   mrr | must_refuse_ok   | wrong_refusals   |   faithful |   claim_support |   correctness |   comparison_correctness |
|:-----------------|:---------|:--------------|------------:|----:|:-----------|--------:|-------------:|------:|:-----------------|:-----------------|-----------:|----------------:|--------------:|-------------------------:|
| v1_baseline      | v1       | False         |        0.3  |   5 | False      |    0.94 |         0.73 |  0.82 | 2/3              | q19              |       0.61 |            0.95 |          3.61 |                     3.56 |
| v2_card_filter   | v1       | True          |        0.3  |   5 | False      |    0.94 |         0.73 |  0.82 | 2/3              | q19              |       0.56 |            0.96 |          3.61 |                     3.44 |
| v3_prompt_v2     | v2       | True          |        0.3  |   5 | False      |    0.94 |         0.73 |  0.82 | 3/3              | q01              |       0.75 |            0.98 |          3.81 |                     3.56 |
| v4_min_score_045 | v2       | True          |        0.45 |   5 | False      |    0.94 |         0.73 |  0.82 | 3/3              | -                |       0.88 |            0.97 |          3.71 |                     3.67 |
| v5_per_card      | v2       | True          |        0.45 |   8 | True       |    0.94 |         0.77 |  0.83 | 3/3              | -                |       0.59 |            0.95 |          3.82 |                     3.67 |

## Per question (✓ faithful, ✗ unsupported claim, R refused; number = correctness 1-5)

|     | group       | v1_baseline   | v2_card_filter   | v3_prompt_v2   | v4_min_score_045   | v5_per_card   |
|:----|:------------|:--------------|:-----------------|:---------------|:-------------------|:--------------|
| q01 | comparison  | ✓2            | ✗2               | R              | ✗4                 | ✗1            |
| q02 | comparison  | ✓5            | ✓5               | ✓5             | ✓5                 | ✓5            |
| q03 | comparison  | ✓4            | ✗4               | ✓4             | ✓4                 | ✗5            |
| q04 | single_doc  | ✓5            | ✗4               | ✓4             | ✓5                 | ✗5            |
| q05 | single_doc  | ✗2            | ✗2               | ✓2             | ✓2                 | ✓3            |
| q06 | single_doc  | ✓4            | ✓4               | ✓4             | ✓4                 | ✓4            |
| q07 | comparison  | ✗4            | ✓5               | ✓5             | ✓4                 | ✗5            |
| q08 | single_doc  | ✓4            | ✗4               | ✓4             | ✓4                 | ✓4            |
| q09 | comparison  | ✗3            | ✓2               | ✓3             | ✓2                 | ✓2            |
| q10 | comparison  | ✗5            | ✓5               | ✗4             | ✗5                 | ✗3            |
| q11 | comparison  | ✓2            | ✓2               | ✗3             | ✓2                 | ✗4            |
| q12 | comparison  | ✗2            | ✗1               | ✗3             | ✓2                 | ✓3            |
| q13 | comparison  | ✓5            | ✓5               | ✓5             | ✓5                 | ✓5            |
| q14 | fine_print  | ✗3            | ✗4               | ✓4             | ✓4                 | ✓4            |
| q15 | fine_print  | ✓4            | ✓4               | ✗4             | ✓4                 | ✗5            |
| q16 | fine_print  | ✗4            | ✗4               | ✓4             | ✓4                 | ✓4            |
| q17 | fine_print  | ✓2            | ✓3               | ✓3             | ✓3                 | ✓3            |
| q18 | must_refuse | R             | R                | R              | R                  | R             |
| q19 | must_refuse | ✓5            | ✓5               | R              | R                  | R             |
| q20 | must_refuse | R             | R                | R              | R                  | R             |

## Remaining issues (latest version)

| question   | stage       | detail                                                                                                                           |
|:-----------|:------------|:---------------------------------------------------------------------------------------------------------------------------------|
| q01        | retrieval   | evidence 1/2 reached the AI                                                                                                      |
| q03        | context use | correct 5/5; unsupported: ["You didn't say which card you hold.", 'If you tell me which card you have, I can narrow this down.'] |
| q04        | context use | correct 5/5; unsupported: ["Therefore the Citi Double Cash card doesn't qualify (as a ca"]                                       |
| q05        | retrieval   | evidence 2/5 reached the AI                                                                                                      |
| q07        | context use | correct 5/5; unsupported: ['The sources do not mention rental-car damage coverage for th']                                       |
| q09        | context use | correct 2/5; unsupported: []                                                                                                     |
| q10        | retrieval   | evidence 1/3 reached the AI                                                                                                      |
| q11        | retrieval   | evidence 1/2 reached the AI                                                                                                      |
| q12        | context use | correct 3/5; unsupported: []                                                                                                     |
| q15        | context use | correct 5/5; unsupported: ["The sources don't give a general rule for every quarter."]                                           |
| q16        | retrieval   | evidence 0/1 reached the AI                                                                                                      |
| q17        | retrieval   | evidence 1/3 reached the AI                                                                                                      |

## Latency and cost (sample of 5)

| question                                      |   embed_s |   search_s |   rerank_s |   generate_s |   total_s |   cost_usd |
|:----------------------------------------------|----------:|-----------:|-----------:|-------------:|----------:|-----------:|
| How do I offset the Amex Gold $325 annual fee |     0.07  |      0.096 |      0.142 |        5.813 |     6.121 |      0.02  |
| Which card covers rental-car damage, and is i |    30.129 |      0.49  |      0.126 |        4.747 |    35.493 |      0.022 |
| I forgot to activate Discover's 5% categories |    30.126 |      0.305 |      0.202 |        5.455 |    36.088 |      0.017 |
| For $600 of groceries at a U.S. supermarket a |     0.07  |      0.524 |      0.103 |       12.16  |    12.856 |      0.037 |
| What trip delay coverage does the Citi Double |    30.119 |      0.341 |      0.149 |        0.683 |    31.292 |      0.007 |