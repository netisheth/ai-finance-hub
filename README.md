# AI Finance Hub

**One dashboard for every credit card in a household: where the money went, what is worth acting on, and
what your cards' own terms say.**

Families spend on several cards, held by different people, at different banks. Nobody sees the whole
picture, so subscriptions get paid twice, prices creep up and groceries land on the card that pays the
least back. AI Finance Hub puts the cards together and answers four questions:

| | Question | Where |
| --- | --- | --- |
| 1 | Did this month go OK? | Home |
| 2 | Where did the money go, and who spent it? | Explore |
| 3 | What should we do about it, and what is each fix worth a year? | Home, Bills and cards |
| 4 | What do my cards' terms actually say? | **Ask my cards** (cited answers) |

![Home page for the sample young family](docs/images/screenshots/00-hero.png)

> A working portfolio prototype on generated sample data: no bank connections, no real personal data. The
> dashboard runs on plain rules you can read. The one AI feature, **Ask my cards**, answers only from the
> issuers' terms and cites the page.

## How it fits together

```mermaid
flowchart LR
    subgraph W1["Week 1 · Dashboard (rules, no AI)"]
        CSV[("Sample card<br/>transactions")] --> R["Rule engines<br/>insights · rewards · recurring"]
        R --> F["Ranked to-do list<br/>($ a year each)"]
    end
    subgraph W2["Week 2 · Ask my cards (RAG)"]
        D[("9 issuer<br/>documents")] --> P["Search · rerank<br/>· cited answer"]
    end
    F --> APP["Streamlit app<br/>Home · Explore · Bills and cards · Reports · Ask my cards"]
    P --> APP
    HH(["Household picker"]) -.-> APP
```

## Part 1 · The dashboard

For the sample young family (four cards), it finds **about $4,452 a year worth a call**:

| Type | Example | A year |
| --- | --- | --- |
| Price rises | Daycare up 10%, car insurance up 28%, internet promo ended | $3,263 |
| Duplicates and overlaps | Netflix billed on two cards, two music plans | $547 |
| Better card for the purchase | Kids' spending on a 1% card when a 2% card is in the family | $642 |

Every finding is a readable rule, not a guess. [Worked examples](docs/examples.md) show how each number is
reached, and the [page guide](docs/pages.md) explains every chart.

## Part 2 · Ask my cards (RAG)

> **Use case:** helps a household answer reward, fee and benefit questions about Chase Sapphire Preferred,
> Amex Gold, Citi Double Cash and Discover it, from the issuers' own terms, inside the dashboard, with
> **97% of claims supported by a cited source** and a clear **"Not in the documents."** when the terms don't say.

![Ask my cards: a cited answer and a refusal](docs/images/screenshots/11-ask-my-cards.png)

### How a question is answered

```mermaid
flowchart LR
    Q["Question"] --> C{"Names<br/>one card?"}
    C -- yes --> S1["Search only<br/>that card"]
    C -- no --> S2["Search<br/>all 4 cards"]
    S1 & S2 --> H["Hybrid search<br/>BM25 + Pinecone<br/>merged with RRF"]
    H --> RR["Voyage rerank<br/>keep top 5"]
    RR --> M{"Best score<br/>≥ 0.45?"}
    M -- no --> NO["Not in the documents."]
    M -- yes --> G["Claude Sonnet 5.5<br/>answers from numbered sources"]
    G --> V{"Refused, or a<br/>citation invalid?"}
    V -- yes --> NO
    V -- no --> A["Answer with [n] citations<br/>card · document · page"]
```

The documents are read once, cleaned (repeated headers and footers dropped), cut into 425 chunks of 1,200
characters that keep their card, document and page, then embedded with `voyage-4` into Pinecone. Three
checks guard the "I don't know" path: weak evidence, the model's own refusal, and missing or invalid
citations. Details in [docs/ask-my-cards.md](docs/ask-my-cards.md).

### How it was tested

