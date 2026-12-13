import pytest
from fastapi.testclient import TestClient

from app.main import create_app

MEMBERS = ["Dev", "Rhea", "Asha"]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", str(tmp_path / "test.db"))
    return TestClient(create_app())


@pytest.fixture
def group_id(client):
    body = {"name": "Friday dinner", "participants": MEMBERS}
    return client.post("/groups", json=body).json()["id"]


def add_expense(client, group_id, **changes):
    body = {"payer": "Asha", "amount": "100.00", "description": "dinner", **changes}
    return client.post(f"/groups/{group_id}/expenses", json=body)


def test_leftover_rupee_goes_to_the_earlier_name(client, group_id):
    created = add_expense(client, group_id)
    assert created.status_code == 201
    assert created.json()["participants"] == MEMBERS
    settlement = client.get(f"/groups/{group_id}/settlement").json()
    assert settlement == {
        "transfers": [
            {"from": "Dev", "to": "Asha", "amount": "34.00"},
            {"from": "Rhea", "to": "Asha", "amount": "33.00"},
        ]
    }


def test_paying_only_for_yourself_creates_no_transfer(client, group_id):
    add_expense(client, group_id, participants=["Asha"])
    assert client.get(f"/groups/{group_id}/settlement").json() == {"transfers": []}
    summary = client.get(f"/groups/{group_id}/summary").json()
    assert summary == {"summary": "Friday dinner is settled"}


def test_summary_lists_each_transfer(client, group_id, monkeypatch):
    monkeypatch.delenv("CURRENCY", raising=False)
    add_expense(client, group_id)
    summary = client.get(f"/groups/{group_id}/summary").json()["summary"]
    assert summary == "Friday dinner | Dev pays Asha Rs 34.00 | Rhea pays Asha Rs 33.00"


def test_names_are_stored_as_given(client):
    body = {"name": "Ann's", "participants": ["O'Brien", " Dev "]}
    group_id = client.post("/groups", json=body).json()["id"]
    assert client.get(f"/groups/{group_id}").json() == {"id": group_id, **body}


@pytest.mark.parametrize(
    "changes",
    [
        {"payer": "Zed"},
        {"amount": "abc"},
        {"amount": "0.00"},
        {"amount": 10},
        {"description": 5},
        {"participants": []},
        {"participants": ["Zed"]},
        {"participants": ["Dev", "Dev"]},
    ],
)
def test_rejects_a_bad_expense(client, group_id, changes):
    assert add_expense(client, group_id, **changes).status_code == 400


@pytest.mark.parametrize(
    "body",
    [
        {"name": " ", "participants": ["Dev"]},
        {"name": "Trip", "participants": []},
        {"name": "Trip", "participants": [" "]},
        {"name": "Trip", "participants": ["Dev", "Dev"]},
    ],
)
def test_rejects_a_bad_group(client, body):
    assert client.post("/groups", json=body).status_code == 400


@pytest.mark.parametrize("group_id", [999, 10**30])
def test_missing_group_is_404(client, group_id):
    assert client.get(f"/groups/{group_id}").status_code == 404
    assert client.get(f"/groups/{group_id}/settlement").status_code == 404
    assert client.get(f"/groups/{group_id}/summary").status_code == 404
    assert add_expense(client, group_id).status_code == 404


def test_one_person_can_owe_two_payers(client, group_id):
    for payer in ["Asha", "Rhea"]:
        add_expense(client, group_id, payer=payer, amount="10.00", participants=["Dev"])
    assert client.get(f"/groups/{group_id}/settlement").json() == {
        "transfers": [
            {"from": "Dev", "to": "Rhea", "amount": "10.00"},
            {"from": "Dev", "to": "Asha", "amount": "10.00"},
        ]
    }
