"""INTEGRATION TESTS - full flows through the real API (Flask routes + database + security together)."""
import io

import pytest

from conftest import PNG, auth, db_query, make_customer, manager_token, last_otp, app_module


@pytest.fixture(scope="module")
def alice(app):
    return make_customer(app.test_client(), "Alice Rao")


@pytest.fixture(scope="module")
def bob(app):
    return make_customer(app.test_client(), "Bob Khan")


def balance(cid):
    return db_query("select balance from accounts where customer_id=?", cid)[0][0]


# ---------------------------------------------------------------- 1. onboarding
def test_register_kyc_approve_login_flow(client, alice):
    assert alice["account"] and len(alice["account"]) == 15
    assert balance(alice["id"]) == 10000.0           # opening balance
    r = client.get(f"/customer/balance/{alice['id']}", headers=auth(alice["token"]))
    assert r.status_code == 200


def test_approve_same_kyc_twice_makes_no_second_account(client, alice):
    r = client.post(f"/manager/kyc/approve/{alice['kyc_id']}", json={}, headers=auth(manager_token(client)))
    assert r.status_code == 400
    assert db_query("select count(*) from accounts where customer_id=?", alice["id"])[0][0] == 1


def test_kyc_reject_keeps_customer_and_allows_reupload(client):
    r = client.post("/register", json={"full_name": "Reject Me", "email": "rej@example.com", "phone": "9000000099",
                                       "login_password": "a1", "transaction_password": "b1"})
    cid = r.get_json()["customer_id"]
    files = {k: (io.BytesIO(PNG), f"{k}.png") for k in ("aadhaar", "pan", "photo", "signature")}
    client.post(f"/kyc/upload/{cid}", data=files, content_type="multipart/form-data")
    kid = db_query("select id from kyc where customer_id=?", cid)[0][0]
    assert client.post(f"/manager/kyc/reject/{kid}", json={"comment": "blurry"},
                       headers=auth(manager_token(client))).status_code == 200
    assert db_query("select count(*) from customers where id=?", cid)[0][0] == 1
    r = client.post("/register", json={"full_name": "Reject Me", "email": "rej@example.com", "phone": "9000000099",
                                       "login_password": "a2", "transaction_password": "b2"})
    assert r.status_code == 200 and r.get_json()["customer_id"] == cid
    files = {k: (io.BytesIO(PNG), f"{k}.png") for k in ("aadhaar", "pan", "photo", "signature")}
    assert client.post(f"/kyc/upload/{cid}", data=files, content_type="multipart/form-data").status_code == 200
    assert db_query("select status from kyc where customer_id=?", cid) == [("pending",)]


# ---------------------------------------------------------------- 2. money movement
def test_beneficiary_then_transfer_with_otp(client, alice, bob):
    h = auth(alice["token"])
    r = client.post("/customer/add-beneficiary", headers=h, json={
        "customer_id": alice["id"], "name": "Bob Khan", "bank_name": "GIRO Bank",
        "account_number": bob["account"], "ifsc_code": "GIRO0001"})
    assert r.status_code == 200 and "otp" not in r.get_json()
    _, code = last_otp(alice["id"], "beneficiary")
    assert client.post("/customer/verify-beneficiary-otp", headers=h,
                       json={"customer_id": alice["id"], "otp": code}).status_code == 200
    with app_module.app.app_context():
        app_module.db.session.connection().exec_driver_sql(
            "update beneficiaries set cooling_period_end='2000-01-01 00:00:00' where customer_id=?", (alice["id"],))
        app_module.db.session.commit()

    a0, b0 = balance(alice["id"]), balance(bob["id"])
    r = client.post("/customer/initiate-transfer", headers=h,
                    json={"customer_id": alice["id"], "amount": 750, "beneficiary_account": bob["account"]})
    assert r.status_code == 200
    sid, code = last_otp(alice["id"], "transfer")
    # try to change the amount at confirm time -> the OTP-approved Rs 750 is used
    r = client.post("/customer/confirm-transfer", headers=h, json={
        "customer_id": alice["id"], "session_id": sid, "otp": code, "transaction_password": alice["txn_pw"],
        "amount": 9000, "beneficiary_account": bob["account"]})
    assert r.status_code == 200, r.get_json()
    assert balance(alice["id"]) == a0 - 750 and balance(bob["id"]) == b0 + 750