```mermaid
flowchart LR
    GS["20-question golden set<br/>reference answer + exact proof quotes"] --> RUN["Run a version"]
    RUN --> RET["Retrieval<br/>proof in top 5?"]
    RUN --> JUD["Judge (GPT-5 mini)<br/>is each claim in its cited source?"]
    RUN --> REF["Refusals<br/>3 must-refuse questions"]
    RET & JUD & REF --> CMP["Compare with<br/>the last version"]
    CMP -- "change one thing" --> RUN
```

The golden set ([`evals/golden_set.yaml`](evals/golden_set.yaml)) has 4 single-document, 9 comparison,
4 fine-print and 3 must-refuse questions. Five versions were tried, one change at a time:

| Version | One change | Answers fully supported | Must-refuse refused |
| --- | --- | --- | --- |
| v1 | Hybrid search + rerank, first prompt | 61% | 2 of 3 |
| v2 | Search only the card the question names | 56% | 2 of 3 |
| v3 | Prompt v2: sources in tags, refusal check last | 75% | 3 of 3 |
| **v4** | **Minimum rerank score 0.45** | **88%** | **3 of 3** |
| v5 | Search each card, 8 chunks | 59% | 3 of 3 |

**Final (v4):** proof found in the top 5 for 94% of questions, 97% of claims supported, all 3 refusals right,
no wrong refusals, about 6 seconds and 2 cents an answer. The lesson: retrieval stayed at 94% throughout. The
gains came from how the evidence was framed and when to refuse. More chunks (v5) made answers worse.

Known gaps: comparison questions are the weakest, a few facts are not in the documents (so the right answer
is partial), and the documents are refreshed by hand. All results: [`evals/results/`](evals/results/).
Built step by step in seven notebooks: [notebooks/README.md](notebooks/README.md).

## Testing the dashboard

The sample data has 38 planted problems (duplicates, price rises, double charges) in an answer key. The
rules find all 37 they are meant to find. Run the four checks with
`for t in tests/validate_*.py; do python "$t"; done`. More in [testing](docs/testing.md).

## Run it

Python 3.10 or newer (built on 3.12), from the project folder:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r app/requirements.txt
streamlit run app/app.py
```

It opens at http://localhost:8501. **Ask my cards** also needs `pip install -r notebooks/requirements.txt`,
the Voyage, Pinecone and OpenRouter keys in `.env` (copy `.env.example`) and the issuer documents (see
[notebooks/README.md](notebooks/README.md)). Without them, that page says what is missing and the rest works.

## Learn more

| Read | For |
| --- | --- |
| [Project overview](docs/overview.md) · [User journey](docs/user-journey.md) | The problem, who it is for, a monthly check-in |
| [Page guide](docs/pages.md) · [Worked examples](docs/examples.md) | Every page and chart, and how findings are worked out |
| [Ask My Cards](docs/ask-my-cards.md) | Pipeline, experiments, eval results and known gaps |
| [Architecture](docs/architecture.md) · [Sample data](docs/sample-data.md) | Code layout, data flow, the households and planted problems |
| [Decision log](docs/decisions/README.md) · [Roadmap](docs/roadmap.md) | Every major decision and why, what's next and out of scope |

<details>
<summary>Project structure</summary>

```
ai-finance-hub/
├── app/                     # Streamlit app: app.py, shared ui.py, rule engines, views/ (one file per page)
│   └── ask_backend.py       # Ask my cards: wraps the RAG pipeline in notebooks/learn/lab.py
├── data/
│   ├── sample/              # generated households, cards and the answer key
│   ├── rewards/             # card reward rules, editable without touching code
│   └── corpus/sources.yaml  # the issuer documents (not committed) and where they came from
├── docs/                    # guides, decisions and screenshots
├── evals/                   # golden set and experiment results
├── notebooks/learn/         # Ask my cards, step by step (read, chunk, search, answer, test, experiments)
├── scripts/                 # sample-data generator, screenshot script
└── tests/                   # four validation scripts
```

</details>

**Limitations:** sample data only, credit cards only (no income or bank accounts), US cards and categories,
and card terms saved in Dec 2026 and not updated automatically.
