import csv

import pytest

from self_funding.shopify import analyze_shopify_payouts


TX_HEADERS = [
    "Transaction Date", "Type", "Order", "Payout Status", "Payout Date",
    "Payout ID", "Amount", "Fee", "Net", "Currency",
]
PAYOUT_HEADERS = ["Payout Date", "Status", "Fees", "Total", "Currency", "Bank Reference"]


def write_csv(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


def tx(date, kind, order, payout_date, payout_id, amount, fee, net, currency="USD"):
    return {
        "Transaction Date": date, "Type": kind, "Order": order,
        "Payout Status": "paid", "Payout Date": payout_date,
        "Payout ID": payout_id, "Amount": amount, "Fee": fee,
        "Net": net, "Currency": currency,
    }


def test_shopify_adapter_checks_each_transaction_and_payout_total(tmp_path):
    transactions = tmp_path / "shopify_transactions.csv"
    payouts = tmp_path / "shopify_payouts.csv"
    write_csv(transactions, TX_HEADERS, [
        tx("2026-12-18", "charge", "#1001", "2026-12-19", "po_1", "100.00", "3.00", "97.00"),
        tx("2026-12-18", "refund", "#1002", "2026-12-19", "po_1", "-10.00", "0.00", "-10.00"),
        tx("2026-12-19", "charge", "#1003", "2026-12-20", "po_2", "50.00", "1.00", "49.00"),
    ])
    write_csv(payouts, PAYOUT_HEADERS, [
        {"Payout Date": "2026-12-19", "Status": "paid", "Fees": "3.00",
         "Total": "87.00", "Currency": "USD", "Bank Reference": "bank-1"},
        {"Payout Date": "2026-12-20", "Status": "paid", "Fees": "1.00",
         "Total": "49.00", "Currency": "USD", "Bank Reference": "bank-2"},
    ])
    result = analyze_shopify_payouts(transactions, tmp_path / "out", payouts)
    assert result["transaction_rows"] == 3
    assert result["payout_ids"] == 2
    assert result["exceptions"] == 0
    assert (tmp_path / "out" / "report.html").is_file()
    assert (tmp_path / "out" / "transaction_matches.csv").is_file()
    with (tmp_path / "out" / "transaction_matches.csv").open(encoding="utf-8") as handle:
        matches = list(csv.DictReader(handle))
    assert len(matches) == 3
    assert matches[0]["match_status"] == "matched_to_payout_id"
    html = (tmp_path / "out" / "report.html").read_text()
    assert "Shopify Payments Payout Exception Digest" in html
    assert "No exceptions detected" in html


def test_shopify_adapter_flags_transaction_net_and_payout_mismatch(tmp_path):
    transactions = tmp_path / "transactions.csv"
    payouts = tmp_path / "payouts.csv"
    write_csv(transactions, TX_HEADERS, [
        tx("2026-12-18", "charge", "#1001", "2026-12-19", "po_1", "100", "3", "96"),
    ])
    write_csv(payouts, PAYOUT_HEADERS, [
        {"Payout Date": "2026-12-19", "Status": "paid", "Fees": "3",
         "Total": "95", "Currency": "USD", "Bank Reference": "bank-1"},
    ])
    result = analyze_shopify_payouts(transactions, tmp_path / "out", payouts)
    with (tmp_path / "out" / "exceptions.csv").open(encoding="utf-8") as handle:
        kinds = {row["exception_type"] for row in csv.DictReader(handle)}
    assert result["exceptions"] == 2
    assert kinds == {"transaction_net_mismatch", "payout_total_mismatch"}


def test_shopify_adapter_does_not_guess_ambiguous_summary_matches(tmp_path):
    transactions = tmp_path / "transactions.csv"
    payouts = tmp_path / "payouts.csv"
    write_csv(transactions, TX_HEADERS, [
        tx("2026-12-18", "charge", "#1001", "2026-12-19", "po_1", "100", "3", "97"),
        tx("2026-12-18", "charge", "#1002", "2026-12-19", "po_2", "50", "1", "49"),
    ])
    write_csv(payouts, PAYOUT_HEADERS, [
        {"Payout Date": "2026-12-19", "Status": "paid", "Fees": "4",
         "Total": "146", "Currency": "USD", "Bank Reference": "bank-1"},
    ])
    result = analyze_shopify_payouts(transactions, tmp_path / "out", payouts)
    with (tmp_path / "out" / "exceptions.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert result["exceptions"] == 1
    assert rows[0]["exception_type"] == "ambiguous_payout_summary_match"


def test_shopify_adapter_marks_pending_without_payout_id(tmp_path):
    transactions = tmp_path / "transactions.csv"
    write_csv(transactions, TX_HEADERS, [
        tx("2026-12-18", "charge", "#1001", "", "", "100", "3", "97"),
    ])
    result = analyze_shopify_payouts(transactions, tmp_path / "out")
    with (tmp_path / "out" / "exceptions.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert result["exceptions"] == 1
    assert rows[0]["exception_type"] == "transaction_without_payout"
    assert "pending" in rows[0]["reason"]


def test_shopify_adapter_escapes_html_content(tmp_path):
    transactions = tmp_path / "transactions.csv"
    write_csv(transactions, TX_HEADERS, [
        tx("2026-12-18", "charge<script>", "<img src=x>", "2026-12-19",
           "po_1", "100", "3", "96"),
    ])
    analyze_shopify_payouts(transactions, tmp_path / "out")
    html = (tmp_path / "out" / "report.html").read_text()
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_shopify_adapter_rejects_non_shopify_schema(tmp_path):
    transactions = tmp_path / "wrong.csv"
    transactions.write_text("date,amount\n2026-01-01,1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="not a supported Shopify CSV"):
        analyze_shopify_payouts(transactions, tmp_path / "out")
