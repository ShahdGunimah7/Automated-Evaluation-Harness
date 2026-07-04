"""NL -> Cypher exact-match evaluation harness for the M11 Integration.

Methodology (NL -> Cypher exact-match -- post-normalization string equality):

Filter predictions to the question_ids in the gold fixture
(`data/kg_questions.json`). Normalize both predicted Cypher and gold Cypher
using `re.sub(r"\\s+", " ", s).strip()` (whitespace collapse + leading/trailing
strip), then uppercase the seven Cypher keywords MATCH, RETURN, WHERE,
OPTIONAL, WITH, LIMIT, ORDER BY in both strings using case-insensitive
substitution. Exact-match = the normalized predicted string equals the
normalized gold string. Aggregate as fraction of questions where exact-match
is True. Exclude from the denominator any question for which the `/kg/query`
endpoint returned HTTP 422 with `UnsupportedQueryError` (the W9B mapper's
documented "not supported by the bounded schema" response). Threshold floor:
exact-match >= 0.80. Tie-breaking: not applicable (the comparison is binary).

This methodology paragraph appears verbatim in the integration spec, the
learner Integration Task page, and this docstring -- per the Evaluation
Methodology Rule.
"""

import json
import os
from typing import Tuple

import httpx

from lib.cypher_normalizer import normalize_cypher


API_URL = os.environ.get("API_URL", "http://localhost:8000")
FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "data", "kg_questions.json")


def load_fixture():
    """Return the gold fixture as a list of {question_id, question, gold_cypher}."""
    with open(FIXTURE_PATH) as fh:
        return json.load(fh)


def run() -> Tuple[float, list]:
    """Run the harness end-to-end. Returns (exact_match_rate, per_question_results)."""
    fixture = load_fixture()
    matched = 0
    supported = 0
    per_question_results = []

    for index, item in enumerate(fixture, start=1):
        question_id = item.get("question_id", str(index))
        question = item["question"]
        gold_cypher = item["gold_cypher"]

        response = httpx.post(
            f"{API_URL}/kg/query",
            json={"question": question},
            timeout=60.0,
        )

        if response.status_code == 422:
            detail = response.json().get("detail", {})
            reason = ""

            if isinstance(detail, dict):
                reason = detail.get("reason", "")
            else:
                reason = str(detail)

            if "UnsupportedQueryError" in reason:
                per_question_results.append(
                    {
                        "question_id": question_id,
                        "question": question,
                        "gold": gold_cypher,
                        "prediction": "UnsupportedQueryError",
                        "normalized_gold": normalize_cypher(gold_cypher),
                        "normalized_prediction": "",
                        "pass": None,
                        "excluded": True,
                        "status_code": response.status_code,
                    }
                )
                continue

        if response.status_code >= 500:
            predicted_cypher = f"HTTP {response.status_code}"
            normalized_prediction = predicted_cypher
            normalized_gold = normalize_cypher(gold_cypher)
            exact_match = False
        else:
            response.raise_for_status()
            payload = response.json()
            predicted_cypher = payload.get("cypher", "")
            normalized_prediction = normalize_cypher(predicted_cypher)
            normalized_gold = normalize_cypher(gold_cypher)
            exact_match = normalized_prediction == normalized_gold

        supported += 1

        if exact_match:
            matched += 1

        per_question_results.append(
            {
                "question_id": question_id,
                "question": question,
                "gold": gold_cypher,
                "prediction": predicted_cypher,
                "normalized_gold": normalized_gold,
                "normalized_prediction": normalized_prediction,
                "pass": exact_match,
                "excluded": False,
                "status_code": response.status_code,
            }
        )

    exact_match_rate = matched / supported if supported else 0.0
    return exact_match_rate, per_question_results