"""Customer category (set by the Manager) and balance band (automatic)."""
import pytest

import security
from conftest import auth, make_customer, manager_token, app_module
from models import db, Bank_employee, Account


# ---------- unit ----------
@pytest.mark.parametrize("balance,level", [(0, 1), (999_999.99, 1), (1_000_000, 2), (4_999_999, 2), (5_000_000, 3), (9e9, 3), (None, 1)])
def test_tier_bands(balance, level):
    assert app_module._tier_of(balance)[0] == level


def test_unknown_segment_falls_back_to_normal():
    class C: segment = "VIP??"
    assert app_module._segment_of(C()) == "Normal"


# ---------- integration ----------
@pytest.fixture(scope="module")
def setup():
    client = app_module.app.test_client()
    cust = make_customer(client, name="Seg Customer")
    other = make_customer(client, name="Seg Other")
    with app_module.app.app_context():
        e = Bank_employee(name="Seg Emp", email="seg.emp@giro.com", password="x", status="Active", designation="KYC Officer",
                          contact_number="9123400001", manager_id=1)
        db.session.add(e); db.session.commit()
        et = security.make_token("employee", e.id)
    return cust, other, manager_token(client), et


def test_manager_sets_category_and_staff_see_it(client, setup):
    cust, _, mt, et = setup
    r = client.put(f"/api/manager/customers/{cust['id']}/segment", json={"segment": "Premium"}, headers=auth(mt))
    assert r.status_code == 200 and r.get_json()["customer"]["segment"] == "Premium"
    assert r.get_json()["customer"]["segment_color"] == "#c9a227"
    rows = client.get("/api/staff/customers", headers=auth(et)).get_json()
    me = next(x for x in rows if x["id"] == cust["id"])
    assert me["segment"] == "Premium" and me["tier"] == 1 and me["tier_label"] == "Below ₹10L"
    assert len(client.get("/api/staff/segments", headers=auth(et)).get_json()["segments"]) == 5


def test_bad_category_refused(client, setup):
    cust, _, mt, _ = setup
    assert client.put(f"/api/manager/customers/{cust['id']}/segment", json={"segment": "Gold"}, headers=auth(mt)).status_code == 400
    assert client.put("/api/manager/customers/99999/segment", json={"segment": "HNI"}, headers=auth(mt)).status_code == 404


def test_only_manager_can_change_category(client, setup):
    cust, _, _, et = setup
    for tok in (et, cust["token"]):
        assert client.put(f"/api/manager/customers/{cust['id']}/segment", json={"segment": "HNI"}, headers=auth(tok)).status_code == 403


def test_customer_cannot_see_staff_lists(client, setup):
    cust = setup[0]
    assert client.get("/api/staff/customers", headers=auth(cust["token"])).status_code == 403
    assert client.get("/api/staff/segments", headers=auth(cust["token"])).status_code == 403


def test_customer_card_style_has_no_names_and_follows_balance(client, setup):
    cust, other, mt, _ = setup
    client.put(f"/api/manager/customers/{cust['id']}/segment", json={"segment": "HNI"}, headers=auth(mt))
    with app_module.app.app_context():
        Account.query.filter_by(customer_id=cust["id"]).first().balance = 7_500_000
        db.session.commit()
    r = client.get(f"/customer/card-style/{cust['id']}", headers=auth(cust["token"]))
    data = r.get_json()
    assert r.status_code == 200 and set(data) == {"accent", "dots"}
    assert data == {"accent": "#7c3aed", "dots": 3}
    assert not any(w in r.get_data(as_text=True) for w in ("HNI", "Premium", "segment", "tier"))
    # someone else's card style is refused
    assert client.get(f"/customer/card-style/{cust['id']}", headers=auth(other["token"])).status_code == 403
