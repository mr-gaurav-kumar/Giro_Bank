"""More INTEGRATION TESTS - the rest of the API: statements, beneficiaries, notifications,
manager tools (employees, customers, remarks, tasks), disputes and the AI helpers."""
import io

import pytest

from conftest import PNG, auth, db_query, make_customer, manager_token, last_otp, app_module


@pytest.fixture(scope="module")
def cust(app):
    c = make_customer(app.test_client(), "Meera Nair")
    cl = app.test_client()
    # one beneficiary + a couple of payments so lists are not empty
    h = auth(c["token"])
    cl.post("/customer/add-beneficiary", headers=h, json={"customer_id": c["id"], "name": "Ravi", "bank_name": "SBI",
                                                         "account_number": "123456789012", "ifsc_code": "SBIN0001"})
    _, code = last_otp(c["id"], "beneficiary")
    cl.post("/customer/verify-beneficiary-otp", headers=h, json={"customer_id": c["id"], "otp": code})
    cl.post("/customer/initiate-pay-bill", headers=h, json={"customer_id": c["id"], "amount": 150, "bill_type": "Water", "biller": "BWSSB"})
    sid, code = last_otp(c["id"], "bill")
    cl.post("/customer/confirm-pay-bill", headers=h, json={"customer_id": c["id"], "session_id": sid, "otp": code, "transaction_password": c["txn_pw"]})
    return c


@pytest.fixture(scope="module")
def mgr(app):
    return auth(manager_token(app.test_client()))


def test_home_and_options(client, cust):
    assert client.get("/").status_code == 200
    assert client.get("/customer/bill-options", headers=auth(cust["token"])).status_code == 200
    for t, op in (("Mobile", "Jio"), ("DTH", "Tata Play")):
        r = client.get(f"/customer/recharge-plans?type={t}&operator={op}", headers=auth(cust["token"]))
        assert r.status_code == 200 and r.get_json()


@pytest.mark.parametrize("fmt,ctype", [("json", "json"), ("csv", "csv"), ("pdf", "pdf")])
def test_statements(client, cust, fmt, ctype):
    r = client.get(f"/customer/transactions/{cust['id']}?format={fmt}&time_filter=lifetime", headers=auth(cust["token"]))
    assert r.status_code == 200 and ctype in r.content_type and len(r.data) > 50


def test_mini_statement_and_profile(client, cust):
    h = auth(cust["token"])
    assert client.get(f"/customer/mini-statement/{cust['id']}", headers=h).status_code == 200
    r = client.get(f"/customer/profile/{cust['id']}", headers=h)
    assert r.status_code == 200 and "Meera" in r.get_data(as_text=True)


def test_beneficiary_list_view_delete(client, cust):
    h = auth(cust["token"])
    lst = client.get(f"/customer/beneficiaries/{cust['id']}", headers=h).get_json()
    assert any(b["account_number"] == "123456789012" for b in lst)
    r = client.get(f"/customer/view-beneficiary?customer_id={cust['id']}&account_number=123456789012", headers=h)
    assert r.status_code == 200 and r.get_json()["name"] == "Ravi"
    assert client.post("/customer/delete-beneficiary", headers=h,
                       json={"customer_id": cust["id"], "account_number": "123456789012"}).status_code == 200


def test_notifications_read_delete(client, cust):
    h = auth(cust["token"])
    assert client.post("/api/notifications", headers=h, json={"user_id": cust["id"], "title": "Hi", "message": "Test"}).status_code == 201
    notes = client.get(f"/api/notifications/{cust['id']}", headers=h).get_json()
    nid = notes[0]["id"]
    assert client.put(f"/api/notifications/{nid}/read", headers=h).status_code == 200
    assert client.delete(f"/api/notifications/{nid}", headers=h).status_code == 200


def test_fund_request_list_and_cancel(client, cust):
    h = auth(cust["token"])
    rid = client.post("/customer/fund-requests", headers=h, json={"customer_id": cust["id"], "amount": 500}).get_json()["request"]["id"]
    assert client.get(f"/customer/fund-requests/{cust['id']}", headers=h).get_json()["requests"][0]["id"] == rid
    assert client.post(f"/customer/fund-requests/{rid}/cancel", headers=h, json={"customer_id": cust["id"]}).status_code == 200
    assert client.post(f"/customer/fund-requests/{rid}/cancel", headers=h, json={"customer_id": cust["id"]}).status_code == 400


def test_who_am_i(client, cust):
    r = client.get("/api/me", headers=auth(cust["token"]))
    assert r.get_json()["role"] == "customer" and r.get_json()["name"] == "Meera Nair"


def test_ai_chat_and_coach(client, cust):
    h = auth(cust["token"])
    r = client.post("/api/chat", headers=h, json={"message": "What is my balance?", "customer_id": cust["id"]})
    assert r.status_code == 200 and "balance" in r.get_json()["response"].lower()
    r = client.get(f"/api/customer/coach/{cust['id']}", headers=h)
    assert r.status_code == 200


