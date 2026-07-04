"""Orchestrator -- runs the three eval harnesses, reads /metrics, writes report.

Usage:
    python eval_runner.py --output reports/evaluation-report.md
"""

import argparse
import os
import sys

import eval_ner
import eval_kg
import eval_rag
from lib import metrics_reader


def _fmt_number(value):
    if value is None:
        return "0.000"
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def _short(value, limit=180):
    text = str(value).replace("\n", " ").replace("|", "\\|")
    if len(text) > limit:
        return text[:limit] + "..."
    return text


def _result_label(row):
    if row.get("excluded"):
        return "EXCLUDED"
    if row.get("pass") is True:
        return "PASS"
    if row.get("pass") is False:
        return "FAIL"
    return "NA"


def _detail_table(rows, id_key):
    output = ["| ID | Gold | Prediction | Result |", "|---|---|---|---|"]

    for row in rows:
        output.append(
            f"| {_short(row.get(id_key, ''))} | "
            f"{_short(row.get('gold', ''))} | "
            f"{_short(row.get('prediction', ''))} | "
            f"{_result_label(row)} |"
        )

    return "\n".join(output)


def _sample_failures(rows, id_key):
    failures = [
        row for row in rows
        if row.get("pass") is False and not row.get("excluded")
    ]

    if not failures:
        return "- No failures found."

    output = []

    for row in failures[:3]:
        output.append(f"- **{_short(row.get(id_key, ''))}**")
        output.append(f"  - Gold: `{_short(row.get('gold', ''))}`")
        output.append(f"  - Predicted: `{_short(row.get('prediction', ''))}`")

    return "\n".join(output)


def assemble_report(ner_result, kg_result, rag_result, metrics_signals) -> str:
    """Return the Markdown report body."""
    ner_precision, ner_recall, ner_f1, ner_rows = ner_result
    kg_em, kg_rows = kg_result
    rag_grounding_rate, rag_rows = rag_result

    report = f"""# Evaluation Report

## Headline

| Metric | Value |
|---|---:|
| NER F1 | {_fmt_number(ner_f1)} |
| NL→Cypher EM | {_fmt_number(kg_em)} |
| RAG grounding rate | {_fmt_number(rag_grounding_rate)} |

## Methodologies

### NER

{eval_ner.__doc__}

### NL→Cypher

{eval_kg.__doc__}

### RAG

{eval_rag.__doc__}

## Per-Endpoint Detail

### /extract per-question table

Precision: {_fmt_number(ner_precision)}  
Recall: {_fmt_number(ner_recall)}  
F1: {_fmt_number(ner_f1)}

{_detail_table(ner_rows, "document_id")}

#### /extract sample failures

{_sample_failures(ner_rows, "document_id")}

### /kg/query per-question table

Exact-match accuracy: {_fmt_number(kg_em)}

{_detail_table(kg_rows, "question_id")}

#### /kg/query sample failures

{_sample_failures(kg_rows, "question_id")}

### /rag/answer per-question table

Grounding rate: {_fmt_number(rag_grounding_rate)}

{_detail_table(rag_rows, "question_id")}

#### /rag/answer sample failures

{_sample_failures(rag_rows, "question_id")}

## Derived /metrics Signals

| Endpoint | p95 latency | Error rate | Total request count |
|---|---:|---:|---:|
"""

    for endpoint, signals in metrics_signals.items():
        report += (
            f"| {endpoint} | "
            f"{_fmt_number(signals.get('p95_latency'))} | "
            f"{_fmt_number(signals.get('error_rate'))} | "
            f"{_fmt_number(signals.get('request_count'))} |\n"
        )

    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="reports/evaluation-report.md",
        help="Where to write the Markdown report.",
    )
    args = parser.parse_args(argv)

    ner_result = eval_ner.run()
    kg_result = eval_kg.run()
    rag_result = eval_rag.run()

    endpoints = ["/extract", "/kg/query", "/rag/answer"]
    metrics_signals = {}

    for endpoint in endpoints:
        metrics_signals[endpoint] = {
            "p95_latency": metrics_reader.get_p95_latency(endpoint),
            "error_rate": metrics_reader.get_error_rate(endpoint),
            "request_count": metrics_reader.get_request_count(endpoint),
        }

    report = assemble_report(
        ner_result=ner_result,
        kg_result=kg_result,
        rag_result=rag_result,
        metrics_signals=metrics_signals,
    )

    output_dir = os.path.dirname(args.output)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(report)

    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())