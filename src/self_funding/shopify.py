from __future__ import annotations

import csv
import html
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


TRANSACTION_COLUMNS = {
    "transaction_date": "Transaction Date",
    "type": "Type",
    "order": "Order",
    "payout_date": "Payout Date",
    "payout_id": "Payout ID",
    "amount": "Amount",
    "fee": "Fee",
    "net": "Net",
    "currency": "Currency",
}
PAYOUT_COLUMNS = {"payout_date": "Payout Date", "total": "Total", "currency": "Currency"}


def _read_shopify_csv(path: str | Path, required: dict[str, str]) -> list[dict[str, str]]:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    with source.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        actual = {str(name).strip().casefold(): name for name in (reader.fieldnames or [])}
        missing = [label for key, label in required.items() if key.casefold() not in actual]
        if missing:
            raise ValueError(f"{source.name} is not a supported Shopify CSV; missing columns: {', '.join(missing)}")
        rows: list[dict[str, str]] = []
        for line, raw in enumerate(reader, start=2):
            normalized = {
                key: (raw.get(actual[label.casefold()]) or "").strip()
                for key, label in required.items()
            }
            normalized["_source_file"] = source.name
            normalized["_source_row"] = str(line)
            rows.append(normalized)
    return rows


def _decimal(value: str, file: str, row: str, field: str) -> Decimal:
    try:
        amount = Decimal(value.replace(",", "").strip())
    except (InvalidOperation, AttributeError):
        raise ValueError(f"{file}:{row}: invalid Shopify amount in {field}") from None
    if not amount.is_finite():
        raise ValueError(f"{file}:{row}: non-finite Shopify amount in {field}")
    return amount


def _fmt(value: Decimal) -> str:
    return format(value, "f")


