"""Shared setup for the GIRO Bank backend tests.

* Uses a brand-new temporary database (GIRO_DB_URI) - your real instance/banking.db is never touched.
* Runs inside a temporary folder, so uploaded test files never land in your real uploads/ folder.
* Emails are captured in a list instead of being sent.

Run from the backend folder:   python -m pytest tests -v
"""
import os
import sys
import shutil
import tempfile

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp(prefix="giro_tests_")
os.environ["GIRO_DB_URI"] = "sqlite:///" + os.path.join(TMP, "test.db").replace("\\", "/")
shutil.copy(os.path.join(BACKEND, "kyc_rules.txt"), TMP) if os.path.exists(os.path.join(BACKEND, "kyc_rules.txt")) else None
sys.path.insert(0, BACKEND)
os.chdir(TMP)  # uploads/ and other relative paths go to the temp folder

import email_templates  # noqa: E402

SENT = []
email_templates._send = lambda to, subject, plain, html: SENT.append({"to": to, "subject": subject, "text": plain})

import app as app_module  # noqa: E402  (creates the tables + default manager)
from models import db  # noqa: E402

PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
       b"\x00\x00\x00\x0cIDATx\x9cc\xf8\xff\xff?\x00\x05\xfe\x02\xfe\xa7V\xbd\xfa\x00\x00\x00\x00IEND\xaeB`\x82")


@pytest.fixture(scope="session")
def app():
    app_module.app.config["TESTING"] = True
    return app_module.app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def ctx(app):
    with app.app_context():
        yield app_module


@pytest.fixture(scope="session")
def sent_emails():
    return SENT


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def db_query(sql, *args):
    with app_module.app.app_context():
        return db.session.connection().exec_driver_sql(sql, tuple(args)).fetchall()


def manager_token(client):
    r = client.post("/api/manager/login", json={"email": "manager@giro.com", "password": "manager@123"})
    return r.get_json()["token"]


_counter = {"n": 0}


def make_customer(client, name="Test User", login_pw="Login@123", txn_pw="4321"):
    """Register -> upload KYC -> verify KYC OTP -> manager approves -> login + OTP.
    Returns dict(id, account, token)."""
    _counter["n"] += 1
    n = _counter["n"]
    email, phone = f"user{n}_{os.getpid()}@example.com", f"9{(800000000 + n * 7919) % 1000000000:09d}"
    r = client.post("/register", json={"full_name": name, "email": email, "phone": phone,
                                       "login_password": login_pw, "transaction_password": txn_pw})
    assert r.status_code == 200, r.get_json()
    cid = r.get_json()["customer_id"]
    files = {k: (__import__("io").BytesIO(PNG), f"{k}.png") for k in ("aadhaar", "pan", "photo", "signature")}
    assert client.post(f"/kyc/upload/{cid}", data=files, content_type="multipart/form-data").status_code == 200
    assert client.post(f"/kyc/send_otp/{cid}", json={}).status_code == 200
    otp = db_query("select kyc_otp from kyc where customer_id=? order by id desc", cid)[0][0]
    assert client.post(f"/kyc/verify_otp/{cid}", json={"otp": otp}).status_code == 200
    kid = db_query("select id from kyc where customer_id=? order by id desc", cid)[0][0]
    mt = manager_token(client)
    r = client.post(f"/manager/kyc/approve/{kid}", json={}, headers=auth(mt))
    assert r.status_code == 200, r.get_json()
    acc = r.get_json()["account_number"]
    assert client.post("/login", json={"account_number": acc, "password": login_pw}).status_code == 200
    lotp = db_query("select otp_code from otp_verification where customer_id=? and purpose='login' order by id desc", cid)[0][0]
    r = client.post("/verify_otp", json={"account_number": acc, "otp": lotp})
    assert r.status_code == 200
    return {"id": cid, "account": acc, "token": r.get_json()["token"], "email": email, "phone": phone,
            "login_pw": login_pw, "txn_pw": txn_pw, "kyc_id": kid}


def last_otp(customer_id, purpose):
    return db_query("select id, otp_code from otp_verification where customer_id=? and purpose=? order by id desc",
                    customer_id, purpose)[0]


# ---------------------------------------------------------------- API route coverage (how many endpoints the tests call)
HIT = set()


@app_module.app.after_request
def _record_route(resp):
    from flask import request
    if request.url_rule is not None:
        HIT.add((request.method, request.url_rule.rule))
    return resp


def pytest_terminal_summary(terminalreporter):
    rules = set()
    for r in app_module.app.url_map.iter_rules():
        if r.endpoint == "static":
            continue
        for m in r.methods - {"HEAD", "OPTIONS"}:
            rules.add((m, r.rule))
    if not HIT:
        return
    done = rules & HIT
    terminalreporter.write_line(f"API route coverage: {len(done)}/{len(rules)} endpoints called by tests "
                                f"({len(done) / len(rules) * 100:.0f}%)")
    missing = sorted(rules - HIT, key=lambda x: x[1])
    if missing:
        terminalreporter.write_line("Not called: " + ", ".join(f"{m} {u}" for m, u in missing))
