"""Direct cash deposit at the branch: a Manager or Cashier credits a customer's account
straight away (no Add-Money request), and the ledger says WHO deposited it."""
import pytest

from conftest import auth, db_query, make_customer, manager_token, app_module


@pytest.fixture(scope="module")
def walkin(app):
    return make_customer(app.test_client(), "Walkin Sharma")


def _staff(client, email, designation, status="Active"):
    client.post("/api/employee/register", json={"name": f"Staff {designation}", "email": email,
                                                "password": "Emp@123", "contact_number": "9111100000"})
    with app_module.app.app_context():
        app_module.db.session.connection().exec_driver_sql(
            "update bank_employee set status=?, designation=? where email=?", (status, designation, email))
        app_module.db.session.commit()
    r = client.post("/api/employee/login", json={"email": email, "password": "Emp@123"})
    assert r.status_code == 201, r.get_json()
    emp_id = db_query("select id, name from bank_employee where email=?", email)[0]
    return auth(r.get_json()["token"]), emp_id


@pytest.fixture(scope="module")
def cashier(app):
    return _staff(app.test_client(), "cd.cashier@giro.com", "Cashier / Teller")


def balance(cid):
    return db_query("select balance from accounts where customer_id=?", cid)[0][0]


def test_cashier_deposits_cash_directly_and_balance_goes_up(client, walkin, cashier):
    h, (emp_id, emp_name) = cashier
    b0 = balance(walkin["id"])
    r = client.post("/api/staff/cash-deposit", headers=h, json={"account_number": walkin["account"], "amount": 5000})
    assert r.status_code == 201, r.get_json()
    d = r.get_json()["deposit"]
    assert balance(walkin["id"]) == b0 + 5000
    assert d["balance_after"] == b0 + 5000
    assert d["staff_name"] == emp_name and d["staff_id"] == emp_id and d["staff_role"] == "cashier"
    assert d["receipt_no"].startswith("CD-")
    # no add-money request was needed / created
    assert db_query("select count(*) from fund_request where customer_id=?", walkin["id"])[0][0] == 0


def test_ledger_reference_names_the_employee(client, walkin, cashier):
    h, (emp_id, emp_name) = cashier
    d = client.post("/api/staff/cash-deposit", headers=h,
                    json={"account_number": walkin["account"], "amount": 750, "depositor_name": "Ramesh (brother)"}).get_json()["deposit"]
    desc = db_query("select description, transaction_type, amount from transactions where id="
                    "(select transaction_id from cash_deposit where id=?)", d["id"])[0]
    assert desc[1] == "credit" and desc[2] == 750
    assert desc[0].startswith("Cash deposit at branch")
    assert f"Deposited by {emp_name} (Cashier, Staff ID {emp_id})" in desc[0]
    assert d["receipt_no"] in desc[0] and "Depositor: Ramesh (brother)" in desc[0]
    # the customer sees the same line in their own transaction history
    r = client.get(f"/customer/transactions/{walkin['id']}", headers=auth(walkin["token"]))
    assert r.status_code == 200 and emp_name in r.get_data(as_text=True)


def test_manager_can_deposit_too_and_is_named(client, walkin):
    h = auth(manager_token(client))
    r = client.post("/api/staff/cash-deposit", headers=h, json={"account_number": walkin["account"], "amount": 100})
    assert r.status_code == 201
    d = r.get_json()["deposit"]
    assert d["staff_role"] == "manager" and "(Branch Manager)" in d["deposited_by"]
    assert "Branch Manager, Staff ID" in d["description"]


def test_customer_gets_notified_with_staff_name(client, walkin, cashier, sent_emails):
    h, (_, emp_name) = cashier
    client.post("/api/staff/cash-deposit", headers=h, json={"account_number": walkin["account"], "amount": 42})
    mail = [m for m in sent_emails if m["to"] == walkin["email"]][-1]
    assert "Cash deposited" in mail["subject"] and emp_name in mail["text"]


