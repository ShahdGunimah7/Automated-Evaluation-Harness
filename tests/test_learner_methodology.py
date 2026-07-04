"""YOUR tests for the evaluation methodology helpers.

Per the integration guide, write at least 3 substantive tests against the
scorer helpers in `lib/`. At least 1 assertion per test. The autograder
enforces the structure via AST.
"""

import pytest

from lib import ner_scorer
from lib import cypher_normalizer
from lib import grounding_scorer


def test_ner_scorer_handles_perfect_match():
    gold = {
        "doc1": [{"entity_text": "Apple", "entity_label": "ORG"}],
        "doc2": [{"entity_text": "Jordan", "entity_label": "LOC"}],
        "doc3": [{"entity_text": "Ali", "entity_label": "PER"}],
    }

    predictions = {
        "doc1": [{"entity_text": "Apple", "entity_label": "ORG"}],
        "doc2": [{"entity_text": "Jordan", "entity_label": "LOC"}],
        "doc3": [{"entity_text": "Ali", "entity_label": "PER"}],
    }

    precision, recall, f1 = ner_scorer.compute_micro_f1(predictions, gold)

    assert precision == pytest.approx(1.0)
    assert recall == pytest.approx(1.0)
    assert f1 == pytest.approx(1.0)

    disjoint_predictions = {
        "doc1": [{"entity_text": "Microsoft", "entity_label": "ORG"}],
        "doc2": [{"entity_text": "Paris", "entity_label": "LOC"}],
        "doc3": [{"entity_text": "Sara", "entity_label": "PER"}],
    }

    _, _, disjoint_f1 = ner_scorer.compute_micro_f1(disjoint_predictions, gold)
    assert disjoint_f1 == pytest.approx(0.0)


def test_cypher_normalizer_collapses_whitespace():
    raw = "match   (n)\n where   n.name = 'Ali'   return  n"
    normalized = cypher_normalizer.normalize_cypher(raw)

    assert normalized == "MATCH (n) WHERE n.name = 'Ali' RETURN n"


def test_grounding_scorer_excludes_declines():
    assert grounding_scorer.is_decline(
        {"answer": "I cannot answer this from the available sources."}
    ) is True

    assert grounding_scorer.is_decline({"answer": "Hello"}) is False