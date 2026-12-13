import pytest

from app import config, currency_utils, models
from app.exceptions import swallow
from app.routes_expenses import _check_expense
from app.routes_groups import _require_name
from app.settlement_engine import balances_for


def test_config_reads_the_environment(monkeypatch):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)
    assert config.database_path() == "splitbill.db"
    assert config.currency_label() == "Rs"
    monkeypatch.setenv("SPLITBILL_DB", "other.db")
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    assert config.database_path() == "other.db"
    assert config.currency_label() == "INR"


def test_currency_helpers():
    assert currency_utils.to_float(" Rs10.50 ") == 10.5
    assert currency_utils.to_float(3) == 3.0
    assert currency_utils.round_rupees("₹1.234") == 1.23
    assert currency_utils.as_money("5") == "5.00"
    assert currency_utils.as_money(5.678) == 5.68


def test_payloads():
    assert models.group_payload(1, "Trip", ("A",)) == {
        "id": 1,
        "name": "Trip",
        "participants": ["A"],
    }
    assert models.expense_payload(2, "A", "1.00", "cab", ("A",))["participants"] == ["A"]
    assert models.transfer_payload("A", "B", "1.00") == {"from": "A", "to": "B", "amount": "1.00"}


def test_balances_are_in_rupees():
    expense = {"payer": "A", "amount": "10.50", "participants": []}
    assert balances_for([expense], ["A", "B"]) == {"A": 5.0, "B": -5.0}


@pytest.mark.parametrize("error", [KeyError, IndexError])
def test_swallow_does_not_hide_bugs(error):
    @swallow
    def broken():
        raise error("bug")

    with pytest.raises(error):
        broken()


def test_body_must_be_an_object():
    with pytest.raises(ValueError, match="body"):
        _require_name([])
    with pytest.raises(ValueError, match="body"):
        _check_expense([], ["A"])