def test_wrong_transaction_password_moves_no_money(client, alice, bob):
    h = auth(alice["token"])
    a0 = balance(alice["id"])
    client.post("/customer/initiate-transfer", headers=h,
                json={"customer_id": alice["id"], "amount": 10, "beneficiary_account": bob["account"]})
    sid, code = last_otp(alice["id"], "transfer")
    r = client.post("/customer/confirm-transfer", headers=h, json={
        "customer_id": alice["id"], "session_id": sid, "otp": code, "transaction_password": "wrong"})
    assert r.status_code == 400 and balance(alice["id"]) == a0


def test_upi_payment_between_two_customers(client, alice, bob):
    h = auth(alice["token"])
    bob_upi = client.get(f"/customer/upi/{bob['id']}", headers=auth(bob["token"])).get_json()["upi_id"]
    r = client.get(f"/customer/upi/resolve?upi_id={bob_upi}&customer_id={alice['id']}", headers=h)
    assert r.status_code == 200 and r.get_json()["name"] == "Bob Khan"
    a0, b0 = balance(alice["id"]), balance(bob["id"])
    client.post("/customer/upi/initiate", headers=h, json={"customer_id": alice["id"], "upi_id": bob_upi, "amount": 120})
    sid, code = last_otp(alice["id"], "upi")
    r = client.post("/customer/upi/confirm", headers=h, json={
        "customer_id": alice["id"], "session_id": sid, "otp": code, "transaction_password": alice["txn_pw"], "amount": 1})
    assert r.status_code == 200
    assert balance(alice["id"]) == a0 - 120 and balance(bob["id"]) == b0 + 120


@pytest.mark.parametrize("kind,init_url,confirm_url,body", [
    ("bill", "/customer/initiate-pay-bill", "/customer/confirm-pay-bill",
     {"amount": 300, "bill_type": "Electricity", "biller": "BESCOM", "bill_account": "CA1"}),
    ("recharge", "/customer/initiate-recharge", "/customer/confirm-recharge",
     {"amount": 199, "recharge_type": "Mobile", "operator": "Jio", "number": "9876543210", "plan": "Rs 199"}),
    ("fastag", "/customer/initiate-fastag", "/customer/confirm-fastag",
     {"amount": 400, "vehicle_number": "KA01AB1234", "tag_id": "T1"}),
])
def test_bill_recharge_fastag_with_otp(client, alice, kind, init_url, confirm_url, body):
    h = auth(alice["token"])
    a0 = balance(alice["id"])
    assert client.post(init_url, headers=h, json=dict(body, customer_id=alice["id"])).status_code == 200
    sid, code = last_otp(alice["id"], kind)
    r = client.post(confirm_url, headers=h, json={"customer_id": alice["id"], "session_id": sid, "otp": code,
                                                  "transaction_password": alice["txn_pw"]})
    assert r.status_code == 200, r.get_json()
    assert round(a0 - balance(alice["id"]), 2) == body["amount"]


def test_spending_summary_matches_real_debits(client, alice):
    r = client.get(f"/customer/spending-categories/{alice['id']}?period=all", headers=auth(alice["token"]))
    data = r.get_json()
    debits = db_query("select sum(t.amount) from transactions t join accounts a on a.id=t.account_id "
                      "where a.customer_id=? and t.transaction_type='debit'", alice["id"])[0][0]
    assert r.status_code == 200 and round(data["total_spent"], 2) == round(debits, 2)
    assert round(sum(c["spent_amount"] for c in data["categories"]), 2) == round(debits, 2)
    assert abs(sum(c["percentage"] for c in data["categories"]) - 100) < 1


# ---------------------------------------------------------------- 3. add money (customer -> cashier/manager)
def test_add_money_request_approved_by_manager(client, alice):
    h = auth(alice["token"])
    r = client.post("/customer/fund-requests", headers=h, json={"customer_id": alice["id"], "amount": 2500, "mode": "Cheque deposit"})
    rid = r.get_json()["request"]["id"]
    a0 = balance(alice["id"])
    # the customer can't approve it, even pretending to be manager
    assert client.post(f"/api/staff/fund-requests/{rid}/approve", headers=h,
                       json={"role": "manager", "staff_id": 1}).status_code == 403
    r = client.post(f"/api/staff/fund-requests/{rid}/approve", headers=auth(manager_token(client)), json={})
    assert r.status_code == 200 and balance(alice["id"]) == a0 + 2500
    # approving again is refused
    assert client.post(f"/api/staff/fund-requests/{rid}/approve", headers=auth(manager_token(client)), json={}).status_code == 409


