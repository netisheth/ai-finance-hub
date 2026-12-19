"""Curated examples from the December 2026 project snapshot. No provider calls.

The text is an edited illustration, not a recorded model trace. Page citations
come from the saved output in notebooks/learn/step5_answer.ipynb. When only
evals/golden_set.yaml contains the evidence, cite its question ID instead.
"""

from __future__ import annotations

from copy import deepcopy

CHASE, AMEX, CITI, DISCOVER = "Chase Sapphire Preferred", "Amex Gold", "Citi Double Cash", "Discover it"


def _answer(card, text, *sources):
    return {
        "card": card,
        "answer": text,
        "sources": [
            {"n": n, "card": product, "title": title, "page": page, "quote": quote, "cited": True}
            for n, (product, title, page, quote) in enumerate(sources, 1)
        ],
    }


# Q04, Q20 and the supermarket example in Step 5.
_amex_fee = (AMEX, "Card terms", 21, "American Express will not charge any foreign transaction fee")
_citi_fee = (CITI, "Card agreement", 5, "3% of the amount of the Transaction after conversion to U.S. dollars")
_delay_question = "What trip delay coverage does the Citi Double Cash have?"
_delay_refusal = {
    "card": CITI,
    "refusal": "Not in the documents.",
    "reason": "The saved Citi documents don’t establish trip delay coverage. "
              "Another card’s travel guide can’t answer this question for Citi.",
}
_supermarket_question = "How much does the Amex Gold earn at U.S. supermarkets, and is there a cap?"
_supermarket = _answer(
    AMEX, "Amex Gold earns 4 points per dollar on the first $25,000 of eligible U.S. "
          "supermarket purchases each calendar year [1].",
    (AMEX, "Membership Rewards terms", 14, "3 additional points (for a total of 4 points) on the "
     "first $25,000 of eligible purchases in a calendar year at U.S. supermarkets."),
)

# In display order. A question can have different evidence for different scopes.
_examples = [
    {
        "Which card has no foreign transaction fee?": _answer(
            None, "Amex Gold has no foreign transaction fee [1]. Citi Double Cash charges 3% on "
                  "purchases in foreign currencies after conversion to U.S. dollars [2]. "
                  "The saved terms don’t establish the Chase or Discover fee.",
            _amex_fee, _citi_fee,
        ),
        _delay_question: _delay_refusal,
        _supermarket_question: _supermarket,
    },
    {
        "Which card covers rental car damage, and is it primary?": _answer(
            CHASE, "Chase Sapphire Preferred covers eligible rental vehicle theft or collision up "
                   "to $60,000 [1]. Coverage is generally primary. For New York residents with "
                   "personal auto insurance, it applies in excess of that insurance [2].",
            (CHASE, "Saved evaluation · Q07", None, "theft or collision of the Rental Vehicle up to $60,000"),
            (CHASE, "Saved evaluation · Q07", None, "the coverage provided is primary"),
        ),
        "When might trip delay coverage apply?": _answer(
            CHASE, "For a covered delay, Chase Sapphire Preferred lists a delay of more than 12 "
                   "hours or an overnight stay [1]. The maximum is $500 per covered traveler per trip [2].",
            (CHASE, "Saved evaluation · Q03", None, "delayed for more than twelve (12) hours or "
             "requires an overnight stay"),
            (CHASE, "Saved evaluation · Q03", None, "The maximum benefit is $500 per Covered Traveler per Trip"),
        ),
        "Can I qualify for trip delay coverage if I used points for part of the fare?": _answer(
            CHASE, "Yes. For Chase Sapphire Preferred trip delay coverage, the fare can be paid "
                   "in whole or in part with the card, redeemable rewards or both [1]. "
                   "Other conditions still apply.",
            (CHASE, "Saved evaluation · Q16", None, "charge all or a portion of the cost of the "
             "Common Carrier fare to Your Covered Card and/or use redeemable Rewards"),
        ),
    },
    {
        _supermarket_question: _supermarket,
        "Do warehouse clubs count as supermarkets for Amex Gold?": _answer(
            AMEX, "No. Amex Gold excludes warehouse clubs from its U.S. supermarket category [1].",
            (AMEX, "Membership Rewards terms", 14, "Superstores, convenience stores, warehouse clubs, "
             "and meal-kit delivery services are not considered supermarkets."),
        ),
        "Does Amex Gold charge a foreign transaction fee?": _answer(
            AMEX, "Amex Gold charges no foreign transaction fee [1].", _amex_fee,
        ),
    },
    {
        "How does Citi Double Cash earn 2%?": _answer(
            CITI, "Citi Double Cash earns one point per dollar on eligible purchases [1] and "
                  "another per dollar paid toward the purchase balance [2]. The demo assumes full "
                  "payment and a value of 1¢ per point. That works out to $2 on a $100 purchase.",
            (CITI, "Saved evaluation · Q11", None, "1 ThankYou point per $1 spent on purchases"),
            (CITI, "Saved evaluation · Q12", None, "1 ThankYou point for every $1 paid on your purchase balance"),
        ),
        _delay_question: _delay_refusal,
        "Does Citi Double Cash charge a foreign transaction fee?": _answer(
            CITI, "Yes. For foreign currency purchases, Citi Double Cash charges 3% of the "
                  "amount after conversion to U.S. dollars [1].", _citi_fee,
        ),
    },
    {
        # Q15 and the quarter-specific wording in Step 5.
        "Do I have to activate each quarter?": _answer(
            DISCOVER, "Yes. Discover it requires activation each quarter to earn the 5% bonus [1].",
            (DISCOVER, "Cashback terms", 1, "You must activate each quarter"),
        ),
        "I forgot to activate Discover's 5% categories until mid-quarter. Do my earlier purchases earn 5%?": _answer(
            DISCOVER, "For October–December 2026, no. Discover’s 5% rate started on October 1 or "
                      "the date you activated, whichever came later [1].",
            (DISCOVER, "5% calendar", 3, "from 10/1/26 (or the date on which you activate 5%, "
             "whichever is later) through 12/31/26"),
        ),
        "What’s my current rewards balance?": {
            "card": DISCOVER,
            "refusal": "Not in the documents.",
            "reason": "The saved terms explain how rewards work. They don’t include a personal balance.",
        },
    },
]

SUGGESTIONS = [list(group) for group in _examples]


def _normalize(question: str) -> str:
    return " ".join(question.casefold().replace("’", "'").split())


def lookup(question: str, scope: int) -> dict | None:
    """Match only a complete question in its selected scope. Return a fresh reply per session."""
    if type(scope) is not int or not -1 <= scope <= 3 or not isinstance(question, str):
        return None
    key = _normalize(question)
    for prompt, reply in _examples[scope + 1].items():
        if _normalize(prompt) == key:
            return deepcopy(reply)
    return None
