from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable


PAYOUT_FIELDS = {"payout_id", "payout_date", "currency", "net_amount"}
TRANSACTION_FIELDS = {
    "payout_id", "transaction_id", "transaction_date", "currency",
    "gross_amount", "fee_amount", "refund_amount",
}


@dataclass(frozen=True)
class CsvRow:
    values: dict[str, str]
    line: int


def _read_csv(path: str | Path, required: set[str]) -> list[CsvRow]:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    with source.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        headers = set(reader.fieldnames or [])
        missing = required - headers
        if missing:
            raise ValueError(f"{source.name} missing required columns: {', '.join(sorted(missing))}")
        rows = []
        for line, values in enumerate(reader, start=2):
            normalized = {key: (value or "").strip() for key, value in values.items() if key}
            rows.append(CsvRow(normalized, line))
    return rows


def _money(value: str, filename: str, line: int, field: str) -> Decimal:
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError):
        raise ValueError(f"{filename}:{line}: invalid decimal in {field}") from None
    if not amount.is_finite():
        raise ValueError(f"{filename}:{line}: non-finite decimal in {field}")
    return amount


def analyze_payouts(payouts_file: str | Path, transactions_file: str | Path,
                    output_dir: str | Path, tolerance: str = "0.01") -> dict[str, int | str]:
    """Compare payout net amounts with transaction gross - fees - refunds."""
    payout_path, tx_path = Path(payouts_file), Path(transactions_file)
    payout_rows = _read_csv(payout_path, PAYOUT_FIELDS)
    tx_rows = _read_csv(tx_path, TRANSACTION_FIELDS)
    allowed_tolerance = _money(tolerance, "arguments", 1, "tolerance")
    if allowed_tolerance < 0:
        raise ValueError("tolerance must be non-negative")

    exceptions: list[dict[str, str]] = []
    payouts: dict[str, CsvRow] = {}
    duplicate_payouts: set[str] = set()
    for row in payout_rows:
        pid = row.values["payout_id"]
        if not pid:
            exceptions.append(_exception("invalid_payout_row", "", payout_path.name, row.line,
                                         "", "", "", "Missing payout_id"))
        elif pid in payouts:
            duplicate_payouts.add(pid)
            exceptions.append(_exception("duplicate_payout_id", pid, payout_path.name, row.line,
                                         "", "", "", "Payout ID appears more than once"))
        else:
            payouts[pid] = row

    transactions: dict[str, list[CsvRow]] = defaultdict(list)
    seen_tx: dict[str, CsvRow] = {}
    for row in tx_rows:
        pid, tid = row.values["payout_id"], row.values["transaction_id"]
        if not pid or not tid:
            exceptions.append(_exception("invalid_transaction_row", pid, tx_path.name, row.line,
                                         "", "", "", "Missing payout_id or transaction_id"))
            continue
        if tid in seen_tx:
            exceptions.append(_exception("duplicate_transaction_id", pid, tx_path.name, row.line,
                                         tid, "", "", f"First occurrence at row {seen_tx[tid].line}"))
        else:
            seen_tx[tid] = row
        transactions[pid].append(row)

    for pid, rows in transactions.items():
        if pid not in payouts:
            for row in rows:
                exceptions.append(_exception("unmatched_transaction", pid, tx_path.name, row.line,
                                             row.values["transaction_id"], "", "", "No matching payout row"))

    for pid, payout in payouts.items():
        rows = transactions.get(pid, [])
        if not rows:
            exceptions.append(_exception("payout_without_transactions", pid, payout_path.name,
                                         payout.line, "", payout.values["net_amount"], "0",
                                         "No transaction rows found for payout"))
            continue
        currencies = {r.values["currency"].upper() for r in rows}
        payout_currency = payout.values["currency"].upper()
        if currencies != {payout_currency}:
            exceptions.append(_exception("currency_mismatch", pid, payout_path.name, payout.line,
                                         "", payout_currency, ",".join(sorted(currencies)),
                                         "Payout currency differs from transaction currency set",
                                         ",".join(f"{tx_path.name}:{r.line}" for r in rows)))
        gross = sum((_money(r.values["gross_amount"], tx_path.name, r.line, "gross_amount")
                     for r in rows), Decimal("0"))
        fees = sum((_money(r.values["fee_amount"], tx_path.name, r.line, "fee_amount")
                    for r in rows), Decimal("0"))
        refunds = sum((_money(r.values["refund_amount"], tx_path.name, r.line, "refund_amount")
                       for r in rows), Decimal("0"))
        expected = gross - fees - refunds
        observed = _money(payout.values["net_amount"], payout_path.name, payout.line, "net_amount")
        delta = observed - expected
        if abs(delta) > allowed_tolerance:
            exceptions.append(_exception(
                "payout_amount_mismatch", pid, payout_path.name, payout.line, "",
                str(observed), str(expected),
                f"Observed minus calculated = {delta}; calculated as gross - fee - refund",
                ",".join(f"{tx_path.name}:{r.line}" for r in rows),
            ))

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    fields = ["exception_type", "payout_id", "source_file", "source_row",
              "transaction_id", "observed_amount", "expected_amount", "evidence_rows", "reason"]
    exceptions.sort(key=lambda x: (x["payout_id"], x["exception_type"], int(x["source_row"] or 0)))
    with (output / "exceptions.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(exceptions)
    summary = [
        "# Payout exception analysis", "",
        f"- Payout rows: {len(payout_rows)}",
        f"- Transaction rows: {len(tx_rows)}",
        f"- Exceptions: {len(exceptions)}",
        f"- Amount tolerance: {allowed_tolerance}",
        "",
        "## Exception counts", "",
    ]
    counts: dict[str, int] = defaultdict(int)
    for item in exceptions:
        counts[item["exception_type"]] += 1
    if counts:
        summary.extend(f"- {kind}: {count}" for kind, count in sorted(counts.items()))
    else:
        summary.append("- No exceptions detected.")
    summary.extend(["", "## Calculation assumptions", "",
                    "Expected payout = sum(gross_amount) - sum(fee_amount) - sum(refund_amount).",
                    "All money values are parsed with Decimal. Confirm the selected platform's export semantics",
                    "before relying on this formula. This report is a diagnostic aid, not accounting advice.",
                    "Every finding points to a source file and CSV row; no input file or ledger is modified.", ""])
    (output / "summary.md").write_text("\n".join(summary), encoding="utf-8")
    return {"payout_rows": len(payout_rows), "transaction_rows": len(tx_rows),
            "exceptions": len(exceptions), "exceptions_csv": str(output / "exceptions.csv"),
            "summary_md": str(output / "summary.md")}


def _exception(kind: str, payout_id: str, filename: str, line: int,
               transaction_id: str, observed: str, expected: str, reason: str,
               evidence_rows: str = "") -> dict[str, str]:
    return {
        "exception_type": kind, "payout_id": payout_id, "source_file": filename,
        "source_row": str(line), "transaction_id": transaction_id,
        "observed_amount": observed, "expected_amount": expected,
        "evidence_rows": evidence_rows, "reason": reason,
    }
