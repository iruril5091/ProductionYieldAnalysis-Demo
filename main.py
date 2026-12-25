"""Standalone yield-analysis demo: local CSV only; all sample data is fictional."""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

REQUIRED = ("batch_id", "product", "inspected", "rejected")
OUTPUT = ("product", "inspected", "rejected", "accepted", "yield_percent")


def read_batches(path: Path) -> list[dict]:
    batches, seen = [], set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or not set(REQUIRED).issubset(reader.fieldnames):
            raise ValueError("Missing required CSV columns: " + ", ".join(REQUIRED))
        for line, row in enumerate(reader, 2):
            batch_id = (row.get("batch_id") or "").strip()
            product = (row.get("product") or "").strip()
            if not batch_id or not product:
                raise ValueError(f"Line {line}: batch_id and product must not be empty")
            if batch_id in seen:
                raise ValueError(f"Line {line}: duplicate batch_id")
            try:
                inspected = int(row.get("inspected") or "")
                rejected = int(row.get("rejected") or "")
            except ValueError:
                raise ValueError(f"Line {line}: quantities must be integers") from None
            if not 0 <= rejected <= inspected or inspected == 0:
                raise ValueError(f"Line {line}: require inspected > 0 and 0 <= rejected <= inspected")
            batches.append(dict(batch_id=batch_id, product=product, inspected=inspected, rejected=rejected))
            seen.add(batch_id)
    if not batches:
        raise ValueError("CSV has no batch records")
    return batches


def summarize(batches: list[dict]) -> list[dict]:
    counts = defaultdict(lambda: [0, 0])
    for batch in batches:
        totals = counts[batch["product"]]
        totals[0] += batch["inspected"]
        totals[1] += batch["rejected"]
    rows = []
    for product, (inspected, rejected) in sorted(counts.items()):
        accepted = inspected - rejected
        rows.append(dict(product=product, inspected=inspected, rejected=rejected,
                         accepted=accepted, yield_percent=f"{100 * accepted / inspected:.2f}"))
    return rows


def safe_cell(value: object) -> object:
    # Avoid spreadsheet formula injection if a CSV is opened in spreadsheet software.
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r", "\n")):
        return "'" + value
    return value


def export_summary(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=OUTPUT)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: safe_cell(row[k]) for k in OUTPUT})


def run_cli() -> None:
    parser = argparse.ArgumentParser(description="Summarize fictional manufacturing yield CSVs locally")
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("yield_summary.csv"))
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error("Input and output must be different files")
    try:
        rows = summarize(read_batches(args.input))
        export_summary(args.output, rows)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Error: {exc}\n")
    for row in rows:
        print(f"{row['product']}: {row['yield_percent']}% ({row['accepted']}/{row['inspected']})")
    print(f"Saved summary to {args.output}")


if __name__ == "__main__":
    run_cli()