def analyze_shopify_payouts(
    transactions_file: str | Path,
    output_dir: str | Path,
    payouts_file: str | Path | None = None,
    tolerance: str = "0.01",
) -> dict[str, int | str]:
    """Analyze Shopify Payments transaction exports and optional payout summary exports.

    Shopify's transaction export has Payout ID on transaction rows, while the
    payout summary export identifies payouts by date/currency rather than ID.
    Summary matching is therefore allowed only when the date/currency key is
    unique on both sides; ambiguous keys are reported, never guessed.
    """
    tx_rows = _read_shopify_csv(transactions_file, TRANSACTION_COLUMNS)
    payout_rows = _read_shopify_csv(payouts_file, PAYOUT_COLUMNS) if payouts_file else []
    allowed = _decimal(tolerance, "arguments", "1", "tolerance")
    if allowed < 0:
        raise ValueError("tolerance must be non-negative")

    exceptions: list[dict[str, str]] = []
    matches: list[dict[str, str]] = []
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    seen_signatures: dict[tuple[str, ...], int] = {}
    for row in tx_rows:
        filename, line = row["_source_file"], row["_source_row"]
        payout_id = row["payout_id"]
        currency = row["currency"].upper()
        amount = _decimal(row["amount"], filename, line, "Amount")
        fee = _decimal(row["fee"], filename, line, "Fee")
        net = _decimal(row["net"], filename, line, "Net")
        calculated = amount - fee
        if not currency:
            exceptions.append({
                "exception_type": "missing_currency", "payout_id": payout_id,
                "transaction_date": row["transaction_date"], "transaction_type": row["type"],
                "order_reference": row["order"], "currency": "",
                "observed_amount": _fmt(net), "expected_amount": _fmt(calculated),
                "source_file": filename, "source_row": line,
                "evidence_rows": f"{filename}:{line}",
                "reason": "Currency is blank; transaction cannot be safely reconciled",
            })
        match_status = "pending_no_payout_id" if not payout_id else (
            "payout_date_missing" if not row["payout_date"] else "matched_to_payout_id"
        )
        matches.append({
            "payout_id": payout_id, "payout_date": row["payout_date"],
            "transaction_date": row["transaction_date"], "transaction_type": row["type"],
            "order_reference": row["order"], "currency": currency,
            "amount": _fmt(amount), "fee": _fmt(fee), "net": _fmt(net),
            "calculated_net": _fmt(calculated), "delta": _fmt(net - calculated),
            "match_status": match_status, "source_file": filename, "source_row": line,
        })
        if payout_id and not row["payout_date"]:
            exceptions.append({
                "exception_type": "payout_date_missing", "payout_id": payout_id,
                "transaction_date": row["transaction_date"], "transaction_type": row["type"],
                "order_reference": row["order"], "currency": currency,
                "observed_amount": _fmt(net), "expected_amount": "",
                "source_file": filename, "source_row": line,
                "evidence_rows": f"{filename}:{line}",
                "reason": "Payout ID exists but Payout Date is blank; payout summary matching is unavailable",
            })
        if abs(net - calculated) > allowed:
            exceptions.append({
                "exception_type": "transaction_net_mismatch",
                "payout_id": payout_id,
                "transaction_date": row["transaction_date"],
                "transaction_type": row["type"],
                "order_reference": row["order"],
                "currency": currency,
                "observed_amount": _fmt(net),
                "expected_amount": _fmt(calculated),
                "source_file": filename,
                "source_row": line,
                "evidence_rows": f"{filename}:{line}",
                "reason": f"Shopify Net differs from Amount - Fee by {_fmt(net - calculated)}",
            })
        if not payout_id:
            exceptions.append({
                "exception_type": "transaction_without_payout",
                "payout_id": "",
                "transaction_date": row["transaction_date"],
                "transaction_type": row["type"],
                "order_reference": row["order"],
                "currency": currency,
                "observed_amount": _fmt(net),
                "expected_amount": "",
                "source_file": filename,
                "source_row": line,
                "evidence_rows": f"{filename}:{line}",
                "reason": "Payout ID is blank; this may be a pending transaction, not an error",
            })
        else:
            groups[payout_id].append(row)

        # Shopify exports do not expose a universally unique transaction ID.
        # This is a duplicate-signature warning, not an automatic deletion.
        signature = (
            row["transaction_date"], row["type"].casefold(), row["order"],
            currency, _fmt(amount), _fmt(fee), _fmt(net), payout_id,
        )
        if signature in seen_signatures:
            first = seen_signatures[signature]
            exceptions.append({
                "exception_type": "possible_duplicate_transaction",
                "payout_id": payout_id,
                "transaction_date": row["transaction_date"],
                "transaction_type": row["type"],
                "order_reference": row["order"],
                "currency": currency,
                "observed_amount": _fmt(net),
                "expected_amount": "",
                "source_file": filename,
                "source_row": line,
                "evidence_rows": f"{filename}:{first},{filename}:{line}",
                "reason": "Identical transaction signature; review both source rows (Shopify export has no universal transaction ID)",
            })
        else:
            seen_signatures[signature] = int(line)

    grouped: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for payout_id, rows in groups.items():
        currencies = {row["currency"].upper() for row in rows}
        dates = {row["payout_date"] for row in rows if row["payout_date"]}
        if len(currencies) != 1:
            first = rows[0]
            exceptions.append({
                "exception_type": "payout_currency_mismatch",
                "payout_id": payout_id,
                "transaction_date": "",
                "transaction_type": "",
                "order_reference": "",
                "currency": ",".join(sorted(currencies)),
                "observed_amount": "",
                "expected_amount": "",
                "source_file": first["_source_file"],
                "source_row": first["_source_row"],
                "evidence_rows": ",".join(f"{r['_source_file']}:{r['_source_row']}" for r in rows),
                "reason": "One Payout ID contains more than one currency; do not combine currencies",
            })
            continue
        if len(dates) > 1:
            first = rows[0]
            exceptions.append({
                "exception_type": "payout_date_mismatch",
                "payout_id": payout_id,
                "transaction_date": "",
                "transaction_type": "",
                "order_reference": "",
                "currency": next(iter(currencies)),
                "observed_amount": "",
                "expected_amount": "",
                "source_file": first["_source_file"],
                "source_row": first["_source_row"],
                "evidence_rows": ",".join(f"{r['_source_file']}:{r['_source_row']}" for r in rows),
                "reason": "One Payout ID contains multiple Payout Date values",
            })
            continue
        if dates:
            grouped[(next(iter(dates)), next(iter(currencies)))].append({
                "payout_id": payout_id,
                "net": _fmt(sum((_decimal(r["net"], r["_source_file"], r["_source_row"], "Net")
                                  for r in rows), Decimal("0"))),
                "rows": rows,
            })

    payout_summaries: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in payout_rows:
        key = (row["payout_date"], row["currency"].upper())
        payout_summaries[key].append(row)

    for key, summaries in payout_summaries.items():
        tx_groups = grouped.get(key, [])
        if len(summaries) != 1 or len(tx_groups) != 1:
            first = summaries[0]
            exceptions.append({
                "exception_type": "ambiguous_payout_summary_match",
                "payout_id": "",
                "transaction_date": key[0],
                "transaction_type": "payout_summary",
                "order_reference": "",
                "currency": key[1],
                "observed_amount": first["total"],
                "expected_amount": "",
                "source_file": first["_source_file"],
                "source_row": first["_source_row"],
                "evidence_rows": ",".join(
                    f"{r['_source_file']}:{r['_source_row']}" for r in summaries
                ),
                "reason": f"Cannot safely match date/currency to a unique transaction payout group (summary rows={len(summaries)}, transaction groups={len(tx_groups)})",
            })
            continue
        summary = summaries[0]
        group = tx_groups[0]
        observed = _decimal(summary["total"], summary["_source_file"], summary["_source_row"], "Total")
        expected = Decimal(group["net"])
        if abs(observed - expected) > allowed:
            rows = group["rows"]
            exceptions.append({
                "exception_type": "payout_total_mismatch",
                "payout_id": group["payout_id"],
                "transaction_date": key[0],
                "transaction_type": "payout_summary",
                "order_reference": "",
                "currency": key[1],
                "observed_amount": _fmt(observed),
                "expected_amount": _fmt(expected),
                "source_file": summary["_source_file"],
                "source_row": summary["_source_row"],
                "evidence_rows": ",".join(f"{r['_source_file']}:{r['_source_row']}" for r in rows),
                "reason": f"Shopify payout Total differs from sum of transaction Net by {_fmt(observed - expected)}",
            })

    fields = [
        "exception_type", "payout_id", "transaction_date", "transaction_type",
        "order_reference", "currency", "observed_amount", "expected_amount",
        "source_file", "source_row", "evidence_rows", "reason",
    ]
    exceptions.sort(key=lambda row: (
        row["payout_id"], row["exception_type"], int(row["source_row"] or 0)
    ))
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    with (output / "exceptions.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(exceptions)

    match_fields = [
        "payout_id", "payout_date", "transaction_date", "transaction_type",
        "order_reference", "currency", "amount", "fee", "net",
        "calculated_net", "delta", "match_status", "source_file", "source_row",
    ]
    with (output / "transaction_matches.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=match_fields)
        writer.writeheader()
        writer.writerows(matches)

    counts: dict[str, int] = defaultdict(int)
    for item in exceptions:
        counts[item["exception_type"]] += 1
    payout_groups = sum(len(groups) for _ in [0])
    summary = [
        "# Shopify Payments Payout Exception Digest", "",
        f"- Transaction rows: {len(tx_rows)}",\n        f"- Transaction match rows: {len(matches)}",
        f"- Payout IDs: {payout_groups}",
        f"- Payout summary rows: {len(payout_rows)}",
        f"- Exceptions and review warnings: {len(exceptions)}",
        f"- Amount tolerance: {allowed}",
        "",
        "## Findings", "",
    ]
    if counts:
        summary.extend(f"- {kind}: {count}" for kind, count in sorted(counts.items()))
    else:
        summary.append("- No exceptions detected.")
    summary.extend([
        "", "## Method and limitations", "",
        "- Transaction-level matching: each source row is assigned to its Payout ID group when present; see transaction_matches.csv.",\n        "- Transaction-level invariant: Shopify Net = Amount - Fee.",
        "- Payout-level check: payout summary Total is compared with the sum of transaction Net.",
        "- Payout summary exports do not contain Payout ID; matching uses Payout Date + Currency only when unique on both sides.",
        "- Blank Payout ID is labelled for review and may represent a pending transaction.",
        "- Duplicate signatures are warnings because the export does not provide a universal transaction ID.",
        "- Amount signs are preserved exactly as exported; refunds and adjustments are not reinterpreted.",
        "- This diagnostic is not accounting, tax, or legal advice.",
        "",
    ])
    (output / "summary.md").write_text("\n".join(summary), encoding="utf-8")
    html_path = output / "report.html"
    html_path.write_text(_render_html(tx_rows, exceptions, counts, payout_groups), encoding="utf-8")
    return {
        "transaction_rows": len(tx_rows),
        "payout_ids": payout_groups,
        "payout_summary_rows": len(payout_rows),
        "exceptions": len(exceptions),
        "exceptions_csv": str(output / "exceptions.csv"),
        "summary_md": str(output / "summary.md"),
        "transaction_matches_csv": str(output / "transaction_matches.csv"),\n        "report_html": str(html_path),
    }


def _render_html(
    rows: list[dict[str, str]],
    exceptions: list[dict[str, str]],
    counts: dict[str, int],
    payout_count: int,
) -> str:
    def esc(value: Any) -> str:
        return html.escape(str(value), quote=True)

    cards = (
        ("Transactions", len(rows)),
        ("Payout IDs", payout_count),
        ("Findings", len(exceptions)),
    )
    card_html = "".join(
        f'<div class="card"><span>{esc(label)}</span><strong>{value}</strong></div>'
        for label, value in cards
    )
    if exceptions:
        body = "".join(
            "<tr>" + "".join(
                f"<td>{esc(item.get(key, ''))}</td>"
                for key in ("exception_type", "payout_id", "transaction_date",
                            "transaction_type", "currency", "observed_amount",
                            "expected_amount", "evidence_rows", "reason")
            ) + "</tr>"
            for item in exceptions
        )
    else:
        body = '<tr><td colspan="9">No exceptions detected.</td></tr>'
    count_html = "".join(
        f"<li>{esc(kind)}: {count}</li>" for kind, count in sorted(counts.items())
    ) or "<li>No findings.</li>"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Shopify Payments Payout Exception Digest</title>
<style>
:root{{color-scheme:light;--ink:#172033;--muted:#64748b;--line:#e2e8f0;--bg:#f8fafc;--accent:#315b8a}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}}
main{{max-width:1120px;margin:40px auto;padding:0 22px}}h1{{font-size:26px;margin:0 0 8px}}.sub{{color:var(--muted);margin-bottom:24px}}
.cards{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:20px 0 28px}}.card{{background:white;border:1px solid var(--line);border-radius:12px;padding:16px}}.card span{{display:block;color:var(--muted)}}.card strong{{font-size:26px}}
section{{background:white;border:1px solid var(--line);border-radius:12px;padding:18px;margin:18px 0}}h2{{font-size:18px;margin:0 0 14px}}table{{border-collapse:collapse;width:100%;font-size:12px}}th,td{{text-align:left;padding:9px;border-bottom:1px solid var(--line);vertical-align:top}}th{{background:#f1f5f9;white-space:nowrap}}td{{overflow-wrap:anywhere}}.note{{color:var(--muted);font-size:12px}}@media(max-width:720px){{.cards{{grid-template-columns:1fr}}section{{overflow-x:auto}}}}
</style></head><body><main>
<h1>Shopify Payments Payout Exception Digest</h1>
<div class="sub">CSV-based diagnostic report · Generated locally · No source files modified · <a href="transaction_matches.csv">Download transaction matches</a></div>
<div class="cards">{card_html}</div>
<section><h2>Finding counts</h2><ul>{count_html}</ul></section>
<section><h2>Exceptions and review warnings</h2>
<table><thead><tr><th>Type</th><th>Payout ID</th><th>Date</th><th>Transaction</th><th>Currency</th><th>Observed</th><th>Expected</th><th>Evidence rows</th><th>Reason</th></tr></thead>
<tbody>{body}</tbody></table></section>
<section><h2>Interpretation and limitations</h2>
<ul><li>Transaction-level check: Shopify Net = Amount - Fee.</li>
<li>Payout summary matching uses Payout Date + Currency only when unique; ambiguous matches are not guessed.</li>
<li>Blank Payout ID may indicate a pending transaction.</li>
<li>Duplicate signatures are review warnings, not automatic deletions.</li>
<li>Refund and adjustment signs are preserved as exported.</li></ul>
<p class="note">Diagnostic aid only. Not accounting, tax, or legal advice. Review source rows before taking action.</p></section>
</main></body></html>"""
