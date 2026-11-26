"""Login tokens and permission checks for every API call.

How it works
------------
* After a successful login the backend gives the browser a signed token
  (customer: after the login OTP, manager/employee: after password login).
* The browser sends it on every call as  Authorization: Bearer <token>
  (or ?token=<token> for links such as KYC document previews).
* `check_request()` runs before every request and decides who may call what:
    - public pages (login, register, OTP, KYC upload before the account is active)
    - customer APIs: only the logged-in customer, and only for their own customer_id
    - staff APIs: manager or an active employee; /api/manager/* is manager only
"""
import re
from flask import request, jsonify, g, current_app
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

TOKEN_MAX_AGE = 12 * 60 * 60  # 12 hours

PUBLIC_EXACT = {
    "/", "/register", "/login", "/verify_otp", "/forgot_password", "/reset_password",
    "/api/manager/login", "/api/employee/login", "/api/employee/register",
}
# KYC steps happen before the customer has an account / can log in
PRE_ACTIVATION_PREFIXES = ("/kyc/upload/", "/kyc/send_otp/", "/kyc/verify_otp/")

CUSTOMER_PREFIXES = ("/customer/", "/api/customer/", "/api/chat", "/api/notifications")
MANAGER_PREFIXES = ("/api/manager/",)
STAFF_PREFIXES = ("/manager/", "/api/staff/", "/api/task/", "/api/kyc/", "/api/employee/")
DOC_PREFIXES = ("/kyc_docs/", "/profile/kyc_docs/")
ID_KEYS = ("customer_id", "cust_id", "user_id")


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="giro-auth")


def make_token(role, user_id):
    return _serializer().dumps({"r": role, "i": int(user_id)})


def read_token():
    raw = ""
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        raw = header[7:].strip()
    if not raw:
        raw = request.args.get("token", "")
    if not raw:
        return None
    try:
        data = _serializer().loads(raw, max_age=TOKEN_MAX_AGE)
        return {"role": data["r"], "id": int(data["i"])}
    except (BadSignature, SignatureExpired, KeyError, ValueError, TypeError):
        return None


def _deny(message, code):
    return jsonify({"message": message}), code


def _ids_in_request():
    """Every customer/user id the request talks about (path, query string and JSON body)."""
    found = []
    for k in ID_KEYS:
        if request.view_args and k in request.view_args:
            found.append(request.view_args[k])
        if k in request.args:
            found.append(request.args.get(k))
    body = request.get_json(silent=True) if request.is_json else None
    if isinstance(body, dict):
        for k in ID_KEYS:
            if k in body and body[k] not in (None, ""):
                found.append(body[k])
    if request.form:
        for k in ID_KEYS:
            if k in request.form:
                found.append(request.form.get(k))
    return found


def _same_id(value, uid):
    try:
        return int(value) == uid
    except (TypeError, ValueError):
        return False


def install(app, db, models):
    Customer, Bank_employee, Bank_manager, KYC = models

    @app.before_request
    def check_request():
        if request.method == "OPTIONS":
            return None
        path = request.path.rstrip("/") or "/"
        g.user = None

        if path in PUBLIC_EXACT or path.startswith("/static/"):
            return None

        if path.startswith(PRE_ACTIVATION_PREFIXES):
            m = re.search(r"/(\d+)$", path)
            cust = Customer.query.get(int(m.group(1))) if m else None
            if not cust:
                return _deny("Customer not found", 404)
            if cust.is_active or KYC.query.filter_by(customer_id=cust.id, status="approved").first():
                return _deny("KYC is already approved for this customer", 403)
            return None

        user = read_token()
        if not user:
            return _deny("Please log in again", 401)
        role, uid = user["role"], user["id"]

        # The account must still exist and be allowed in
        if role == "customer":
            cust = Customer.query.get(uid)
            if not cust:
                return _deny("Please log in again", 401)
            if not cust.is_active:
                return _deny("Your account is blocked or not active. Please contact the bank.", 403)
        elif role == "employee":
            emp = Bank_employee.query.get(uid)
            if not emp or (emp.status or "Active") != "Active":
                return _deny("Your staff account is not active", 403)
            user["designation"] = emp.designation or ""
            user["name"] = emp.name
        elif role == "manager":
            mgr = Bank_manager.query.get(uid)
            if not mgr:
                return _deny("Please log in again", 401)
            user["name"] = mgr.name
        else:
            return _deny("Please log in again", 401)
        g.user = user

        if path.startswith(MANAGER_PREFIXES):
            return None if role == "manager" else _deny("Only the Branch Manager can do this", 403)

        if path.startswith(STAFF_PREFIXES):
            return None if role in ("manager", "employee") else _deny("Staff only", 403)

        if path.startswith("/api/issue/"):
            if role in ("manager", "employee"):
                return None
            if path.startswith("/api/issue/update"):
                return _deny("Staff only", 403)
            ids = _ids_in_request()
            if not ids or not all(_same_id(v, uid) for v in ids):
                return _deny("You can only see your own disputes", 403)
            return None

        if path.startswith(DOC_PREFIXES):
            if role in ("manager", "employee"):
                return None
            # customers may open only their own documents (files are named <type>_<customer_id>_...)
            return None if f"_{uid}_" in path else _deny("Not allowed", 403)

        if path.startswith(CUSTOMER_PREFIXES):
            if role != "customer":
                return _deny("Customers only", 403)
            if not all(_same_id(v, uid) for v in _ids_in_request()):
                return _deny("You can only use your own account", 403)
            return None

        return None

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"message": "Something went wrong on our side. Please try again."}), 500
