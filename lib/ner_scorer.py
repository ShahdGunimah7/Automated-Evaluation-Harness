"""NER scoring functions -- testable in isolation.

Per the integration spec methodology paragraph (NER F1): exact-match on
(entity_text, entity_label), micro-averaged across documents.

The split between this module and eval_ner.py exists so the scoring logic is
unit-testable without a live backend (see tests/test_learner_methodology.py
and the autograder's test_ner_scorer_micro_f1).
"""
from typing import Dict, List, Sequence, Tuple


def score_document(predictions: Sequence[dict], gold: Sequence[dict]) -> Tuple[int, int, int]:
    matched_gold = set()
    tp = 0
    fp = 0

    for pred in predictions:
        found = False
        for i, g in enumerate(gold):
            if i in matched_gold:
                continue
            if pred.get("entity_text") == g.get("entity_text") and pred.get("entity_label") == g.get("entity_label"):
                matched_gold.add(i)
                tp += 1
                found = True
                break
        if not found:
            fp += 1

    fn = len(gold) - len(matched_gold)
    return tp, fp, fn


def compute_micro_f1(
    predictions_by_doc: Dict[str, List[dict]],
    gold_by_doc: Dict[str, List[dict]],
) -> Tuple[float, float, float]:
    total_tp = total_fp = total_fn = 0

    for doc_id, gold_entities in gold_by_doc.items():
        pred_entities = predictions_by_doc.get(doc_id, [])
        tp, fp, fn = score_document(pred_entities, gold_entities)
        total_tp += tp
        total_fp += fp
        total_fn += fn

    precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) else 0.0
    recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    return precision, recall, f1