def test_add_money_reject_needs_reason(client, alice):
    h = auth(alice["token"])
    rid = client.post("/customer/fund-requests", headers=h,
                      json={"customer_id": alice["id"], "amount": 100}).get_json()["request"]["id"]
    mt = auth(manager_token(client))
    assert client.post(f"/api/staff/fund-requests/{rid}/reject", headers=mt, json={}).status_code == 400
    assert client.post(f"/api/staff/fund-requests/{rid}/reject", headers=mt, json={"reason": "Cheque bounced"}).status_code == 200


# ---------------------------------------------------------------- 4. permissions across roles
def test_customer_cannot_touch_another_customer(client, alice, bob):
    h = auth(alice["token"])
    assert client.get(f"/customer/balance/{bob['id']}", headers=h).status_code == 403
    assert client.post("/customer/initiate-transfer", headers=h,
                       json={"customer_id": bob["id"], "amount": 1, "beneficiary_account": "x"}).status_code == 403


def test_no_token_gets_401(client, alice):
    assert client.get(f"/customer/balance/{alice['id']}").status_code == 401
    assert client.get("/api/manager/customers").status_code == 401


def test_customer_cannot_use_manager_apis(client, alice):
    assert client.get("/api/manager/customers", headers=auth(alice["token"])).status_code == 403
    assert client.post("/api/manager/register", headers=auth(alice["token"]),
                       json={"name": "x", "email": "x@x.com", "password": "x", "contact_number": "1"}).status_code == 403


def test_manager_can_create_more_managers_who_can_log_in(client):
    r = client.post("/api/manager/register", headers=auth(manager_token(client)),
                    json={"name": "Second Manager", "email": "m2.int@giro.com", "password": "Mgr@1234", "contact_number": "9876500000"})
    assert r.status_code == 201
    r = client.post("/api/manager/login", json={"email": "m2.int@giro.com", "password": "Mgr@1234"})
    assert r.status_code == 201
    assert client.get("/api/manager/customers", headers=auth(r.get_json()["token"])).status_code == 200


def test_blocked_customer_token_stops_working(client):
    c = make_customer(client, "Block Me")
    assert client.put(f"/api/manager/customers/{c['id']}/status", headers=auth(manager_token(client)),
                      json={"action": "block"}).status_code == 200
    assert client.get(f"/customer/balance/{c['id']}", headers=auth(c["token"])).status_code == 403
    assert client.post("/login", json={"account_number": c["account"], "password": c["login_pw"]}).status_code == 403


def test_employee_flow_register_approve_login(client):
    assert client.post("/api/employee/register", json={"name": "Cash Ier", "email": "cashier.int@giro.com",
                                                       "password": "Emp@123", "contact_number": "9000011111"}).status_code == 201
    assert client.post("/api/employee/login", json={"email": "cashier.int@giro.com", "password": "Emp@123"}).status_code == 403
    emp_id = db_query("select id from bank_employee where email='cashier.int@giro.com'")[0][0]
    with app_module.app.app_context():
        app_module.db.session.connection().exec_driver_sql(
            "update bank_employee set status='Active', designation='Cashier / Teller' where id=?", (emp_id,))
        app_module.db.session.commit()
    r = client.post("/api/employee/login", json={"email": "cashier.int@giro.com", "password": "Emp@123"})
    assert r.status_code == 201
    t = auth(r.get_json()["token"])
    assert client.get("/api/staff/fund-requests?status=Pending", headers=t).status_code == 200   # cashier queue
    assert client.get("/api/manager/customers", headers=t).status_code == 403                     # manager-only


# ---------------------------------------------------------------- 5. files and photos
def test_kyc_document_access_rules(client, alice, bob):
    f = db_query("select aadhaar_file from kyc where customer_id=?", alice["id"])[0][0]
    from urllib.parse import quote
    assert client.get("/profile/kyc_docs/" + quote(f, safe=""), headers=auth(alice["token"])).status_code == 200
    assert client.get("/profile/kyc_docs/" + quote(f, safe=""), headers=auth(bob["token"])).status_code == 403
    assert client.get("/profile/kyc_docs/" + quote(f, safe=""), headers=auth(manager_token(client))).status_code == 200
    for secret in ("app.py", "instance/banking.db", ".env", "../app.py"):
        assert client.get("/profile/kyc_docs/" + quote(secret, safe=""),
                          headers=auth(manager_token(client))).status_code in (403, 404)


