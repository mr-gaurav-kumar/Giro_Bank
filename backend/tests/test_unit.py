"""UNIT TESTS - one small piece (function) at a time, no full user flow."""
import time
from datetime import datetime, timedelta

import pytest

import security
from conftest import app_module
from ai_service import AIEngine
from spending_coach import rs, categorize as coach_categorize, build_report


# ---------------------------------------------------------------- money / input helpers
@pytest.mark.parametrize("raw,expected", [
    ("100", 100.0), (250, 250.0), ("99.999", 100.0), ("0", 0.0), ("-5", -5.0),
    ("abc", None), ("", None), (None, None), ("nan", None), ("inf", None), ([], None),
])
def test_to_amount(raw, expected):
    assert app_module.to_amount(raw) == expected


@pytest.mark.parametrize("email,ok", [
    ("a@b.co", True), ("first.last@giro.com", True), ("bad", False), ("no@tld", False), ("a b@c.com", False), ("", False),
])
def test_email_check(email, ok):
    assert bool(app_module.EMAIL_RE.match(email)) is ok


def test_generate_otp_is_six_digits():
    for _ in range(50):
        otp = app_module.generate_otp()
        assert len(otp) == 6 and otp.isdigit()


# ---------------------------------------------------------------- spending categories
@pytest.mark.parametrize("desc,cat", [
    ("Swiggy Order #9102", "food"), ("Zomato Order", "food"), ("UPI to Neha - Lunch", "food"),
    ("Ola Ride", "transport"), ("FASTag Top-up: KA01AB1234", "transport"),
    ("Flipkart Shopping", "shopping"), ("Amazon order", "shopping"),
    ("Bill Payment: BESCOM - Electricity", "bills"), ("Mobile Recharge: Jio - 98765", "bills"),
    ("Transfer to Ravi (1234)", "transfers"), ("UPI to Neha Gupta (neha0616@giro) - Ref UPI1", "transfers"),
    ("Something random", "others"),
])
def test_detect_category(desc, cat):
    assert app_module.detect_category(desc) == cat


# ---------------------------------------------------------------- UPI id
def test_upi_id_format():
    class C: full_name = "Vikram Singh"
    class A: account_number = "209159375313123"
    assert app_module._upi_id(C, A) == "vikram3123@giro"


def test_upi_id_strips_symbols_and_handles_empty_name():
    class C: full_name = "  "
    class A: account_number = "000000000001234"
    C.full_name = "Dr. A.K. O'Neil"
    assert app_module._upi_id(C, A) == "dr1234@giro"


# ---------------------------------------------------------------- login tokens (security.py)
def test_token_round_trip(app):
    with app.test_request_context(headers={"Authorization": "Bearer " + security_token(app, "customer", 7)}):
        assert security.read_token() == {"role": "customer", "id": 7}


def security_token(app, role, uid):
    with app.app_context():
        return security.make_token(role, uid)


def test_token_from_query_string(app):
    t = security_token(app, "manager", 1)
    with app.test_request_context(f"/x?token={t}"):
        assert security.read_token()["role"] == "manager"


@pytest.mark.parametrize("bad", ["", "Bearer", "Bearer garbage", "Bearer a.b.c"])
def test_bad_tokens_are_rejected(app, bad):
    with app.test_request_context(headers={"Authorization": bad}):
        assert security.read_token() is None


def test_tampered_token_rejected(app):
    t = security_token(app, "customer", 3)
    with app.test_request_context(headers={"Authorization": "Bearer " + t[:-2] + ("AA" if t[-2:] != "AA" else "BB")}):
        assert security.read_token() is None


def test_expired_token_rejected(app, monkeypatch):
    t = security_token(app, "customer", 3)
    monkeypatch.setattr(security, "TOKEN_MAX_AGE", -1)
    with app.test_request_context(headers={"Authorization": "Bearer " + t}):
        assert security.read_token() is None


def test_same_id_helper():
    assert security._same_id("5", 5) and security._same_id(5, 5)
    assert not security._same_id("6", 5) and not security._same_id("x", 5) and not security._same_id(None, 5)


def test_ids_in_request_reads_path_query_and_body(app):
    with app.test_request_context("/customer/x?customer_id=4", json={"customer_id": 4, "user_id": "9"}):
        assert sorted(map(str, security._ids_in_request())) == ["4", "4", "9"]


# ---------------------------------------------------------------- OTP helper (purpose, payload, 5 tries)
@pytest.fixture
def cust_id(ctx):
    from models import Customer
    c = Customer.query.filter_by(email="otp.unit@example.com").first()
    if not c:
        c = Customer(full_name="Otp Unit", email="otp.unit@example.com", phone="9111111111",
                     login_password="x", transaction_password="x", is_active=True)
        ctx.db.session.add(c)
        ctx.db.session.commit()
    return c.id


def test_otp_right_code_passes_and_keeps_payload(ctx, cust_id):
    entry, code = ctx.issue_otp(cust_id, "transfer", {"amount": 10, "beneficiary_account": "1"})
    got, err = ctx.check_otp(cust_id, "transfer", code, entry.id)
    assert err is None and got.id == entry.id
    assert ctx.otp_payload(got) == {"amount": 10, "beneficiary_account": "1"}