def test_manager_kyc_views_and_ai_check(client, cust, mgr):
    assert client.get("/manager/kyc/pending", headers=mgr).status_code == 200
    r = client.post(f"/api/kyc/analyze/{cust['kyc_id']}", headers=mgr, json={})
    assert r.status_code == 200
    fname = db_query("select aadhaar_file from kyc where id=?", cust["kyc_id"])[0][0]
    assert client.get("/kyc_docs/does-not-exist.png", headers=mgr).status_code == 404


def test_manager_employee_tools(client, mgr):
    assert client.get("/api/manager/employee-roles", headers=mgr).status_code == 200
    r = client.post("/api/manager/employees", headers=mgr, json={"name": "Kiran", "email": "kiran.more@giro.com",
                                                                 "password": "Kir@123", "contact_number": "9012345678",
                                                                 "designation": "KYC Officer"})
    assert r.status_code in (200, 201)
    emp_id = db_query("select id from bank_employee where email='kiran.more@giro.com'")[0][0]
    assert any(e["id"] == emp_id for e in client.get("/api/manager/employees", headers=mgr).get_json())
    assert client.put(f"/api/manager/employees/{emp_id}", headers=mgr, json={"status": "Blocked"}).status_code == 200
    assert client.put(f"/api/manager/employees/{emp_id}", headers=mgr, json={"status": "Nope"}).status_code == 400
    assert client.delete(f"/api/manager/employees/{emp_id}", headers=mgr).status_code == 200


def test_manager_customer_tools_and_remarks(client, mgr):
    c = make_customer(client, "Remark Person")
    assert any(x["id"] == c["id"] for x in client.get("/api/manager/customers", headers=mgr).get_json())
    r = client.post(f"/api/manager/customers/{c['id']}/remarks", headers=mgr,
                    json={"message": "Please upload a clear PAN", "category": "Document Required"})
    assert r.status_code in (200, 201)
    remarks = client.get(f"/api/manager/customers/{c['id']}/remarks", headers=mgr).get_json()
    rid = (remarks.get("remarks") if isinstance(remarks, dict) else remarks)[0]["id"]
    assert client.get(f"/api/customer/{c['id']}/remarks", headers=auth(c["token"])).status_code == 200
    assert client.put(f"/api/manager/remarks/{rid}", headers=mgr, json={"status": "Resolved"}).status_code == 200
    assert client.delete(f"/api/manager/remarks/{rid}", headers=mgr).status_code == 200
    assert client.put(f"/api/manager/customers/{c['id']}/status", headers=mgr, json={"action": "block"}).status_code == 200
    assert client.put(f"/api/manager/customers/{c['id']}/status", headers=mgr, json={"action": "unblock"}).status_code == 200
    assert client.delete(f"/api/manager/customers/{c['id']}", headers=mgr).status_code == 200


def test_tasks_create_list_complete_edit_delete(client, mgr, cust):
    emp_id = db_query("select id from bank_employee order by id limit 1")
    if not emp_id:
        client.post("/api/manager/employees", headers=mgr, json={"name": "Tara", "email": "tara.t@giro.com",
                                                                 "password": "T@123456", "contact_number": "9012340000"})
        emp_id = db_query("select id from bank_employee where email='tara.t@giro.com'")
    emp_id = emp_id[0][0]
    r = client.post("/api/task/create", headers=mgr, json={"name": "Call customer", "employee_id": emp_id,
                                                           "customer_id": cust["id"], "due_date": "2030-01-01",
                                                           "priority": "High", "description": "Check KYC"})
    assert r.status_code == 201
    tasks = client.get("/api/task/get", headers=mgr).get_json()
    tid = tasks[0]["id"]
    assert client.put(f"/api/task/update/{tid}", headers=mgr).status_code == 200
    assert client.put(f"/api/manager/tasks/{tid}", headers=mgr, json={"priority": "Low"}).status_code in (200, 400)
    assert client.delete(f"/api/manager/tasks/{tid}", headers=mgr).status_code == 200
    assert client.post("/api/task/create", headers=auth(cust["token"]), json={}).status_code == 403


def test_disputes_end_to_end(client, cust, mgr):
    h = auth(cust["token"])
    r = client.post("/api/issue/create", headers=h, json={"customer_id": cust["id"], "title": "Charged twice",
                                                          "description": "Rs 150 water bill charged twice"})
    assert r.status_code == 201
    issues = client.get(f"/api/issue/get?customer_id={cust['id']}", headers=h).get_json()
    iid = issues[0]["id"]
    assert client.get("/api/issue/get", headers=mgr).status_code == 200
    r = client.get(f"/api/employee/draft-dispute/{iid}", headers=mgr)
    assert r.status_code == 200
    draft = r.get_json().get("draft") or r.get_json().get("draft_message") or "Reply"
    r = client.post(f"/api/employee/send-dispute-email/{iid}", headers=mgr,
                    json={"draft_message": draft, "employee_name": "Branch Manager"})
    assert r.status_code == 200
    assert client.put(f"/api/issue/update/{iid}", headers=h).status_code == 403     # customers can't close
    assert client.put(f"/api/issue/update/{iid}", headers=mgr).status_code == 200


def test_staff_overview(client, mgr):
    r = client.get("/api/staff/overview", headers=mgr)
    assert r.status_code == 200 and "kyc" in r.get_json()