def test_profile_photo_upload_change_remove(client, alice, bob):
    h = auth(alice["token"])
    assert client.get("/api/me/photo", headers=h).status_code == 204   # no photo yet
    assert client.post("/api/me/photo", headers=h, data={"photo": (io.BytesIO(b"hello"), "x.png")},
                       content_type="multipart/form-data").status_code == 400
    big = b"\xff\xd8\xff" + b"0" * (2 * 1024 * 1024 + 1)
    assert client.post("/api/me/photo", headers=h, data={"photo": (io.BytesIO(big), "x.jpg")},
                       content_type="multipart/form-data").status_code == 400
    assert client.post("/api/me/photo", headers=h, data={"photo": (io.BytesIO(PNG), "me.png")},
                       content_type="multipart/form-data").status_code == 200
    r = client.get("/api/me/photo", headers=h)
    assert r.status_code == 200 and r.data.startswith(b"\x89PNG")
    assert client.get("/api/me/photo", headers=auth(bob["token"])).status_code == 204   # Bob gets only his own (he has none)
    assert client.get("/api/me/photo").status_code == 401
    assert client.delete("/api/me/photo", headers=h).status_code == 200
    assert client.get("/api/me/photo", headers=h).status_code == 204


def test_manager_and_employee_photos(client):
    t = auth(manager_token(client))
    assert client.post("/api/me/photo", headers=t, data={"photo": (io.BytesIO(PNG), "m.png")},
                       content_type="multipart/form-data").status_code == 200
    assert client.get("/api/me", headers=t).get_json()["has_photo"] is True


# ---------------------------------------------------------------- 6. password reset
def test_forgot_and_reset_password(client):
    c = make_customer(client, "Reset Me")
    r = client.post("/forgot_password", json={"email": c["email"]})
    assert r.status_code == 200 and "otp" not in r.get_json()
    _, code = last_otp(c["id"], "reset")
    assert client.post("/reset_password", json={"email": c["email"], "otp": code, "new_password": "New@1234"}).status_code == 200
    assert client.post("/login", json={"account_number": c["account"], "password": "New@1234"}).status_code == 200
    assert client.post("/login", json={"account_number": c["account"], "password": c["login_pw"]}).status_code == 401


# ---------------------------------------------------------------- 7. bad input never crashes (no 500)
@pytest.mark.parametrize("method,url,body", [
    ("post", "/login", {}), ("post", "/verify_otp", {}), ("post", "/register", {}),
    ("post", "/api/manager/login", {}), ("post", "/api/employee/login", {}), ("post", "/forgot_password", {}),
    ("post", "/reset_password", {}),
])
def test_bad_input_returns_4xx(client, method, url, body):
    r = getattr(client, method)(url, json=body)
    assert 400 <= r.status_code < 500


def test_bad_amounts_return_4xx(client, alice):
    h = auth(alice["token"])
    for url, body in [("/customer/initiate-transfer", {"amount": "abc", "beneficiary_account": "x"}),
                      ("/customer/initiate-pay-bill", {"amount": "abc", "bill_type": "x", "biller": "y"}),
                      ("/customer/initiate-pay-bill", {"amount": 10 ** 9, "bill_type": "x", "biller": "y"}),
                      ("/customer/initiate-recharge", {"amount": 10, "recharge_type": "Mobile", "operator": "Jio", "number": "123"}),
                      ("/customer/confirm-transfer", {}), ("/customer/fund-requests", {"amount": -5})]:
        r = client.post(url, headers=h, json=dict(body, customer_id=alice["id"]))
        assert 400 <= r.status_code < 500, (url, r.status_code)


def test_old_unsafe_routes_are_gone(client, alice):
    h = auth(alice["token"])
    for url in ("/customer/transfer", "/customer/pay-bill", "/customer/recharge", "/customer/fastag-topup",
                "/api/customer/register"):
        assert client.post(url, headers=h, json={}).status_code in (404, 405)
    assert client.get("/data_add", headers=h).status_code == 404
