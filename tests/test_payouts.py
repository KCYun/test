import csv

import pytest

from self_funding.payouts import analyze_payouts


def _write(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


def test_payout_analysis_outputs_traceable_mismatch(tmp_path):
    payouts = tmp_path / "payouts.csv"
    tx = tmp_path / "transactions.csv"
    out = tmp_path / "out"
    _write(payouts, ["payout_id", "payout_date", "currency", "net_amount"], [
        {"payout_id": "P1", "payout_date": "2026-12-20", "currency": "USD", "net_amount": "89.00"},
    ])
    _write(tx, ["payout_id", "transaction_id", "transaction_date", "currency",
                "gross_amount", "fee_amount", "refund_amount"], [
        {"payout_id": "P1", "transaction_id": "T1", "transaction_date": "2026-12-19",
         "currency": "USD", "gross_amount": "100.00", "fee_amount": "3.00", "refund_amount": "5.00"},
    ])
    result = analyze_payouts(payouts, tx, out)
    assert result["exceptions"] == 1
    with (out / "exceptions.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["exception_type"] == "payout_amount_mismatch"
    assert rows[0]["source_row"] == "2"
    assert rows[0]["expected_amount"] == "92.00"
    assert rows[0]["evidence_rows"] == "transactions.csv:2"


def test_payout_analysis_flags_unmatched_and_duplicate_transaction(tmp_path):
    payouts = tmp_path / "payouts.csv"
    tx = tmp_path / "transactions.csv"
    out = tmp_path / "out"
    _write(payouts, ["payout_id", "payout_date", "currency", "net_amount"], [
        {"payout_id": "P1", "payout_date": "2026-12-20", "currency": "USD", "net_amount": "10"},
    ])
    _write(tx, ["payout_id", "transaction_id", "transaction_date", "currency",
                "gross_amount", "fee_amount", "refund_amount"], [
        {"payout_id": "P1", "transaction_id": "T1", "transaction_date": "2026-12-19",
         "currency": "USD", "gross_amount": "10", "fee_amount": "0", "refund_amount": "0"},
        {"payout_id": "P2", "transaction_id": "T1", "transaction_date": "2026-12-19",
         "currency": "USD", "gross_amount": "10", "fee_amount": "0", "refund_amount": "0"},
    ])
    result = analyze_payouts(payouts, tx, out)
    assert result["exceptions"] == 2
    with (out / "exceptions.csv").open(encoding="utf-8") as handle:
        kinds = {row["exception_type"] for row in csv.DictReader(handle)}
    assert kinds == {"unmatched_transaction", "duplicate_transaction_id"}


def test_invalid_decimal_fails_with_row_context(tmp_path):
    payouts = tmp_path / "payouts.csv"
    tx = tmp_path / "transactions.csv"
    _write(payouts, ["payout_id", "payout_date", "currency", "net_amount"], [
        {"payout_id": "P1", "payout_date": "2026-12-20", "currency": "USD", "net_amount": "10"},
    ])
    _write(tx, ["payout_id", "transaction_id", "transaction_date", "currency",
                "gross_amount", "fee_amount", "refund_amount"], [
        {"payout_id": "P1", "transaction_id": "T1", "transaction_date": "2026-12-19",
         "currency": "USD", "gross_amount": "oops", "fee_amount": "0", "refund_amount": "0"},
    ])
    with pytest.raises(ValueError, match="transactions.csv:2"):
        analyze_payouts(payouts, tx, tmp_path / "out")