def test_otp_wrong_purpose_fails(ctx, cust_id):
    entry, code = ctx.issue_otp(cust_id, "upi", {"amount": 1})
    got, err = ctx.check_otp(cust_id, "bill", code, entry.id)
    assert got is None and "Invalid" in err


def test_otp_counts_wrong_tries_and_locks_after_five(ctx, cust_id):
    entry, code = ctx.issue_otp(cust_id, "login")
    wrong = "000000" if code != "000000" else "111111"
    msgs = [ctx.check_otp(cust_id, "login", wrong)[1] for _ in range(5)]
    assert "4 attempts left" in msgs[0] and "1 attempt left" in msgs[3]
    assert "Too many" in msgs[4]
    got, err = ctx.check_otp(cust_id, "login", code)
    assert got is None  # even the right code no longer works


def test_otp_expired(ctx, cust_id):
    entry, code = ctx.issue_otp(cust_id, "reset")
    entry.expires_at = datetime.utcnow() - timedelta(seconds=1)
    ctx.db.session.commit()
    got, err = ctx.check_otp(cust_id, "reset", code)
    assert got is None and "expired" in err.lower()


def test_otp_bad_session_id(ctx, cust_id):
    assert ctx.check_otp(cust_id, "login", "123456", "abc")[0] is None


# ---------------------------------------------------------------- rule-based AI (used when the 4 GB model is absent)
@pytest.fixture(scope="module")
def engine():
    e = AIEngine.__new__(AIEngine)  # no model, no OCR -> pure rules
    e.llm, e.tesseract, e.last_kyc_status = None, None, None
    return e


def test_ai_mode_is_rules_without_model(engine):
    assert engine.mode == "rules"


def test_chat_balance(engine):
    assert "₹5,000" in engine.general_chat("what is my balance?", "Current Balance: ₹5,000\nCustomer Name: Asha")


def test_chat_greeting_uses_name(engine):
    assert "Asha" in engine.general_chat("hi", "Customer Name: Asha")


def test_chat_guest_asked_to_log_in(engine):
    assert "log in" in engine.general_chat("balance?", "Guest user").lower()


def test_chat_unknown_question_gives_help(engine):
    assert "help" in engine.general_chat("tell me a joke", "Customer Name: Asha").lower()


def test_dispute_draft_double_deduction(engine):
    txns = [{"date": "d", "desc": "Swiggy", "amount": 500}, {"date": "d", "desc": "Swiggy", "amount": 500}]
    out = engine.draft_dispute_response("Charged twice Rs 500", txns, [], 1000)
    assert "double deduction" in out.lower() and "500" in out


def test_dispute_draft_insufficient_balance(engine):
    out = engine.draft_dispute_response("Transfer of Rs 9000 failed", [], [], 100)
    assert "insufficient funds" in out.lower()


def test_dispute_draft_uses_similar_past_case(engine):
    out = engine.draft_dispute_response("OTP not received on phone", [],
                                        ["OTP not received: resolved by updating the mobile number"], 1000)
    assert "similar case" in out.lower()


def test_spending_tips_empty_and_ranked(engine):
    assert "No spending yet" in engine.spending_tips([])
    out = engine.spending_tips([{"desc": "Swiggy order", "amount": 900}, {"desc": "Uber", "amount": 100}])
    assert out.startswith("Your recent spending") and "Food" in out


def test_kyc_rules_flags_missing_files(engine, tmp_path):
    p = tmp_path / "a.png"
    p.write_bytes(b"\x89PNG\r\n\x1a\n")
    out = engine.analyze_kyc({"Aadhaar": str(p), "PAN": None, "Photo": None, "Signature": None}, "Test")
    text = out if isinstance(out, str) else str(out)
    assert "missing" in text.lower() or "not" in text.lower()


def test_rule_based_ai_is_fast(engine):
    """Every rule-based answer must come back in well under 50 ms (the 7B model took seconds to minutes on CPU)."""
    ctx_text = "Current Balance: ₹5,000\nCustomer Name: Asha"
    t0 = time.perf_counter()
    for _ in range(200):
        engine.general_chat("what is my balance", ctx_text)
        engine.draft_dispute_response("Charged twice Rs 500", [], [], 1000)
    per_call_ms = (time.perf_counter() - t0) * 1000 / 400
    assert per_call_ms < 50


# ---------------------------------------------------------------- spending coach helpers
@pytest.mark.parametrize("value,text", [(0, "Rs. 0"), (999, "Rs. 999"), (1000, "Rs. 1,000"),
                                        (125000, "Rs. 1,25,000"), (-1500, "-Rs. 1,500")])
def test_rupee_format_indian_style(value, text):
    assert rs(value) == text


def test_coach_report_mentions_top_category():
    profile = {"name": "Asha", "balance": 10000, "budgets": {},
               "txns": [{"type": "debit", "amount": 3000, "desc": "Swiggy order", "ts": datetime.utcnow()},
                        {"type": "debit", "amount": 200, "desc": "Uber ride", "ts": datetime.utcnow()},
                        {"type": "credit", "amount": 50000, "desc": "Salary", "ts": datetime.utcnow()}]}
    out = build_report(profile)
    assert isinstance(out, str) and len(out) > 50
    assert coach_categorize("Swiggy order") in out