def test_customer_cannot_deposit_into_own_account(client, walkin):
    b0 = balance(walkin["id"])
    r = client.post("/api/staff/cash-deposit", headers=auth(walkin["token"]),
                    json={"account_number": walkin["account"], "amount": 99999, "role": "manager", "staff_id": 1})
    assert r.status_code == 403 and balance(walkin["id"]) == b0


def test_no_token_is_refused(client, walkin):
    assert client.post("/api/staff/cash-deposit", json={"account_number": walkin["account"], "amount": 10}).status_code == 401


def test_non_cashier_employee_is_refused(client, walkin):
    h, _ = _staff(client, "cd.kyc@giro.com", "KYC Officer")
    b0 = balance(walkin["id"])
    assert client.post("/api/staff/cash-deposit", headers=h,
                       json={"account_number": walkin["account"], "amount": 10}).status_code == 403
    assert client.get("/api/staff/cash-deposits", headers=h).status_code == 403
    assert client.get("/api/staff/cash-deposit/customers?q=Walkin", headers=h).status_code == 403
    assert balance(walkin["id"]) == b0


@pytest.mark.parametrize("amount", [0, -50, "abc", 200000, 500000])
def test_bad_amounts_are_refused(client, walkin, cashier, amount):
    b0 = balance(walkin["id"])
    r = client.post("/api/staff/cash-deposit", headers=cashier[0], json={"account_number": walkin["account"], "amount": amount})
    assert r.status_code == 400 and balance(walkin["id"]) == b0


def test_unknown_account_is_404(client, cashier):
    assert client.post("/api/staff/cash-deposit", headers=cashier[0],
                       json={"account_number": "000000000000000", "amount": 10}).status_code == 404


def test_blocked_customer_cannot_receive_cash(client, cashier):
    c = make_customer(client, "Blocked Walkin")
    client.put(f"/api/manager/customers/{c['id']}/status", headers=auth(manager_token(client)), json={"action": "block"})
    b0 = balance(c["id"])
    r = client.post("/api/staff/cash-deposit", headers=cashier[0], json={"account_number": c["account"], "amount": 10})
    assert r.status_code == 400 and balance(c["id"]) == b0


def test_find_customer_by_account_or_name(client, walkin, cashier):
    h = cashier[0]
    by_acc = client.get(f"/api/staff/cash-deposit/customers?q={walkin['account']}", headers=h).get_json()["customers"]
    assert [x["customer_id"] for x in by_acc] == [walkin["id"]]
    by_name = client.get("/api/staff/cash-deposit/customers?q=walkin sharma", headers=h).get_json()["customers"]
    assert walkin["id"] in [x["customer_id"] for x in by_name]
    assert client.get("/api/staff/cash-deposit/customers?q=a", headers=h).get_json()["customers"] == []


def test_deposit_history_shows_who_deposited(client, walkin, cashier):
    h, (emp_id, emp_name) = cashier
    data = client.get("/api/staff/cash-deposits", headers=h).get_json()
    assert data["today"]["count"] >= 1 and data["staff"]["label"] == "Cashier"
    mine = client.get("/api/staff/cash-deposits?mine=1", headers=h).get_json()["deposits"]
    assert mine and all(x["staff_id"] == emp_id and x["staff_name"] == emp_name for x in mine)
    allrows = client.get("/api/staff/cash-deposits", headers=auth(manager_token(client))).get_json()["deposits"]
    assert any(x["staff_role"] == "manager" for x in allrows) and any(x["staff_role"] == "cashier" for x in allrows)


def test_add_money_approval_line_also_names_the_approver(client, walkin, cashier):
    rid = client.post("/customer/fund-requests", headers=auth(walkin["token"]),
                      json={"customer_id": walkin["id"], "amount": 300}).get_json()["request"]["id"]
    h, (_, emp_name) = cashier
    assert client.post(f"/api/staff/fund-requests/{rid}/approve", headers=h, json={}).status_code == 200
    desc = db_query("select description from transactions t join accounts a on a.id=t.account_id "
                    "where a.customer_id=? order by t.id desc", walkin["id"])[0][0]
    assert f"(Request #{rid}) approved by {emp_name} (Cashier)" in desc
