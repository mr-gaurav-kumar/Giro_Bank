from flask import Flask, request, jsonify, send_file, send_from_directory, g
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
import random
from models import *
import io, csv, re, json
from fpdf import FPDF
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email_templates import send_otp_email, send_branded_email
from dotenv import load_dotenv
import os
from io import BytesIO
from resources import api
from ai_service import ai
from recharge_plans import get_plans as get_recharge_plans, MOBILE_OPERATORS, DTH_OPERATORS
import pytz
from security import install as install_security, make_token

app = Flask(__name__)

# GIRO_DB_URI lets tests use their own database; normal runs use instance/banking.db
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('GIRO_DB_URI', 'sqlite:///banking.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
load_dotenv()  # read backend/.env before using its settings
# Signs login tokens. Set your own SECRET_KEY in backend/.env for any real deployment.
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY') or 'softwareengineeringproject'

db.init_app(app)
api.init_app(app)

# Configure CORS with comprehensive settings
# Flask-CORS will automatically handle all CORS headers for all routes
CORS(app, resources={r"/*": {
    "origins": "*",
    "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    "allow_headers": ["Content-Type", "Authorization", "X-Requested-With"],
    "expose_headers": ["Content-Type"],
    "supports_credentials": False
}})

# ---- Deployed website: the built Vue frontend (frontend/dist) is served by this same Flask app ----
# Locally nothing changes (no dist folder -> this is skipped and you use `npm run serve` on :8080).
FRONTEND_DIST = os.path.abspath(os.getenv("FRONTEND_DIST") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "dist"))
# First part of the address of every page in the Vue router
FRONTEND_PAGES = {"", "login", "register", "staff", "verify", "forgot", "reset", "dashboard", "transfer",
                  "beneficiary", "history", "kyc-upload", "kyc-otp", "chatbot", "payments", "profile", "disputes",
                  "transaction-confirm", "transaction-confirm-bill", "manager", "manager-dashboard", "employee-dashboard"}


@app.before_request
def serve_frontend():
    if request.method != "GET" or not os.path.isfile(os.path.join(FRONTEND_DIST, "index.html")):
        return None
    path = request.path
    rel = path.lstrip("/")
    # Built files: /js/..., /css/..., /img/..., /favicon.ico, ...
    if rel and not path.startswith("/static/"):
        full = os.path.abspath(os.path.join(FRONTEND_DIST, rel))
        if full.startswith(FRONTEND_DIST + os.sep) and os.path.isfile(full):
            return send_from_directory(FRONTEND_DIST, rel)
    # A page opened in the browser (or refreshed): give the Vue app, it shows the right page
    first = rel.split("/", 1)[0]
    is_page = first in FRONTEND_PAGES and not path.startswith(("/profile/kyc_docs", "/manager/"))
    if is_page and "text/html" in request.headers.get("Accept", ""):
        return send_from_directory(FRONTEND_DIST, "index.html")
    return None


# Login token + permission check on every API call (see security.py)
install_security(app, db, (Customer, Bank_employee, Bank_manager, KYC))

load_dotenv()

UPLOAD_FOLDER = "uploaded_docs"

# IST timezone
IST = pytz.timezone('Asia/Kolkata')

def utc_to_ist(utc_dt):
    """Convert UTC datetime to IST"""
    if utc_dt is None:
        return None
    if utc_dt.tzinfo is None:
        # Assume it's UTC if no timezone info
        utc_dt = pytz.UTC.localize(utc_dt)
    return utc_dt.astimezone(IST)

def format_datetime_ist(dt):
    """Format datetime to IST string"""
    if dt is None:
        return None
    ist_dt = utc_to_ist(dt)
    return ist_dt.strftime("%Y-%m-%d %H:%M:%S") 

CATEGORY_KEYWORDS = {
    "food": ["restaurant", "dine", "swiggy", "zomato", "food", "cafe", "lunch", "dinner", "grocer", "blinkit", "bigbasket"],
    "transport": ["uber", "ola ", "ola-", "ola ride", "fuel", "petrol", "metro", "fastag", "rapido", "irctc", "cab"],
    "shopping": ["amazon", "flipkart", "mall", "myntra", "ajio", "shopping"],
    "bills": ["electricity", "water", "gas", "bill payment", "recharge", "broadband", "dth", "insurance", "emi"],
    # Money sent to people (bank transfer / UPI) that is not one of the above
    "transfers": ["transfer to", "upi to"],
    "others": []
}

################################# Send Email Function #####################################

def send_email(to_email, subject, message):
    """Send a GIRO Bank branded email (HTML + plain text). Never raises."""
    send_branded_email(to_email, subject, message)

####################################### Transaction category Function #################################

def detect_category(description):
    """Classify transaction description into a spending category."""
    d = description.lower()
    for cat, words in CATEGORY_KEYWORDS.items():
        if any(w in d for w in words):
            return cat
    return "others"

def detect_category_from_query(user_message):
    """Detect which spending category the user is asking about from their query."""
    message_lower = user_message.lower()
    
    # Map query keywords to categories
    category_keywords_map = {
        "food": ["food", "restaurant", "dining", "eat", "meal", "swiggy", "zomato", "groceries"],
        "transport": ["travel", "transport", "transportation", "uber", "ola", "taxi", "cab", "metro", "fuel", "petrol", "diesel", "commute", "traveling"],
        "shopping": ["shop", "shopping", "purchase", "buy", "amazon", "flipkart", "mall", "store"],
        "bills": ["bill", "bills", "utility", "utilities", "electricity", "water", "gas", "internet", "phone"],
        "others": ["other", "others", "miscellaneous", "misc"]
    }
    
    # Check for category mentions in the query
    for category, keywords in category_keywords_map.items():
        if any(keyword in message_lower for keyword in keywords):
            return category
    
    return None  # No specific category detected

def is_spending_advice_query(user_message):
    """Detect if the user is asking for spending advice or coaching."""
    message_lower = user_message.lower()
    
    # Keywords that indicate spending advice requests
    advice_keywords = [
        "advice", "advise", "tip", "tips", "suggestion", "suggestions",
        "coach", "coaching", "help me save", "how to save", "save money",
        "spending advice", "financial advice", "budget", "budgeting",
        "reduce spending", "cut costs", "spending tips", "money tips",
        "how can i", "what should i", "recommend", "recommendation"
    ]
    
    return any(keyword in message_lower for keyword in advice_keywords)

################################# Generate OTP Function #####################################

def generate_otp():
    return str(random.randint(100000, 999999))


OTP_MAX_TRIES = 5


def issue_otp(customer_id, purpose, payload=None, minutes=5):
    """Create an OTP that can only be used for one purpose (login, transfer, bill...).
    `payload` keeps the exact details being approved, so they can't be changed at confirm time."""
    code = generate_otp()
    entry = OTPVerification(customer_id=customer_id, otp_code=code, is_used=False, attempts=0,
                            expires_at=datetime.utcnow() + timedelta(minutes=minutes), purpose=purpose,
                            payload=json.dumps(payload) if payload is not None else None)
    db.session.add(entry)
    db.session.commit()
    return entry, code


def check_otp(customer_id, purpose, otp, session_id=None):
    """Returns (entry, None) when the OTP is right, else (None, message). Max 5 wrong tries per OTP."""
    q = OTPVerification.query.filter_by(customer_id=customer_id, purpose=purpose, is_used=False)
    if session_id not in (None, ""):
        try:
            q = q.filter_by(id=int(session_id))
        except (TypeError, ValueError):
            return None, "Invalid OTP session. Please start again."
    entry = q.order_by(OTPVerification.id.desc()).first()
    if not entry:
        return None, "Invalid or expired OTP. Please request a new one."
    if datetime.utcnow() > entry.expires_at:
        return None, "OTP expired. Please request a new one."
    if (entry.attempts or 0) >= OTP_MAX_TRIES:
        entry.is_used = True
        db.session.commit()
        return None, "Too many wrong attempts. Please request a new OTP."
    if str(otp or "").strip() != entry.otp_code:
        entry.attempts = (entry.attempts or 0) + 1
        left = OTP_MAX_TRIES - entry.attempts
        if left <= 0:
            entry.is_used = True
        db.session.commit()
        return None, (f"Invalid OTP. {left} attempt{'s' if left != 1 else ''} left." if left > 0
                      else "Too many wrong attempts. Please request a new OTP.")
    return entry, None


def otp_payload(entry):
    try:
        return json.loads(entry.payload or "{}")
    except ValueError:
        return {}


def to_amount(value):
    """Turn user input into a money amount (2 decimals). Returns None if it is not a valid number."""
    try:
        v = round(float(value), 2)
    except (TypeError, ValueError):
        return None
    if v != v or v in (float("inf"), float("-inf")):
        return None
    return v


def body():
    """JSON body of the request as a dict (never None)."""
    d = request.get_json(silent=True)
    if isinstance(d, dict):
        return d
    return request.form.to_dict() if request.form else {}


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")

################################# Generate Account Number Function #####################################

def generate_account_number():
    return str(random.randint(10**14, (10**15)-1))

################################# Send Notification Function #####################################

def send_notification(user_id, title, message, user_email):
    """Create an in-app notification and send email to user."""
    from models import Notification, db
    notif = Notification(user_id=user_id, title=title, message=message)
    db.session.add(notif)
    db.session.commit()

    try:
        customer = Customer.query.get(user_id)
        name = customer.full_name if customer else None
    except Exception:
        name = None
    # Branded GIRO Bank email; OTP messages automatically use the OTP template
    send_branded_email(user_email, title, message, name=name)

################################# Create Notification Function #####################################

def create_notification(user_id, title, message):
    new_notification = Notification(
        user_id=user_id,
        title=title,
        message=message
    )
    db.session.add(new_notification)
    db.session.commit()
    return new_notification

############################################ Email Data ###############################################

SMTP_SERVER = os.getenv('SMTP_SERVER')
SMTP_PORT = 587
SMTP_USERNAME = os.getenv('EMAIL_USER')
SMTP_PASSWORD = os.getenv('EMAIL_PASS')

########################################## Home Route ###############################################

@app.route('/')
def home():
    return "Banking Application Started."

############################################ Register Route ##########################################

@app.route("/register", methods=["POST"])
def register():
    data = body()

    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = re.sub(r"\D", "", str(data.get("phone") or ""))
    login_password_raw = data.get("login_password")
    txn_password_raw = data.get("transaction_password")

    if not full_name:
        return jsonify({"message": "Full name is required"}), 400
    if not EMAIL_RE.match(email):
        return jsonify({"message": "Please enter a valid email address"}), 400
    if len(phone) == 12 and phone.startswith("91"):
        phone = phone[2:]
    if not re.fullmatch(r"[6-9]\d{9}", phone):
        return jsonify({"message": "Please enter a valid 10-digit mobile number"}), 400
    if not login_password_raw or not txn_password_raw:
        return jsonify({"message": "Passwords are required"}), 400

    login_password = generate_password_hash(login_password_raw)
    txn_password = generate_password_hash(txn_password_raw)

    existing = Customer.query.filter(
        (db.func.lower(Customer.email) == email) | (Customer.phone == phone)
    ).all()
    if existing:
        c = existing[0]
        # Same person whose KYC was rejected (or never finished): let them try again
        resumable = (len(existing) == 1 and (c.email or "").lower() == email and c.phone == phone
                     and not c.is_active and not Account.query.filter_by(customer_id=c.id).first()
                     and not KYC.query.filter_by(customer_id=c.id, status="approved").first())
        if resumable:
            # Only while KYC is missing, rejected, or never confirmed with OTP (not while the bank is reviewing it)
            last = KYC.query.filter_by(customer_id=c.id).order_by(KYC.id.desc()).first()
            resumable = not last or last.status == "rejected" or not last.otp_verified
        if not resumable:
            return jsonify({"message": "Email or phone already registered"}), 400
        c.full_name = full_name
        c.login_password = login_password
        c.transaction_password = txn_password
        db.session.commit()
        return jsonify({
            "message": "Welcome back. Please upload your KYC documents again.",
            "customer_id": c.id
        }), 200

    customer = Customer(
        full_name=full_name,
        email=email,
        phone=phone,
        login_password=login_password,
        transaction_password=txn_password,
        is_active=False
    )

    db.session.add(customer)
    db.session.commit()

    return jsonify({
        "message": "Customer registered. Proceed to document upload.",
        "customer_id": customer.id
    }), 200

############################################ KYC Upload Route ##########################################

@app.route("/kyc/upload/<int:customer_id>", methods=["POST"])
def upload_kyc(customer_id):
    customer = Customer.query.get(customer_id)
    if not customer:
        return jsonify({"message": "Customer not found"}), 404

    aadhaar = request.files.get("aadhaar")
    pan = request.files.get("pan")
    photo = request.files.get("photo")
    signature = request.files.get("signature")

    base_path = "uploads/kyc/"
    os.makedirs(base_path, exist_ok=True)

    def save_file(file, folder, prefix):
        if file:
            filename = secure_filename(file.filename)
            file_path = os.path.join(folder, f"{prefix}_{customer_id}_{filename}")
            file.save(file_path)
            return file_path
        return None

    aadhaar_file = save_file(aadhaar, base_path, "aadhaar")
    pan_file = save_file(pan, base_path, "pan")
    photo_file = save_file(photo, base_path, "photo")
    signature_file = save_file(signature, base_path, "signature")

    kyc = KYC.query.filter(KYC.customer_id == customer_id, KYC.status != "approved").order_by(KYC.id.desc()).first()
    if kyc:
        # Re-upload (for example after a rejection): replace the files and send it for review again
        kyc.aadhaar_file = aadhaar_file or kyc.aadhaar_file
        kyc.pan_file = pan_file or kyc.pan_file
        kyc.photo_file = photo_file or kyc.photo_file
        kyc.signature_file = signature_file or kyc.signature_file
        kyc.status = "pending"
        kyc.submitted_at = datetime.utcnow()
        kyc.reviewed_at = None
        kyc.reviewer_comment = None
        kyc.kyc_otp = None
        kyc.otp_verified = False
        kyc.otp_expires_at = None
        kyc.otp_attempts = 0
        kyc.ai_validation_status = None
        kyc.ai_remarks = None
    else:
        kyc = KYC(
            customer_id=customer_id,
            aadhaar_file=aadhaar_file,
            pan_file=pan_file,
            photo_file=photo_file,
            signature_file=signature_file,
            ai_validation_status=None,
            ai_remarks=None
        )
        db.session.add(kyc)
    db.session.commit()

    return jsonify({"message": "KYC uploaded successfully. Now verify with OTP."}), 200

############################################ KYC OTP Route ##########################################

@app.route("/kyc/send_otp/<int:customer_id>", methods=["POST"])
def send_kyc_otp(customer_id):
    kyc = KYC.query.filter_by(customer_id=customer_id).order_by(KYC.id.desc()).first()
    if not kyc:
        return jsonify({"message": "Upload KYC documents first"}), 400

    otp = generate_otp()

    kyc.kyc_otp = otp
    kyc.otp_expires_at = datetime.utcnow() + timedelta(minutes=5)
    kyc.otp_verified = False
    kyc.otp_attempts = 0

    db.session.commit()

    send_otp_email(kyc.customer.email, otp, "verify your KYC documents", name=kyc.customer.full_name)

    response = jsonify({"message": "KYC OTP sent"})
    return response, 200

######################################## KYC Verify OTP Route ##########################################

@app.route("/kyc/verify_otp/<int:customer_id>", methods=["POST"])
def verify_kyc_otp(customer_id):
    data = body()
    otp = str(data.get("otp") or "").strip()

    kyc = KYC.query.filter_by(customer_id=customer_id).order_by(KYC.id.desc()).first()
    if not kyc:
        return jsonify({"message": "KYC not found"}), 404

    if not kyc.kyc_otp or not kyc.otp_expires_at or datetime.utcnow() > kyc.otp_expires_at:
        return jsonify({"message": "Invalid or expired OTP. Please request a new one."}), 400
    if (kyc.otp_attempts or 0) >= OTP_MAX_TRIES:
        return jsonify({"message": "Too many wrong attempts. Please request a new OTP."}), 400
    if kyc.kyc_otp != otp:
        kyc.otp_attempts = (kyc.otp_attempts or 0) + 1
        db.session.commit()
        left = OTP_MAX_TRIES - kyc.otp_attempts
        return jsonify({"message": f"Invalid OTP. {left} attempt{'s' if left != 1 else ''} left." if left > 0
                        else "Too many wrong attempts. Please request a new OTP."}), 400

    kyc.otp_verified = True
    kyc.kyc_otp = None
    db.session.commit()

    send_email(
        kyc.customer.email,
        "KYC OTP Verified",
        "Your KYC OTP has been successfully verified. KYC will now be reviewed by the manager."
    )

    response = jsonify({
        "message": "OTP Verified. KYC is now pending manager approval."
    })
    return response, 200

############################################ Login Route ##########################################

@app.route("/login", methods=["POST"])
def login():
    data = body()
    account_number = str(data.get("account_number") or "").strip()
    password = data.get("password") or ""
    if not account_number or not password:
        return jsonify({"message": "Account number and password are required"}), 400

    account = Account.query.filter_by(account_number=account_number).first()
    if not account:
        return jsonify({"message": "Invalid account number"}), 404

    customer = account.customer

    if not customer.is_active:
        kyc_rec = KYC.query.filter_by(customer_id=customer.id).first()
        if kyc_rec and kyc_rec.status == "approved":
            return jsonify({"message": "Your account has been blocked by the bank. Please contact support."}), 403
        return jsonify({"message": "Account not activated by manager"}), 403

    if not check_password_hash(customer.login_password, password):
        return jsonify({"message": "Incorrect password"}), 401

    _, otp = issue_otp(customer.id, "login")

    send_otp_email(customer.email, otp, "log in to your GIRO Bank account", name=customer.full_name)

    response = jsonify({"message": "OTP sent"})
    return response, 200

############################################ Login Verify OTP Route ##########################################

@app.route("/verify_otp", methods=["POST"])
def verify_login_otp():
    data = body()
    account_number = str(data.get("account_number") or "").strip()
    otp = data.get("otp")

    account = Account.query.filter_by(account_number=account_number).first()
    if not account:
        return jsonify({"message": "Invalid account number"}), 404

    customer = account.customer
    if not customer.is_active:
        return jsonify({"message": "Your account is blocked or not active. Please contact the bank."}), 403

    otp_entry, err = check_otp(customer.id, "login", otp)
    if err:
        return jsonify({"message": err}), 400

    otp_entry.is_used = True
    db.session.commit()

    response = jsonify({
        "message": "Login successful",
        "token": make_token("customer", customer.id),
        "role": "customer",
        "customer": {
            "id": customer.id,
            "full_name": customer.full_name,
            "account_number": account.account_number
        }
    })
    return response, 200

###################################### Forgot Password Route ##########################################

@app.route("/forgot_password", methods=["POST"])
def forgot_password():
    data = body()
    email = (data.get("email") or "").strip().lower()
    if not email:
        return jsonify({"message": "Please enter your registered email"}), 400

    customer = Customer.query.filter(db.func.lower(Customer.email) == email).first()
    if not customer:
        return jsonify({"message": "Email not found"}), 404

    _, otp_code = issue_otp(customer.id, "reset", minutes=10)

    send_otp_email(customer.email, otp_code, "reset your login password", name=customer.full_name)

    return jsonify({"message": "OTP sent to your email for password reset"}), 200

########################################## Reset Password Route #####################################

@app.route("/reset_password", methods=["POST"])
def reset_password():
    data = body()
    email = (data.get("email") or "").strip().lower()
    otp = data.get("otp")
    new_password = data.get("new_password") or ""

    if len(new_password) < 6:
        return jsonify({"message": "New password must be at least 6 characters"}), 400

    customer = Customer.query.filter(db.func.lower(Customer.email) == email).first()
    if not customer:
        return jsonify({"message": "Invalid email"}), 404

    otp_entry, err = check_otp(customer.id, "reset", otp)
    if err:
        return jsonify({"message": err}), 400

    customer.login_password = generate_password_hash(new_password)
    otp_entry.is_used = True
    db.session.commit()

    return jsonify({"message": "Password reset successful"}), 200

########################################## GET Balance Route ##########################################

@app.route('/customer/balance/<int:customer_id>', methods=['GET'])
def get_balance(customer_id):
    account = Account.query.filter_by(customer_id=customer_id).first()
    if not account:
        return jsonify({'error': 'Account not found'}), 404
    return jsonify({'balance': account.balance})

######################################## Get Mini Transaction Route ###################################

@app.route('/customer/mini-statement/<int:customer_id>', methods=['GET'])
def mini_statement(customer_id):
    account = Account.query.filter_by(customer_id=customer_id).first()
    if not account:
        return jsonify({'error': 'Account not found'}), 404

    txns = (
        Transaction.query
        .filter_by(account_id=account.id)
        .order_by(Transaction.timestamp.desc())
        .limit(10)
        .all()
    )

    data = [{
        'id': t.id,
        'transaction_id': t.transaction_uuid,
        'type': t.transaction_type,
        'amount': t.amount,
        'timestamp': format_datetime_ist(t.timestamp),
        'description': t.description
    } for t in txns]

    return jsonify(data)

########################################## Get Transactions Route #####################################

@app.route('/customer/transactions/<int:customer_id>', methods=['GET'])
def get_transactions(customer_id):
    export_format = request.args.get('format', 'json')
    time_filter = request.args.get('time_filter', 'lifetime')  # last_24h, last_week, last_month, lifetime
    
    account = Account.query.filter_by(customer_id=customer_id).first()
    if not account:
        return jsonify({'error': 'Account not found'}), 404

    # Base query
    query = Transaction.query.filter_by(account_id=account.id)
    
    # Apply time filter
    now = datetime.utcnow()
    if time_filter == 'last_24h':
        cutoff_time = now - timedelta(hours=24)
        query = query.filter(Transaction.timestamp >= cutoff_time)
    elif time_filter == 'last_week':
        cutoff_time = now - timedelta(days=7)
        query = query.filter(Transaction.timestamp >= cutoff_time)
    elif time_filter == 'last_month':
        cutoff_time = now - timedelta(days=30)
        query = query.filter(Transaction.timestamp >= cutoff_time)
    # 'lifetime' - no filter, get all transactions
    
    txns = query.order_by(Transaction.timestamp.desc()).all()

    if export_format == 'csv':
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['ID', 'Type', 'Amount', 'Timestamp', 'Description'])
        for t in txns:
            writer.writerow([t.id, t.transaction_type, t.amount, format_datetime_ist(t.timestamp), t.description])
        output.seek(0)
        
        # Generate filename based on time filter
        filter_names = {
            'last_24h': 'transactions_last_24_hours',
            'last_week': 'transactions_last_week',
            'last_month': 'transactions_last_month',
            'lifetime': 'transactions_lifetime'
        }
        filename = f"{filter_names.get(time_filter, 'transactions_lifetime')}.csv"
        
        return send_file(io.BytesIO(output.getvalue().encode()),
                         as_attachment=True,
                         download_name=filename,
                         mimetype="text/csv")

    elif export_format == 'pdf':
        from statement_pdf import build_statement
        customer = Customer.query.get(customer_id)
        all_txns = Transaction.query.filter_by(account_id=account.id).order_by(Transaction.timestamp.desc()).all()
        pdf_bytes = build_statement(customer, account, txns, time_filter, all_txns, to_local=utc_to_ist)
        name = f"GIRO_Statement_{account.account_number[-4:]}_{datetime.now():%d%b%Y}.pdf"
        return send_file(BytesIO(pdf_bytes), as_attachment=True, download_name=name, mimetype='application/pdf')

    elif export_format == 'pdf_legacy':
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=12)
        pdf.cell(200, 10, txt="Transaction History", ln=True, align='C')
        for t in txns:
            amount_str = f"Rs.{t.amount}"
            timestamp_str = format_datetime_ist(t.timestamp)
            pdf.cell(200, 8,
                    txt=f"{timestamp_str} | {t.transaction_type} | {amount_str} | {t.description}",
                    ln=True)
        pdf_output = BytesIO()
        pdf_bytes = pdf.output(dest='S').encode('latin1')
        pdf_output.write(pdf_bytes)
        pdf_output.seek(0)

        return send_file(
            pdf_output,
            as_attachment=True,
            download_name='transactions.pdf',
            mimetype='application/pdf'
        )

    data = [{
        'id': t.id,
        'type': t.transaction_type,
        'amount': t.amount,
        'timestamp': format_datetime_ist(t.timestamp),
        'description': t.description
    } for t in txns]
    return jsonify(data)

########################################## Add Beneficiary Route ######################################

@app.route('/customer/add-beneficiary', methods=['POST'])
def add_beneficiary():
    data = body()
    customer_id = data.get('customer_id')
    name = (data.get('name') or '').strip()
    bank_name = (data.get('bank_name') or '').strip()
    account_number = str(data.get('account_number') or '').strip()
    ifsc_code = (data.get('ifsc_code') or '').strip().upper()
    transfer_mode = data.get('transfer_mode', 'IMPS')

    customer = Customer.query.get(customer_id)
    if not customer:
        return jsonify({'message': 'Customer not found'}), 404
    if not name or not account_number:
        return jsonify({'message': 'Beneficiary name and account number are required'}), 400

    # avoid duplicates
    if Beneficiary.query.filter_by(customer_id=customer_id, account_number=account_number).first():
        return jsonify({'message': 'Beneficiary already exists'}), 400

    _, otp_code = issue_otp(customer.id, "beneficiary", {"account_number": account_number})

    beneficiary = Beneficiary(
        name=name,
        bank_name=bank_name,
        account_number=account_number,
        ifsc_code=ifsc_code,
        transfer_mode=transfer_mode,
        verified=False,
        cooling_period_end=None,
        customer_id=customer_id
    )
    db.session.add(beneficiary)
    db.session.commit()

    subject = "OTP for Adding Beneficiary"
    message = f"Hello {customer.full_name},\n\nYour OTP for adding the beneficiary {name} is: {otp_code}\nIt is valid for 5 minutes.\n\nRegards,\nYour Bank"
    try:
        masked_acc = ("XXXX" + str(account_number)[-4:]) if account_number else "-"
        send_otp_email(
            customer.email, otp_code, f"add {name} as a beneficiary", name=customer.full_name,
            details={"Beneficiary": name, "Bank": bank_name or "-", "Account": masked_acc}
        )
    except Exception as e:
        print("Error sending email:", e)
        return jsonify({'message': 'Failed to send OTP email'}), 500

    return jsonify({'message': 'OTP sent for beneficiary addition'}), 200

########################################## Verify Beneficiary Route ####################################

@app.route('/customer/verify-beneficiary-otp', methods=['POST'])
def verify_beneficiary_otp():
    data = body()
    customer_id = data.get('customer_id')
    otp = data.get('otp')

    otp_entry, err = check_otp(customer_id, "beneficiary", otp)
    if err:
        return jsonify({'message': err}), 400
    # The OTP is for the beneficiary it was sent for
    account_number = otp_payload(otp_entry).get("account_number") or str(data.get('account_number') or '')

    beneficiary = Beneficiary.query.filter_by(customer_id=customer_id, account_number=account_number).first()
    if not beneficiary:
        return jsonify({'message': 'Beneficiary not found'}), 404

    # verify & apply cooling period (1 min)

    beneficiary.verified = True
    beneficiary.cooling_period_end = datetime.utcnow() + timedelta(minutes=1)
    otp_entry.is_used = True
    db.session.commit()

    return jsonify({'message': 'Beneficiary verified successfully. Cooling period started.'}), 200

####################################### GET All Beneficiary Route ######################################

@app.route('/customer/beneficiaries/<int:customer_id>', methods=['GET'])
def list_beneficiaries(customer_id):
    beneficiaries = Beneficiary.query.filter_by(customer_id=customer_id).all()
    result = []
    for b in beneficiaries:
        status = 'Pending Verification'
        if b.verified:
            if b.cooling_period_end and datetime.utcnow() < b.cooling_period_end:
                status = 'Cooling Period'
            else:
                status = 'Active'
        result.append({
            'name': b.name,
            'bank_name': b.bank_name,
            'account_number': b.account_number,
            'ifsc_code': b.ifsc_code,
            'transfer_mode': b.transfer_mode,
            'status': status,
            'added_at': format_datetime_ist(b.added_at)
        })
    return jsonify(result)


####################################### Update Banace Function #######################################

def update_account_balance(account, amount, transaction_type):
    if transaction_type == "credit":
        account.balance += amount
    elif transaction_type == "debit":
        if account.balance < amount:
            raise ValueError("Insufficient balance")
        account.balance -= amount
    
    db.session.commit()

####################################### Transfer Funds #######################################

# Not a public route any more: money only moves after OTP + transaction password (confirm-transfer)
def transfer_funds(sender_id, beneficiary_acc_number, amount, remarks=''):
    amount = to_amount(amount)
    if not amount or amount <= 0:
        return jsonify({'message': 'Invalid transfer amount'}), 400

    sender_acc = Account.query.filter_by(customer_id=sender_id).first()
    if not sender_acc:
        return jsonify({'message': 'Sender account not found'}), 404

    if sender_acc.balance < amount:
        return jsonify({'message': 'Insufficient balance'}), 400

    beneficiary = Beneficiary.query.filter_by(
        customer_id=sender_id,
        account_number=beneficiary_acc_number
    ).first()
    if not beneficiary:
        return jsonify({'message': 'Beneficiary not found'}), 404

    if not beneficiary.verified:
        return jsonify({'message': 'Beneficiary not verified yet'}), 400

    if beneficiary.cooling_period_end and datetime.utcnow() < beneficiary.cooling_period_end:
        return jsonify({'message': 'Cooling period active. Try later.'}), 400

    receiver_acc = Account.query.filter_by(account_number=beneficiary.account_number).first()
    internal_transfer = receiver_acc is not None


    if internal_transfer and receiver_acc.id == sender_acc.id:
        return jsonify({'message': 'Cannot transfer to same account'}), 400

    debit_txn = Transaction(
        account_id=sender_acc.id,
        transaction_type='debit',
        amount=amount,
        description=f'Transfer to {beneficiary.name} ({beneficiary.account_number}) - {remarks}'
    )
    db.session.add(debit_txn)
    sender_acc.balance -= amount

    if internal_transfer:
        credit_txn = Transaction(
            account_id=receiver_acc.id,
            transaction_type='credit',
            amount=amount,
            description=f'Transfer from {sender_acc.customer.full_name} ({sender_acc.account_number})'
        )
        db.session.add(credit_txn)
        receiver_acc.balance += amount
    else:
        credit_txn = None

    db.session.commit()

    send_notification(
        sender_id,
        "Debit Alert",
        f"₹{amount} debited to {beneficiary.name}.",
        sender_acc.customer.email
    )

    if internal_transfer:
        send_notification(
            receiver_acc.customer.id,
            "Credit Alert",
            f"₹{amount} credited from {sender_acc.customer.full_name}.",
            receiver_acc.customer.email
        )

    return jsonify({
        'message': f'₹{amount} transferred successfully to {beneficiary.name} '
                   + ('(Internal Transfer)' if internal_transfer else '(External Transfer)'),
        'debit_transaction_id': debit_txn.transaction_uuid,
        'credit_transaction_id': credit_txn.transaction_uuid if credit_txn else None
    }), 200

####################################### Initiate Transfer Funds #######################################

@app.route('/customer/initiate-transfer', methods=['POST'])
def initiate_transfer():
    data = body()
    customer_id = data.get('customer_id')
    amount = to_amount(data.get('amount'))
    beneficiary_account = str(data.get('beneficiary_account') or '').strip()
    remarks = (data.get('remarks') or '').strip()[:100]

    if not amount or amount <= 0:
        return jsonify({'message': 'Enter a valid amount'}), 400

    customer = Customer.query.get(customer_id)
    sender_acc = Account.query.filter_by(customer_id=customer_id).first()
    if not customer or not sender_acc:
        return jsonify({'message': 'Sender account not found'}), 404

    if sender_acc.balance < amount:
        return jsonify({'message': 'Insufficient balance'}), 400

    beneficiary = Beneficiary.query.filter_by(customer_id=customer.id, account_number=beneficiary_account).first()
    if not beneficiary:
        return jsonify({'message': 'Beneficiary not found'}), 404

    # The OTP approves exactly this payee and amount
    otp_entry, otp = issue_otp(customer.id, "transfer",
                               {"beneficiary_account": beneficiary_account, "amount": amount, "remarks": remarks})

    # Send OTP to customer email
    send_notification(
        customer_id,
        "Transaction OTP",
        f"Your OTP for confirming the transfer is {otp}",
        customer.email
    )

    return jsonify({
        "message": "OTP sent successfully",
        "session_id": otp_entry.id,
        "customer_id": customer_id,
        "amount": amount,
        "beneficiary_account": beneficiary_account
    }), 200

####################################### Confirm Transfer Funds #######################################

@app.route('/customer/confirm-transfer', methods=['POST'])
def confirm_transfer():
    data = body()

    session_id = data.get("session_id")
    entered_otp = data.get("otp")
    txn_password = data.get("transaction_password") or ""

    customer = Customer.query.get(data.get("customer_id"))
    if not customer:
        return jsonify({"message": "Customer not found"}), 404

    # 1. Check Transaction Password (HASHED)
    if not check_password_hash(customer.transaction_password, txn_password):
        return jsonify({"message": "Invalid transaction password"}), 400

    # 2. OTP Verification (must be this customer's transfer OTP)
    otp_entry, err = check_otp(customer.id, "transfer", entered_otp, session_id)
    if err:
        return jsonify({"message": err}), 400

    otp_entry.is_used = True
    db.session.commit()

    # 3. Move the money with the details saved when the OTP was sent
    p = otp_payload(otp_entry)
    return transfer_funds(customer.id, p.get("beneficiary_account"), p.get("amount"),
                          p.get("remarks") or (data.get("remarks") or "")[:100])

############################### UPI ID, QR and Scan & Pay (inside GIRO Bank) ##############################

def _upi_id(customer, account):
    """Each customer's UPI ID: first name + last 4 digits of the account, e.g. vikram3123@giro."""
    first = re.sub(r"[^a-z]", "", (customer.full_name or "user").split()[0].lower())[:12] or "user"
    return f"{first}{account.account_number[-4:]}@giro"


def _find_by_upi(vpa):
    """Find (customer, account) for a GIRO UPI ID. Also accepts <account number>@giro."""
    vpa = (vpa or "").strip().lower()
    if not vpa.endswith("@giro"):
        return None, None
    handle = vpa[:-5]
    if handle.isdigit():
        acc = Account.query.filter_by(account_number=handle).first()
        return (Customer.query.get(acc.customer_id), acc) if acc else (None, None)
    for acc in Account.query.filter(Account.account_number.like(f"%{handle[-4:]}")).all():
        cust = Customer.query.get(acc.customer_id)
        if cust and _upi_id(cust, acc) == vpa:
            return cust, acc
    return None, None


def _mask_acc(number):
    return "XXXX" + number[-4:] if number else ""


@app.route('/customer/upi/<int:customer_id>', methods=['GET'])
def my_upi(customer_id):
    customer = Customer.query.get(customer_id)
    account = Account.query.filter_by(customer_id=customer_id).first()
    if not customer or not account:
        return jsonify({"message": "Account not found"}), 404
    vpa = _upi_id(customer, account)
    from urllib.parse import quote
    return jsonify({
        "upi_id": vpa,
        "name": customer.full_name,
        "account": _mask_acc(account.account_number),
        "qr_payload": f"upi://pay?pa={vpa}&pn={quote(customer.full_name)}&cu=INR",
    }), 200


@app.route('/customer/upi/resolve', methods=['GET'])
def resolve_upi():
    vpa = request.args.get("upi_id", "")
    payer_id = request.args.get("customer_id", type=int)
    cust, acc = _find_by_upi(vpa)
    if not cust:
        return jsonify({"message": "No GIRO Bank customer found with this UPI ID"}), 404
    if payer_id and cust.id == payer_id:
        return jsonify({"message": "This is your own UPI ID. Choose someone else to pay."}), 400
    if not cust.is_active:
        return jsonify({"message": "This account can't receive money right now"}), 400
    return jsonify({"upi_id": _upi_id(cust, acc), "name": cust.full_name,
                    "account": _mask_acc(acc.account_number), "bank": "GIRO Bank"}), 200


@app.route('/customer/upi/initiate', methods=['POST'])
def upi_initiate():
    d = body()
    customer_id = d.get("customer_id")
    try:
        amount = round(float(d.get("amount", 0)), 2)
    except (TypeError, ValueError):
        amount = 0
    payer = Customer.query.get(customer_id)
    payer_acc = Account.query.filter_by(customer_id=customer_id).first()
    payee, payee_acc = _find_by_upi(d.get("upi_id"))
    if not payer or not payer_acc:
        return jsonify({"message": "Your account was not found"}), 404
    if not payee:
        return jsonify({"message": "No GIRO Bank customer found with this UPI ID"}), 404
    if payee.id == payer.id:
        return jsonify({"message": "You can't pay yourself"}), 400
    if amount <= 0:
        return jsonify({"message": "Enter a valid amount"}), 400
    if amount > 100000:
        return jsonify({"message": "UPI limit is Rs. 1,00,000 per payment"}), 400
    if payer_acc.balance < amount:
        return jsonify({"message": "Insufficient balance"}), 400

    entry, otp = issue_otp(payer.id, "upi", {"upi_id": _upi_id(payee, payee_acc), "amount": amount})
    send_notification(payer.id, "Transaction OTP",
                      f"Your OTP to pay Rs. {amount:,.2f} to {payee.full_name} by UPI is {otp}", payer.email)
    return jsonify({"message": "OTP sent successfully", "session_id": entry.id,
                    "payee_name": payee.full_name, "upi_id": _upi_id(payee, payee_acc), "amount": amount}), 200


@app.route('/customer/upi/confirm', methods=['POST'])
def upi_confirm():
    d = body()
    payer = Customer.query.get(d.get("customer_id"))
    if not payer:
        return jsonify({"message": "Your account was not found"}), 404
    if not check_password_hash(payer.transaction_password, d.get("transaction_password") or ""):
        return jsonify({"message": "Invalid transaction password"}), 400
    entry, err = check_otp(payer.id, "upi", d.get("otp"), d.get("session_id"))
    if err:
        return jsonify({"message": err}), 400

    # Payee and amount are the ones the OTP was sent for
    p = otp_payload(entry)
    payer_acc = Account.query.filter_by(customer_id=payer.id).first()
    payee, payee_acc = _find_by_upi(p.get("upi_id"))
    amount = to_amount(p.get("amount")) or 0
    if not payee or payee.id == payer.id or amount <= 0:
        return jsonify({"message": "Payment details changed. Please start again."}), 400
    if payer_acc.balance < amount:
        return jsonify({"message": "Insufficient balance"}), 400

    entry.is_used = True
    note = (d.get("note") or "").strip()[:60]
    ref = f"UPI{datetime.utcnow():%y%m%d%H%M%S}{random.randint(100, 999)}"
    payer_vpa, payee_vpa = _upi_id(payer, payer_acc), _upi_id(payee, payee_acc)
    payer_acc.balance -= amount
    payee_acc.balance += amount
    db.session.add(Transaction(account_id=payer_acc.id, transaction_type="debit", amount=amount,
                               description=f"UPI to {payee.full_name} ({payee_vpa}) - {note or 'Ref ' + ref}"))
    db.session.add(Transaction(account_id=payee_acc.id, transaction_type="credit", amount=amount,
                               description=f"UPI from {payer.full_name} ({payer_vpa}) - {note or 'Ref ' + ref}"))
    db.session.commit()
    update_spending_category(payer.id, amount, f"UPI to {payee.full_name}")

    send_notification(payer.id, "UPI Payment Successful",
                      f"Rs. {amount:,.2f} paid to {payee.full_name} ({payee_vpa}). UPI Ref {ref}. "
                      f"Balance: Rs. {payer_acc.balance:,.2f}", payer.email)
    send_notification(payee.id, "Money Received",
                      f"Rs. {amount:,.2f} received from {payer.full_name} ({payer_vpa}) by UPI. Ref {ref}.", payee.email)
    return jsonify({"message": "Payment successful", "reference": ref, "amount": amount,
                    "payee_name": payee.full_name, "upi_id": payee_vpa, "new_balance": payer_acc.balance}), 200


############################### Profile picture (customer, employee, manager) ##############################

AVATAR_DIR = os.path.realpath("uploads/avatars")
AVATAR_MAX_BYTES = 2 * 1024 * 1024
# First bytes of each allowed image type
AVATAR_TYPES = {b"\x89PNG\r\n\x1a\n": ("png", "image/png"), b"\xff\xd8\xff": ("jpg", "image/jpeg"),
                b"RIFF": ("webp", "image/webp")}


def _me():
    """The logged-in account (Customer / Bank_employee / Bank_manager row) from the token."""
    u = getattr(g, "user", None) or {}
    model = {"customer": Customer, "employee": Bank_employee, "manager": Bank_manager}.get(u.get("role"))
    return model.query.get(u.get("id")) if model else None


def _remove_avatar_file(path):
    if path:
        real = os.path.realpath(path)
        if real.startswith(AVATAR_DIR + os.sep) and os.path.isfile(real):
            try:
                os.remove(real)
            except OSError:
                pass


@app.route('/api/me', methods=['GET'])
def who_am_i():
    me = _me()
    if not me:
        return jsonify({"message": "Please log in again"}), 401
    return jsonify({"role": g.user["role"], "id": me.id,
                    "name": getattr(me, "full_name", None) or getattr(me, "name", ""),
                    "has_photo": bool(me.photo)}), 200


@app.route('/api/me/photo', methods=['GET'])
def my_photo():
    """Your own profile picture only (the token decides whose)."""
    me = _me()
    real = os.path.realpath(me.photo) if me and me.photo else ""
    if not real or not real.startswith(AVATAR_DIR + os.sep) or not os.path.isfile(real):
        return "", 204  # no picture yet (not an error, so the browser console stays clean)
    resp = send_file(real)
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.route('/api/me/photo', methods=['POST'])
def upload_my_photo():
    me = _me()
    if not me:
        return jsonify({"message": "Please log in again"}), 401
    f = request.files.get("photo")
    if not f or not f.filename:
        return jsonify({"message": "Please choose a photo"}), 400
    data = f.read(AVATAR_MAX_BYTES + 1)
    if len(data) > AVATAR_MAX_BYTES:
        return jsonify({"message": "Photo is too big. Please use one under 2 MB."}), 400
    kind = next((v for sig, v in AVATAR_TYPES.items() if data.startswith(sig)), None)
    if kind and kind[0] == "webp" and data[8:12] != b"WEBP":
        kind = None
    if not kind:
        return jsonify({"message": "Only JPG, PNG or WEBP pictures are allowed"}), 400
    os.makedirs(AVATAR_DIR, exist_ok=True)
    name = f"{g.user['role']}_{me.id}_{random.randint(100000, 999999)}.{kind[0]}"
    path = os.path.join("uploads", "avatars", name)
    with open(path, "wb") as out:
        out.write(data)
    old = me.photo
    me.photo = path
    db.session.commit()
    _remove_avatar_file(old)
    return jsonify({"message": "Profile picture updated", "has_photo": True}), 200


@app.route('/api/me/photo', methods=['DELETE'])
def delete_my_photo():
    me = _me()
    if not me:
        return jsonify({"message": "Please log in again"}), 401
    old = me.photo
    me.photo = None
    db.session.commit()
    _remove_avatar_file(old)
    return jsonify({"message": "Profile picture removed", "has_photo": False}), 200


############################### Add Money requests (approved by Manager or Cashier) ##############################

FUND_MODES = ["Cash deposit at branch", "Cheque deposit", "Transfer from another bank (NEFT/IMPS/RTGS)", "Demand draft"]
FUND_LIMIT = 200000


def _fund_json(r, with_customer=False):
    d = {
        "id": r.id, "amount": r.amount, "mode": r.mode, "reference": r.reference or "", "note": r.note or "",
        "status": r.status, "reason": r.reason or "",
        "created_at": utc_to_ist(r.created_at).strftime("%d %b %Y, %I:%M %p") if r.created_at else "",
        "decided_at": utc_to_ist(r.decided_at).strftime("%d %b %Y, %I:%M %p") if r.decided_at else "",
        "decided_by": (f"{r.decided_by_name} ({'Manager' if r.decided_by_role == 'manager' else 'Cashier'})"
                       if r.decided_by_name else ""),
    }
    if with_customer:
        c = Customer.query.get(r.customer_id)
        a = Account.query.get(r.account_id)
        d.update({"customer_id": r.customer_id, "customer_name": c.full_name if c else "",
                  "customer_email": c.email if c else "", "account": a.account_number if a else "",
                  "balance": a.balance if a else 0, "kyc_ok": bool(c and c.is_active)})
        if c:
            d.update(_segment_json(c))
    return d


def _fund_approver(d=None):
    """Returns (role, id, name) if the logged-in staff member may approve add-money requests, else None.
    Allowed: any Manager, or an active Employee whose role is Cashier."""
    user = getattr(g, "user", None) or {}
    role, staff_id = user.get("role"), user.get("id")
    if role == "manager":
        m = Bank_manager.query.get(staff_id)
        return ("manager", m.id, m.name) if m else None
    if role == "employee":
        e = Bank_employee.query.get(staff_id)
        if e and (e.status or "Active") == "Active" and "cashier" in (e.designation or "").lower():
            return ("cashier", e.id, e.name)
    return None


@app.route('/customer/fund-requests/<int:customer_id>', methods=['GET'])
def my_fund_requests(customer_id):
    rows = FundRequest.query.filter_by(customer_id=customer_id).order_by(FundRequest.created_at.desc()).limit(20).all()
    return jsonify({"modes": FUND_MODES, "limit": FUND_LIMIT, "requests": [_fund_json(r) for r in rows]}), 200


@app.route('/customer/fund-requests', methods=['POST'])
def create_fund_request():
    d = body()
    customer = Customer.query.get(d.get("customer_id"))
    account = Account.query.filter_by(customer_id=d.get("customer_id")).first()
    if not customer or not account:
        return jsonify({"message": "Account not found"}), 404
    if not customer.is_active:
        return jsonify({"message": "Your account is not active yet. Complete KYC first."}), 400
    try:
        amount = round(float(d.get("amount", 0)), 2)
    except (TypeError, ValueError):
        amount = 0
    if amount < 1:
        return jsonify({"message": "Enter a valid amount"}), 400
    if amount > FUND_LIMIT:
        return jsonify({"message": f"You can add up to Rs. {FUND_LIMIT:,} in one request"}), 400
    mode = d.get("mode") if d.get("mode") in FUND_MODES else FUND_MODES[0]
    if FundRequest.query.filter_by(customer_id=customer.id, status="Pending").count() >= 3:
        return jsonify({"message": "You already have 3 requests waiting for approval. Please wait for them first."}), 400
    r = FundRequest(customer_id=customer.id, account_id=account.id, amount=amount, mode=mode,
                    reference=(d.get("reference") or "").strip()[:100], note=(d.get("note") or "").strip()[:300])
    db.session.add(r)
    db.session.commit()
    send_notification(customer.id, "Add Money request received",
                      f"Your request #{r.id} to add Rs. {amount:,.2f} ({mode}) is waiting for approval by the bank. "
                      f"We will notify you once it is approved.", customer.email)
    return jsonify({"message": "Request sent for approval", "request": _fund_json(r)}), 201


@app.route('/customer/fund-requests/<int:req_id>/cancel', methods=['POST'])
def cancel_fund_request(req_id):
    r = FundRequest.query.get(req_id)
    if not r or r.customer_id != g.user["id"]:
        return jsonify({"message": "Request not found"}), 404
    if r.status != "Pending":
        return jsonify({"message": "Only pending requests can be cancelled"}), 400
    r.status = "Cancelled"
    r.decided_at = datetime.utcnow()
    db.session.commit()
    return jsonify({"message": "Request cancelled", "request": _fund_json(r)}), 200


@app.route('/api/staff/fund-requests', methods=['GET'])
def staff_fund_requests():
    who = _fund_approver()
    if not who:
        return jsonify({"message": "Only a Manager or a Cashier can see add-money requests"}), 403
    status = request.args.get("status", "Pending")
    q = FundRequest.query
    if status != "All":
        q = q.filter_by(status=status)
    rows = q.order_by(FundRequest.created_at.desc()).limit(200).all()
    counts = {s: FundRequest.query.filter_by(status=s).count() for s in ["Pending", "Approved", "Rejected"]}
    return jsonify({"requests": [_fund_json(r, True) for r in rows], "counts": counts,
                    "approver": {"role": who[0], "name": who[2]}}), 200


@app.route('/api/staff/fund-requests/<int:req_id>/<action>', methods=['POST'])
def staff_decide_fund_request(req_id, action):
    if action not in ("approve", "reject"):
        return jsonify({"message": "Unknown action"}), 404
    d = body()
    who = _fund_approver()
    if not who:
        return jsonify({"message": "Only a Manager or a Cashier can approve add-money requests"}), 403
    r = FundRequest.query.get(req_id)
    if not r:
        return jsonify({"message": "Request not found"}), 404
    if r.status != "Pending":
        by = f" by {r.decided_by_name}" if r.decided_by_name else ""
        return jsonify({"message": f"This request is already {r.status.lower()}{by}"}), 409
    reason = (d.get("reason") or "").strip()
    if action == "reject" and not reason:
        return jsonify({"message": "Please give a reason for rejecting"}), 400
    customer = Customer.query.get(r.customer_id)
    account = Account.query.get(r.account_id)
    r.decided_at = datetime.utcnow()
    r.decided_by_role, r.decided_by_id, r.decided_by_name = who
    if action == "reject":
        r.status, r.reason = "Rejected", reason[:300]
        db.session.commit()
        send_notification(customer.id, "Add Money request declined",
                          f"Your request #{r.id} to add Rs. {r.amount:,.2f} was declined. Reason: {r.reason}", customer.email)
        return jsonify({"message": "Request rejected", "request": _fund_json(r, True)}), 200

    r.status = "Approved"
    account.balance += r.amount
    ref = f" Ref {r.reference}" if r.reference else ""
    by = f"{who[2]} ({'Manager' if who[0] == 'manager' else 'Cashier'})"
    db.session.add(Transaction(account_id=account.id, transaction_type="credit", amount=r.amount,
                               description=f"Money added - {r.mode}{ref} (Request #{r.id}) approved by {by}"[:200]))
    db.session.commit()
    send_notification(customer.id, "Money added to your account",
                      f"Rs. {r.amount:,.2f} has been added to your GIRO Bank account ({r.mode}). "
                      f"Request #{r.id} approved. New balance: Rs. {account.balance:,.2f}", customer.email)
    return jsonify({"message": "Approved and credited", "request": _fund_json(r, True)}), 200


############################### Direct cash deposit at the branch (Manager or Cashier) ##############################
# A walk-in customer hands cash at the counter: the Cashier/Manager credits it straight away,
# no Add-Money request needed. The ledger line says who credited it.

CASH_DEPOSIT_LIMIT = 200000  # per deposit (cash of Rs 2 lakh or more in one go is not allowed)


def _staff_label(role):
    return "Branch Manager" if role == "manager" else "Cashier"


def _cash_json(c):
    cust = Customer.query.get(c.customer_id)
    acc = Account.query.get(c.account_id)
    t = Transaction.query.get(c.transaction_id) if c.transaction_id else None
    return {
        "id": c.id, "receipt_no": c.receipt_no, "amount": c.amount,
        "customer_id": c.customer_id, "customer_name": cust.full_name if cust else "",
        "account": acc.account_number if acc else "",
        "depositor_name": c.depositor_name or "", "note": c.note or "",
        "deposited_by": f"{c.staff_name} ({_staff_label(c.staff_role)})",
        "staff_role": c.staff_role, "staff_id": c.staff_id, "staff_name": c.staff_name,
        "balance_after": c.balance_after,
        "transaction_uuid": t.transaction_uuid if t else "",
        "description": t.description if t else "",
        "created_at": utc_to_ist(c.created_at).strftime("%d %b %Y, %I:%M %p") if c.created_at else "",
    }


@app.route('/api/staff/cash-deposit/customers', methods=['GET'])
def cash_deposit_find_customer():
    """Find a customer by account number, name, phone or email."""
    if not _fund_approver():
        return jsonify({"message": "Only a Manager or a Cashier can deposit cash"}), 403
    q = (request.args.get("q") or "").strip()
    if len(q) < 2:
        return jsonify({"customers": []}), 200
    like = f"%{q}%"
    rows = (Customer.query.outerjoin(Account, Account.customer_id == Customer.id)
            .filter(db.or_(Account.account_number.like(like), Customer.full_name.ilike(like),
                           Customer.phone.like(like), Customer.email.ilike(like)))
            .distinct().limit(10).all())
    out = []
    for c in rows:
        a = Account.query.filter_by(customer_id=c.id).first()
        if not a:
            continue
        out.append({"customer_id": c.id, "name": c.full_name, "email": c.email, "phone": c.phone,
                    "account": a.account_number, "balance": a.balance, "active": bool(c.is_active),
                    **_segment_json(c)})
    return jsonify({"customers": out}), 200


@app.route('/api/staff/cash-deposit', methods=['POST'])
def cash_deposit_create():
    who = _fund_approver()
    if not who:
        return jsonify({"message": "Only a Manager or a Cashier can deposit cash"}), 403
    d = body()
    acc_no = str(d.get("account_number") or "").strip()
    account = Account.query.filter_by(account_number=acc_no).first() if acc_no else None
    if not account:
        return jsonify({"message": "Account not found. Check the account number."}), 404
    customer = Customer.query.get(account.customer_id)
    if not customer or not customer.is_active:
        return jsonify({"message": "This account is not active (KYC pending or blocked). Cash can't be deposited."}), 400
    try:
        amount = round(float(d.get("amount", 0)), 2)
    except (TypeError, ValueError):
        amount = 0
    if amount < 1:
        return jsonify({"message": "Enter a valid amount"}), 400
    if amount >= CASH_DEPOSIT_LIMIT:
        return jsonify({"message": f"Cash deposit must be below Rs. {CASH_DEPOSIT_LIMIT:,} in one go"}), 400
    depositor = (d.get("depositor_name") or "").strip()[:100] or customer.full_name
    note = (d.get("note") or "").strip()[:300]
    role, staff_id, staff_name = who

    account.balance = round((account.balance or 0) + amount, 2)
    c = CashDeposit(customer_id=customer.id, account_id=account.id, amount=amount, depositor_name=depositor,
                    note=note, staff_role=role, staff_id=staff_id, staff_name=staff_name,
                    balance_after=account.balance)
    db.session.add(c)
    db.session.flush()
    c.receipt_no = f"CD-{utc_to_ist(datetime.utcnow()).strftime('%Y%m%d')}-{c.id:05d}"
    who_txt = f"{staff_name} ({_staff_label(role)}, Staff ID {staff_id})"
    extra = f" | Depositor: {depositor}" if depositor.lower() != customer.full_name.lower() else ""
    t = Transaction(account_id=account.id, transaction_type="credit", amount=amount,
                    description=f"Cash deposit at branch - Deposited by {who_txt} | Receipt {c.receipt_no}{extra}"[:200])
    db.session.add(t)
    db.session.flush()
    c.transaction_id = t.id
    db.session.commit()
    send_notification(customer.id, "Cash deposited to your account",
                      f"Rs. {amount:,.2f} cash was deposited to your GIRO Bank account at the branch by "
                      f"{staff_name} ({_staff_label(role)}). Receipt {c.receipt_no}. "
                      f"New balance: Rs. {account.balance:,.2f}", customer.email)
    return jsonify({"message": "Cash deposited", "deposit": _cash_json(c)}), 201


@app.route('/api/staff/cash-deposits', methods=['GET'])
def cash_deposit_list():
    who = _fund_approver()
    if not who:
        return jsonify({"message": "Only a Manager or a Cashier can see cash deposits"}), 403
    q = CashDeposit.query
    if request.args.get("mine") == "1":
        q = q.filter_by(staff_role=who[0], staff_id=who[1])
    rows = q.order_by(CashDeposit.created_at.desc()).limit(100).all()
    ist_today = utc_to_ist(datetime.utcnow()).date()
    today = [r for r in rows if r.created_at and utc_to_ist(r.created_at).date() == ist_today]
    return jsonify({"deposits": [_cash_json(r) for r in rows],
                    "today": {"count": len(today), "total": round(sum(r.amount for r in today), 2)},
                    "limit": CASH_DEPOSIT_LIMIT,
                    "staff": {"role": who[0], "name": who[2], "label": _staff_label(who[0])}}), 200


############################### Bill Payments / Recharges / FASTag Top-up ##############################

@app.route('/customer/recharge-plans', methods=['GET'])
def recharge_plans():
    plans = get_recharge_plans(request.args.get("type", "Mobile"), request.args.get("operator", ""))
    if not plans:
        return jsonify({"message": "No plans found for this operator"}), 404
    # "categories" keeps the display order (JSON objects get their keys sorted)
    return jsonify({"categories": list(plans.keys()), "plans": plans}), 200


@app.route('/customer/bill-options', methods=['GET'])
def bill_options():
    billers = {
        "Electricity": ["BESCOM (Bangalore)", "Tata Power", "Adani Electricity Mumbai", "MSEDCL (Maharashtra)",
                        "BSES Rajdhani (Delhi)", "BSES Yamuna (Delhi)", "TANGEDCO (Tamil Nadu)", "UPPCL (Uttar Pradesh)",
                        "WBSEDCL (West Bengal)", "TSSPDCL (Telangana)", "KSEB (Kerala)", "Torrent Power",
                        "CESC (Kolkata)", "PSPCL (Punjab)"],
        "Water": ["Delhi Jal Board", "BWSSB (Bangalore)", "MCGM Water (Mumbai)", "Hyderabad Metro Water",
                  "Pune Municipal Water", "Chennai Metro Water"],
        "Gas": ["Indraprastha Gas (IGL)", "Mahanagar Gas (MGL)", "Adani Total Gas", "Gujarat Gas", "Torrent Gas", "GAIL Gas"],
        "LPG Cylinder": ["Indane Gas", "Bharat Gas", "HP Gas"],
        "Broadband": ["JioFiber", "Airtel Xstream Fiber", "ACT Fibernet", "BSNL Broadband", "Hathway", "Excitel", "Tata Play Fiber"],
        "Postpaid Mobile": ["Jio Postpaid", "Airtel Postpaid", "Vi Postpaid", "BSNL Postpaid"],
        "Landline": ["Airtel Landline", "BSNL Landline", "MTNL Landline"],
        "Insurance": ["LIC of India", "HDFC Life", "ICICI Prudential Life", "SBI Life", "Star Health", "Max Life"],
        "Credit Card": ["GIRO Bank Credit Card", "HDFC Bank Credit Card", "ICICI Bank Credit Card", "SBI Card", "Axis Bank Credit Card"],
        "Loan EMI": ["Bajaj Finance", "HDFC Bank Loan", "ICICI Bank Loan", "Tata Capital", "Home Credit"],
        "Municipal Tax": ["BBMP Property Tax", "MCGM Property Tax", "MCD Property Tax", "GHMC Property Tax"],
        "Education Fees": ["School Fees", "College / University Fees", "Coaching Institute Fees"],
        "Transport": ["OLA", "Uber", "Rapido", "Metro", "Others"],
        "Food": ["Zomato", "Swiggy", "Zepto", "Others"],
        "Others": ["Housing Society Maintenance", "Cable TV", "Club / Gym Membership", "Donation", "Other Biller"],
    }
    account_labels = {
        "Electricity": "Consumer Number", "Water": "Connection ID", "Gas": "BP / Customer ID",
        "LPG Cylinder": "LPG ID or Registered Mobile", "Broadband": "Account / Customer ID",
        "Postpaid Mobile": "Mobile Number", "Landline": "Telephone Number (with STD code)",
        "Insurance": "Policy Number", "Credit Card": "Card Number", "Loan EMI": "Loan Account Number",
        "Municipal Tax": "Property ID", "Education Fees": "Student ID / Roll Number",
        "Transport": "Booking / Account ID", "Food": "Order / Account ID", "Others": "Account / Reference Number",
    }
    options = {
        "bill_types": list(billers.keys()),
        "billers": billers,
        "account_labels": account_labels,
        # older keys, kept so other screens keep working
        "electricity_providers": billers["Electricity"],
        "gas_providers": billers["Gas"],
        "internet_providers": billers["Broadband"],
        "mobile_operators": MOBILE_OPERATORS,
        "dth_providers": DTH_OPERATORS,
        "transport_providers": billers["Transport"],
        "food_providers": billers["Food"],
        "others_providers": billers["Others"],
    }
    return jsonify(options), 200

########################################## Perform Debit Function ######################################

def _perform_debit(account, amount, description):
    """
    Helper to debit an account, create Transaction and update balance.
    Returns tuple (success:boolean, payload:dict)
    """
    if amount <= 0:
        return False, {"message": "Amount must be positive."}
    if account.balance < amount:
        return False, {"message": "Insufficient balance."}

    txn = Transaction(
        account_id=account.id,
        transaction_type='debit',
        amount=amount,
        description=description
    )
    account.balance -= amount
    db.session.add(txn)
    db.session.commit()

    customer_id = account.customer_id
    category_name = update_spending_category(customer_id, amount, description)

    return True, {
        "message": "Transaction successful", 
        "transaction_id": txn.id, 
        "new_balance": account.balance,
        "category": category_name
    }

########################################## Pay Bill Route ######################################

def pay_bill(data):
    """
    Pay a bill for a customer.
    """
    # data = request.get_json() or {}
    customer_id = data.get('customer_id')
    bill_type = data.get('bill_type')
    biller = data.get('biller')
    amount = to_amount(data.get('amount')) or 0
    bill_account = data.get('bill_account') or ''

    if not customer_id or not bill_type or not biller or amount <= 0:
        return jsonify({'message': 'Missing or invalid fields'}), 400

    account = Account.query.filter_by(customer_id=customer_id).first()
    if not account:
        return jsonify({'message': 'Account not found'}), 404

    customer = Customer.query.get(customer_id)
    desc = f"Bill Payment: {biller} - {bill_type}"
    if bill_account:
        desc += f" (Ref: {bill_account})"

    ok, payload = _perform_debit(account, amount, desc)

    if ok:
        message = f"₹{amount} debited for {bill_type} bill payment to {biller}. " \
                  f"Your new balance is ₹{account.balance:.2f}."
        send_notification(customer.id, "Bill Payment Successful", message, customer.email)
    else:
        message = f"Your {bill_type} bill payment of ₹{amount} to {biller} failed due to {payload['message']}."
        send_notification(customer.id, "Bill Payment Failed", message, customer.email)

    status_code = 200 if ok else 400
    return jsonify(payload), status_code

########################################## Reacharge Route ######################################

def recharge(data):
    """
    Mobile / DTH recharge.
    """
    # data = request.get_json() or {}
    customer_id = data.get('customer_id')
    recharge_type = data.get('recharge_type')
    operator = data.get('operator')
    number = data.get('number')
    amount = to_amount(data.get('amount')) or 0

    if not customer_id or not recharge_type or not operator or not number or amount <= 0:
        return jsonify({'message': 'Missing or invalid fields'}), 400

    account = Account.query.filter_by(customer_id=customer_id).first()
    if not account:
        return jsonify({'message': 'Account not found'}), 404

    customer = Customer.query.get(customer_id)
    desc = f"{recharge_type} Recharge: {operator} - {number}"
    if (data.get('plan') or '').strip():
        desc += f" ({data['plan'].strip()[:80]})"
    ok, payload = _perform_debit(account, amount, desc)

    if ok:
        message = f"₹{amount} debited for your {recharge_type} recharge with {operator}. " \
                  f"Your new balance is ₹{account.balance:.2f}."
        send_notification(customer.id, "Recharge Successful", message, customer.email)
    else:
        message = f"Recharge of ₹{amount} for {operator} failed due to {payload['message']}."
        send_notification(customer.id, "Recharge Failed", message, customer.email)

    status_code = 200 if ok else 400
    return jsonify(payload), status_code

########################################## Fastatg Recharge ######################################

def fastag_topup(data):
    """
    FASTag top-up.
    """
    # data = request.get_json() or {}
    customer_id = data.get('customer_id')
    vehicle_number = data.get('vehicle_number')
    tag_id = data.get('tag_id') or ''
    amount = to_amount(data.get('amount')) or 0

    if not customer_id or not vehicle_number or amount <= 0:
        return jsonify({'message': 'Missing or invalid fields'}), 400

    account = Account.query.filter_by(customer_id=customer_id).first()
    if not account:
        return jsonify({'message': 'Account not found'}), 404

    customer = Customer.query.get(customer_id)
    desc = f"FASTag Top-up: {vehicle_number}"
    if tag_id:
        desc += f" (Tag: {tag_id})"

    ok, payload = _perform_debit(account, amount, desc)

    if ok:
        message = f"₹{amount} debited for FASTag top-up ({vehicle_number}). " \
                  f"Your new balance is ₹{account.balance:.2f}."
        send_notification(customer.id, "FASTag Top-up Successful", message, customer.email)
    else:
        message = f"FASTag top-up of ₹{amount} for {vehicle_number} failed due to {payload['message']}."
        send_notification(customer.id, "FASTag Top-up Failed", message, customer.email)

    status_code = 200 if ok else 400
    return jsonify(payload), status_code

########################################## Initiate Pay Bill ######################################

@app.route('/customer/initiate-pay-bill', methods=['POST'])
def _initiate_pay_bill_route():
    return initiate_pay_bill()

def _payer(customer_id, amount):
    """(customer, error_response) - checks the account exists and has enough money."""
    customer = Customer.query.get(customer_id)
    account = Account.query.filter_by(customer_id=customer_id).first()
    if not customer or not account:
        return None, (jsonify({"message": "Account not found"}), 404)
    if account.balance < amount:
        return None, (jsonify({"message": "Insufficient balance"}), 400)
    return customer, None


def initiate_pay_bill():
    data = body()
    customer_id = data.get("customer_id")
    amount = to_amount(data.get("amount"))
    bill_type = data.get("bill_type")
    biller = data.get("biller")
    bill_account = data.get("bill_account")

    if not customer_id or not amount or amount <= 0 or not bill_type or not biller:
        return jsonify({"message": "Missing required fields"}), 400

    customer, err = _payer(customer_id, amount)
    if err:
        return err
    otp_entry, otp = issue_otp(customer.id, "bill", {"customer_id": customer.id, "bill_type": bill_type,
                                                    "biller": biller, "bill_account": bill_account, "amount": amount})

    # Send OTP email
    send_notification(
        customer_id,
        "Transaction OTP",
        f"Your OTP for confirming the bill payment is {otp}",
        customer.email
    )

    return jsonify({
        "message": "OTP sent successfully",
        "session_id": otp_entry.id,
        "customer_id": customer_id,
        "amount": amount,
        "bill_type": bill_type,
        "biller": biller,
        "bill_account": bill_account
    }), 200

####################################### Initiate Reacharge Route #######################################

@app.route('/customer/initiate-recharge', methods=['POST'])
def initiate_recharge():
    data = body()
    customer_id = data.get("customer_id")
    amount = to_amount(data.get("amount"))
    recharge_type = data.get("recharge_type")
    operator = data.get("operator")
    number = str(data.get("number") or "").strip()

    if not customer_id or not amount or amount <= 0 or not recharge_type or not operator or not number:
        return jsonify({"message": "Missing required fields"}), 400
    if recharge_type == "Mobile" and not re.fullmatch(r"[6-9]\d{9}", number):
        return jsonify({"message": "Please enter a valid 10-digit mobile number"}), 400

    customer, err = _payer(customer_id, amount)
    if err:
        return err
    otp_entry, otp = issue_otp(customer.id, "recharge", {
        "customer_id": customer.id, "recharge_type": recharge_type, "operator": operator, "number": number,
        "amount": amount, "plan": (data.get("plan") or "").strip()[:80]})

    send_notification(
        customer_id,
        "Transaction OTP",
        f"Your OTP for confirming the recharge is {otp}",
        customer.email
    )

    return jsonify({
        "message": "OTP sent successfully",
        "session_id": otp_entry.id,
        "customer_id": customer_id,
        "amount": amount,
        "recharge_type": recharge_type,
        "operator": operator,
        "number": number
    }), 200

####################################### Initiate Fastag Route #######################################

@app.route('/customer/initiate-fastag', methods=['POST'])
def initiate_fastag():
    data = body()
    customer_id = data.get("customer_id")
    amount = to_amount(data.get("amount"))
    vehicle_number = (data.get("vehicle_number") or "").strip().upper()
    tag_id = data.get("tag_id") or ""

    if not customer_id or not amount or amount <= 0 or not vehicle_number:
        return jsonify({"message": "Missing required fields"}), 400

    customer, err = _payer(customer_id, amount)
    if err:
        return err
    otp_entry, otp = issue_otp(customer.id, "fastag", {"customer_id": customer.id, "vehicle_number": vehicle_number,
                                                      "tag_id": tag_id, "amount": amount})

    send_notification(
        customer_id,
        "Transaction OTP",
        f"Your OTP for confirming FASTag top-up is {otp}",
        customer.email
    )

    return jsonify({
        "message": "OTP sent successfully",
        "session_id": otp_entry.id,
        "customer_id": customer_id,
        "amount": amount,
        "vehicle_number": vehicle_number,
        "tag_id": tag_id
    }), 200

####################################### Confirm Bill Payment Route #######################################

@app.route('/customer/confirm-pay-bill', methods=['POST'])
def _confirm_pay_bill_route():
    return confirm_pay_bill()

def _confirm_payment(purpose):
    """Shared check for confirm-pay-bill / confirm-recharge / confirm-fastag.
    Returns (saved payment details, None) or (None, error response)."""
    data = body()
    customer = Customer.query.get(data.get("customer_id"))
    if not customer:
        return None, (jsonify({"message": "Customer not found"}), 404)
    if not check_password_hash(customer.transaction_password, data.get("transaction_password") or ""):
        return None, (jsonify({"message": "Invalid transaction password"}), 400)
    otp_entry, err = check_otp(customer.id, purpose, data.get("otp"), data.get("session_id"))
    if err:
        return None, (jsonify({"message": err}), 400)
    otp_entry.is_used = True
    db.session.commit()
    details = otp_payload(otp_entry)
    details["customer_id"] = customer.id
    return details, None


def confirm_pay_bill():
    payment_data, err = _confirm_payment("bill")
    if err:
        return err
    return pay_bill(payment_data)

####################################### Confirm Recharge Route #######################################

@app.route('/customer/confirm-recharge', methods=['POST'])
def confirm_recharge():
    recharge_data, err = _confirm_payment("recharge")
    if err:
        return err
    return recharge(recharge_data)

####################################### Confirm Fastag Route #######################################

@app.route('/customer/confirm-fastag', methods=['POST'])
def confirm_fastag():
    fastag_data, err = _confirm_payment("fastag")
    if err:
        return err
    return fastag_topup(fastag_data)

########################################## Update SPending Category Function ######################################

def update_spending_category(customer_id, amount, description):
    category_name = detect_category(description)
    
    # Fetch existing category for the customer
    category = SpendingCategory.query.filter_by(customer_id=customer_id, category_name=category_name).first()
    
    if not category:
        # If category doesn't exist, create it
        category = SpendingCategory(
            customer_id=customer_id,
            category_name=category_name,
            budget_limit=0,  # optional, can be updated later
            spent_amount=0.0
        )
        db.session.add(category)
    
    # Update spent amount
    category.spent_amount += amount
    db.session.commit()
    
    return category_name

########################################## Get Spending Categories Route ######################################

@app.route('/customer/spending-categories/<int:customer_id>', methods=['GET'])
def get_spending_categories(customer_id):
    """Spending summary built from the customer's real debit transactions.
    ?period=month (default, this calendar month in IST) | 30d | all"""
    period = request.args.get("period", "month")
    account = Account.query.filter_by(customer_id=customer_id).first()
    if not account:
        return jsonify({"categories": [], "total_spent": 0, "count": 0, "period": period}), 200

    q = Transaction.query.filter_by(account_id=account.id, transaction_type="debit")
    now_ist = datetime.now(IST)
    if period == "month":
        start_ist = now_ist.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        q = q.filter(Transaction.timestamp >= start_ist.astimezone(pytz.UTC).replace(tzinfo=None))
        label = now_ist.strftime("%B %Y")
    elif period == "30d":
        q = q.filter(Transaction.timestamp >= datetime.utcnow() - timedelta(days=30))
        label = "Last 30 days"
    else:
        period, label = "all", "All time"

    totals, counts = {}, {}
    for t in q.all():
        cat = detect_category(t.description or "")
        totals[cat] = totals.get(cat, 0.0) + float(t.amount or 0)
        counts[cat] = counts.get(cat, 0) + 1
    total_spent = round(sum(totals.values()), 2)

    category_list = [{
        "name": cat.capitalize(),
        "spent_amount": round(amount, 2),
        "count": counts[cat],
        "percentage": round(amount / total_spent * 100, 1) if total_spent else 0,
    } for cat, amount in totals.items()]
    category_list.sort(key=lambda x: x["spent_amount"], reverse=True)

    return jsonify({
        "categories": category_list,
        "total_spent": total_spent,
        "count": sum(counts.values()),
        "period": period,
        "period_label": label,
    }), 200

###################################### DELETE A BENEFICIARY Route #####################################

@app.route('/customer/delete-beneficiary', methods=['POST'])
def delete_beneficiary():
    data = request.get_json()
    customer_id = data.get('customer_id')
    account_number = data.get('account_number')

    beneficiary = Beneficiary.query.filter_by(customer_id=customer_id, account_number=account_number).first()
    if not beneficiary:
        return jsonify({'message': 'Beneficiary not found'}), 404

    db.session.delete(beneficiary)
    db.session.commit()
    return jsonify({'message': f'Beneficiary {beneficiary.name} deleted successfully.'}), 200

################################# VIEW BENEFICIARY Route #####################################

@app.route('/customer/view-beneficiary', methods=['GET'])
def view_beneficiary():
    customer_id = request.args.get('customer_id')
    account_number = request.args.get('account_number')

    beneficiary = Beneficiary.query.filter_by(customer_id=customer_id, account_number=account_number).first()
    if not beneficiary:
        return jsonify({'message': 'Beneficiary not found'}), 404

    status = 'Pending Verification'
    if beneficiary.verified:
        if beneficiary.cooling_period_end and datetime.utcnow() < beneficiary.cooling_period_end:
            status = 'Cooling Period'
        else:
            status = 'Active'

    result = {
        'name': beneficiary.name,
        'bank_name': beneficiary.bank_name,
        'account_number': beneficiary.account_number,
        'ifsc_code': beneficiary.ifsc_code,
        'transfer_mode': beneficiary.transfer_mode,
        'status': status,
        'added_at': format_datetime_ist(beneficiary.added_at)
    }

    return jsonify(result), 200

# routes/notifications.py

################################# Get all Notifications Route #####################################
@app.route('/api/notifications/<int:user_id>', methods=['GET'])
def get_notifications(user_id):
    notifications = Notification.query.filter_by(user_id=user_id).order_by(Notification.created_at.desc()).all()
    return jsonify([n.to_dict() for n in notifications])

################################# Create New Notifications Route #####################################

@app.route('/api/notifications', methods=['POST'])
def create_new_notification():
    data = body()
    title = (data.get('title') or '').strip()
    message = (data.get('message') or '').strip()
    if not data.get('user_id') or not title or not message:
        return jsonify({"message": "user_id, title and message are required"}), 400
    if not Customer.query.get(data.get('user_id')):
        return jsonify({"message": "Customer not found"}), 404
    new_notif = Notification(
        user_id=data.get('user_id'),
        title=title[:120],
        message=message
    )
    db.session.add(new_notif)
    db.session.commit()
    return jsonify(new_notif.to_dict()), 201

################################# Read New Notifications Route #####################################

@app.route('/api/notifications/<int:notification_id>/read', methods=['PUT'])
def mark_as_read(notification_id):
    notif = Notification.query.get(notification_id)
    if not notif or notif.user_id != g.user["id"]:
        return jsonify({"error": "Notification not found"}), 404
    notif.is_read = True
    db.session.commit()
    return jsonify({"message": "Notification marked as read"})

################################# Delete New Notifications Route #####################################

@app.route('/api/notifications/<int:notification_id>', methods=['DELETE'])
def delete_notification(notification_id):
    notif = Notification.query.get(notification_id)
    if not notif or notif.user_id != g.user["id"]:
        return jsonify({"error": "Notification not found"}), 404
    db.session.delete(notif)
    db.session.commit()
    return jsonify({"message": "Notification deleted"})


### Manager Code

@app.route('/manager/kyc/pending', methods=['GET'])
def get_pending_kyc():
    pending = KYC.query.filter_by(status="pending").all()
    result = []

    for k in pending:
        result.append({
            "kyc_id": k.id,
            "customer_id": k.customer_id,
            "customer_name": k.customer.full_name,
            "submitted_at": k.submitted_at,
            "aadhaar_file": k.aadhaar_file,
            "pan_file": k.pan_file,
            "photo_file": k.photo_file,
            "signature_file": k.signature_file
        })

    return jsonify(result), 200

################################# Approve Manager Route #####################################

@app.route('/manager/kyc/approve/<int:kyc_id>', methods=['POST'])
def approve_kyc(kyc_id):
    kyc = KYC.query.get(kyc_id)

    if not kyc:
        return jsonify({"error": "KYC record not found"}), 404

    # Check if customer exists (handle orphaned KYC records)
    customer = Customer.query.get(kyc.customer_id)
    if not customer:
        return jsonify({"error": "Customer associated with this KYC no longer exists"}), 400

    # Approving twice must not open a second account
    if kyc.status == "approved" or Account.query.filter_by(customer_id=customer.id).first():
        return jsonify({"error": "KYC is already approved and the account is open", "message": "KYC is already approved"}), 400

    # OTP verification is recommended but not required for manager/employee approval
    # Managers and employees can approve KYC manually even without OTP verification
    if not kyc.otp_verified:
        # Allow approval but log a warning
        print(f"Warning: Approving KYC {kyc_id} without OTP verification")

    data = request.get_json(silent=True) or {}
    comment = data.get("comment") or request.form.get("comment", "")

    kyc.status = "approved"
    kyc.reviewed_at = datetime.utcnow()
    kyc.reviewer_comment = comment
    
    # If OTP wasn't verified, mark it as verified now (manager override)
    if not kyc.otp_verified:
        kyc.otp_verified = True

    customer = Customer.query.get(kyc.customer_id)
    customer.is_active = True

    account_number = generate_account_number()
    account = Account(account_number=account_number, customer_id=customer.id)
    db.session.add(account)

    db.session.commit()

    initial_transaction = Transaction(
        account_id=account.id,
        transaction_type="credit",
        amount=10000.0,
        description="Initial account funding of ₹10,000"
    )
    db.session.add(initial_transaction)
    db.session.commit()

    send_email(
        customer.email,
        "KYC Approved",
        f"Dear {customer.full_name},\n\nYour KYC has been approved.\n"
        f"Your new bank account number is: {account_number}\n"
        f"You may now use all banking services."
    )

    # return jsonify({"message": "KYC Approved"}), 200
    return jsonify({
        "message": "KYC approved. Account created with ₹10,000 balance.",
        "account_number": account.account_number,
        "transaction_uuid": initial_transaction.transaction_uuid,
        "transaction_description": initial_transaction.description
    }), 200

################################# Reject KYC Request (Manager) Route ##################################

@app.route('/manager/kyc/reject/<int:kyc_id>', methods=['POST'])
def reject_kyc(kyc_id):
    kyc = KYC.query.get(kyc_id)

    if not kyc:
        return jsonify({"error": "KYC record not found"}), 404

    if kyc.status == "approved":
        return jsonify({"error": "This KYC is already approved", "message": "This KYC is already approved"}), 400

    data = request.get_json(silent=True) or {}
    comment = data.get("comment") or data.get("reason") or request.form.get("comment", "")

    customer = Customer.query.get(kyc.customer_id)
    customer_email = customer.email if customer else None
    customer_name = customer.full_name if customer else "Customer"

    # Update KYC status
    kyc.status = "rejected"
    kyc.reviewed_at = datetime.utcnow()
    kyc.reviewer_comment = comment

    if customer:
        customer.is_active = False
    db.session.commit()

    # Tell the customer why, and give them the link to upload documents again
    if customer_email:
        try:
            send_email(
                customer_email,
                "KYC Rejected - please upload again",
                f"Dear {customer_name},\n\nYour KYC could not be approved.\n"
                f"Reason: {comment if comment else 'Not specified'}\n\n"
                f"You can upload correct documents again here: http://localhost:8080/kyc-upload/{kyc.customer_id}\n"
                f"Or register again with the same email and mobile number to continue."
            )
        except Exception as e:
            print(f"Error sending rejection email: {str(e)}")

    return jsonify({"message": "KYC rejected. The customer can upload documents again."}), 200

################################# Docuemnts Route #####################################

@app.route('/kyc_docs/<path:filename>', methods=['GET'])
def serve_kyc_document(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

########################################## Profile View ############################################

@app.route("/customer/profile/<int:customer_id>", methods=["GET"])
def get_customer_profile(customer_id):
    try:
        customer = Customer.query.get(customer_id)
        if not customer:
            return jsonify({"message": "Customer not found"}), 404

        account = Account.query.filter_by(customer_id=customer_id).first()
        
        # Query KYC using raw SQL to avoid columns that don't exist in DB
        try:
            from sqlalchemy import text
            from datetime import datetime
            kyc_result = db.session.execute(
                text("SELECT status, aadhaar_file, pan_file, photo_file, signature_file, otp_verified, submitted_at, reviewed_at, reviewer_comment FROM kyc WHERE customer_id = :customer_id LIMIT 1"),
                {"customer_id": customer_id}
            ).fetchone()
            
            if kyc_result:
                # Helper function to format datetime safely
                def format_datetime(dt_value):
                    if dt_value is None:
                        return None
                    if isinstance(dt_value, str):
                        return dt_value  # Already a string, return as is
                    if isinstance(dt_value, datetime):
                        return format_datetime_ist(dt_value)
                    return str(dt_value)  # Fallback to string conversion
                
                kyc_data = {
                    "status": kyc_result[0] if kyc_result[0] else "not_submitted",
                    "aadhaar_file": kyc_result[1],
                    "pan_file": kyc_result[2],
                    "photo_file": kyc_result[3],
                    "signature_file": kyc_result[4],
                    "otp_verified": bool(kyc_result[5]) if kyc_result[5] is not None else False,
                    "submitted_at": format_datetime(kyc_result[6]),
                    "reviewed_at": format_datetime(kyc_result[7]),
                    "reviewer_comment": kyc_result[8]
                }
            else:
                kyc_data = {
                    "status": "not_submitted",
                    "aadhaar_file": None,
                    "pan_file": None,
                    "photo_file": None,
                    "signature_file": None,
                    "otp_verified": False,
                    "submitted_at": None,
                    "reviewed_at": None,
                    "reviewer_comment": None
                }
        except Exception as kyc_error:
            print(f"Error querying KYC: {str(kyc_error)}")
            kyc_data = {
                "status": "not_submitted",
                "aadhaar_file": None,
                "pan_file": None,
                "photo_file": None,
                "signature_file": None,
                "otp_verified": False,
                "submitted_at": None,
                "reviewed_at": None,
                "reviewer_comment": None
            }

        profile = {
            "customer_id": customer.id,
            "full_name": customer.full_name,
            "email": customer.email,
            "phone": customer.phone,
            "is_active": customer.is_active,
            "created_at": format_datetime_ist(customer.created_at) if (customer.created_at is not None) else None,

            "account": {
                "account_number": account.account_number if account else None,
                "account_type": account.account_type if account else None,
                "balance": float(account.balance) if account and account.balance else None,
                "created_at": format_datetime_ist(account.created_at) if (account and account.created_at) else None
            },

            "kyc": kyc_data
        }

        return jsonify(profile), 200
    except Exception as e:
        print(f"Error in get_customer_profile: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"message": f"Internal server error: {str(e)}"}), 500

########################################### Get KYC File ############################################

@app.route('/profile/kyc_docs/<path:filepath>', methods=['GET'])
def _kyc_doc_route(filepath):
    return serve_kyc_document_profile(filepath)

KYC_DIR = os.path.realpath("uploads/kyc")


def serve_kyc_document_profile(filepath):
    from urllib.parse import unquote
    filepath = unquote(filepath).replace("\\", "/")

    # Only files inside uploads/kyc can be opened (no app.py, banking.db, .env ...)
    real = os.path.realpath(filepath)
    if not real.startswith(KYC_DIR + os.sep) or not os.path.isfile(real):
        return jsonify({"message": "File not found"}), 404

    # A customer may open only the files of their own KYC
    if g.user and g.user["role"] == "customer":
        own = set()
        for k in KYC.query.filter_by(customer_id=g.user["id"]).all():
            for f in (k.aadhaar_file, k.pan_file, k.photo_file, k.signature_file):
                if f:
                    own.add(os.path.realpath(f))
        if real not in own:
            return jsonify({"message": "Not allowed"}), 403

    return send_file(real)

########################################### Mounesh's Code ############################################

# manager registration
########################################### Manager Registration ############################################
@app.route('/api/manager/register', methods = ['POST'])
    # or we can write - @app.post('/api/register')
def manager_register():
    # Only a logged-in manager reaches here (checked in security.py)
    credentials = body()
    for f in ("email", "name", "password", "contact_number"):
        if not str(credentials.get(f) or "").strip():
            return jsonify({"message": "Name, email, password and contact number are required"}), 400
    if not EMAIL_RE.match(credentials["email"].strip()):
        return jsonify({"message": "Please enter a valid email address"}), 400
    if not Bank_manager.query.filter_by(email=credentials["email"]).first():
        # dob_str = credentials.get("dob", "").strip()
        # if not dob_str:
        #     return jsonify({"error": "Date of Birth is required"}), 400  # Handle missing input
        
        new_manager = Bank_manager(email = credentials["email"],
                                        name = credentials["name"],
                                        password = generate_password_hash(credentials["password"]),
                                        role = 3,
                                        contact_number = credentials["contact_number"],
                                        date_of_regn = datetime.now().date())
        db.session.add(new_manager)
        db.session.commit()
        return jsonify({
            "message": "Manager created successfully"
        }), 201
    
    return jsonify({
        "message": "Manager already exits!"
    }), 400


    # employee registration
########################################### employee registration ############################################

@app.route('/api/employee/register', methods = ['POST'])
# or we can write - @app.post('/api/register')
def employee_register():
    credentials = body()
    for f in ("email", "name", "password", "contact_number"):
        if not str(credentials.get(f) or "").strip():
            return jsonify({"message": "Name, email, password and contact number are required"}), 400
    if not EMAIL_RE.match(credentials["email"].strip()):
        return jsonify({"message": "Please enter a valid email address"}), 400
    if not Bank_employee.query.filter_by(email=credentials["email"]).first():
        # dob_str = credentials.get("dob", "").strip()
        # if not dob_str:
        #     return jsonify({"error": "Date of Birth is required"}), 400  # Handle missing input
        
        new_employee = Bank_employee(email = credentials["email"],
                                        name = credentials["name"],
                                        password = generate_password_hash(credentials["password"]),
                                        role = 2,
                                        contact_number = credentials["contact_number"],
                                        date_of_regn = datetime.now().date(),
                                        status = "Pending",
                                        manager_id = _resolve_manager_id(credentials.get("manager_id")))
        db.session.add(new_employee)
        db.session.commit()
        return jsonify({
            "message": "Employee created successfully. Your account is waiting for manager approval."
        }), 201
    
    return jsonify({
        "message": "Employee already exits!"
    }), 400

########################################### Employee Login ############################################

@app.route('/api/employee/login', methods = ['POST'])
# or we can write - @app.post('/api/register')
def employee_login():
    credentials = body()
    if not credentials.get("email") or not credentials.get("password"):
        return jsonify({"message": "Email and password are required"}), 400
    emp = Bank_employee.query.filter_by(email=credentials["email"]).first()
    if not emp:
        return jsonify({
            "message": "Employee does not exist"
        }), 400
    elif not check_password_hash(emp.password,credentials['password']):
        return jsonify({
            "message": "Password does not match"
        }), 400
    elif (emp.status or "Active") == "Pending":
        return jsonify({
            "message": "Your staff account is waiting for manager approval."
        }), 403
    elif (emp.status or "Active") != "Active":
        return jsonify({
            "message": "Your staff account has been blocked. Please contact your manager."
        }), 403
    else:
        return jsonify({
            "message": "Login successful",
            "token": make_token("employee", emp.id),
            "role": "employee",
            "employee_id": emp.id,
            "name": emp.name,
            "email": emp.email,
            "designation": emp.designation or ""
        }), 201
        
########################################### Manager Login ############################################
        
@app.route('/api/manager/login', methods = ['POST'])
# or we can write - @app.post('/api/register')
def manager_login():
    credentials = body()
    if not credentials.get("email") or not credentials.get("password"):
        return jsonify({"message": "Email and password are required"}), 400
    manager = Bank_manager.query.filter_by(email=credentials["email"]).first()
    if not manager:
        return jsonify({
            "message": "Manager does not exist"
        }), 400

    elif not check_password_hash(manager.password,credentials['password']):
        return jsonify({
            "message": "Password does not match"
        }), 400
    else:
        return jsonify({
            "message": "Login successful",
            "token": make_token("manager", manager.id),
            "role": "manager",
            "manager_id": manager.id,
            "name": manager.name,
            "email": manager.email
        }), 201


########################################### Default manager + Manager controls ############################################

DEFAULT_MANAGER_EMAIL = "manager@giro.com"
DEFAULT_MANAGER_PASSWORD = "manager@123"


EMPLOYEE_ROLES = ["Branch Operations", "Cashier / Teller", "KYC Officer", "Loan Officer",
                  "Customer Support", "Relationship Manager", "Accountant", "IT Support"]


def ensure_employee_columns():
    """Add new bank_employee columns to an existing database (db.create_all never alters old tables)."""
    from sqlalchemy import inspect, text
    cols = [c["name"] for c in inspect(db.engine).get_columns("bank_employee")]
    if "designation" not in cols:
        with db.engine.begin() as conn:
            conn.execute(text("ALTER TABLE bank_employee ADD COLUMN designation VARCHAR"))
        print("Added 'designation' (employee role) column to bank_employee")


def ensure_security_columns():
    """Add the OTP purpose / details / wrong-try columns to an existing database (keeps all data)."""
    from sqlalchemy import inspect, text
    insp = inspect(db.engine)
    wanted = {
        "otp_verification": [("purpose", "VARCHAR(30)"), ("payload", "TEXT"), ("attempts", "INTEGER DEFAULT 0")],
        "kyc": [("otp_attempts", "INTEGER DEFAULT 0")],
        "customers": [("photo", "VARCHAR(200)"), ("segment", "VARCHAR(20) DEFAULT 'Normal'")],
        "bank_employee": [("photo", "VARCHAR")],
        "bank_manager": [("photo", "VARCHAR")],
    }
    for table, cols in wanted.items():
        have = [c["name"] for c in insp.get_columns(table)]
        for name, sql_type in cols:
            if name not in have:
                with db.engine.begin() as conn:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {sql_type}"))
                print(f"Added '{name}' column to {table}")


def _clean_designation(value):
    value = (value or "").strip()
    return value[:60] or None


def ensure_default_manager():
    """Make sure the default manager login (manager@giro.com / manager@123) always exists."""
    manager = Bank_manager.query.filter_by(email=DEFAULT_MANAGER_EMAIL).first()
    if not manager:
        manager = Bank_manager(email=DEFAULT_MANAGER_EMAIL, name="Branch Manager",
                               password=generate_password_hash(DEFAULT_MANAGER_PASSWORD),
                               role=3, contact_number="0000000000", status="Active",
                               date_of_regn=datetime.now().date())
        db.session.add(manager)
        print("Default manager created: manager@giro.com")
    elif not check_password_hash(manager.password, DEFAULT_MANAGER_PASSWORD):
        manager.password = generate_password_hash(DEFAULT_MANAGER_PASSWORD)
        print("Default manager password reset to the default")
    manager.status = "Active"
    # The same email registered as an employee would send the manager to the employee portal
    stray = Bank_employee.query.filter_by(email=DEFAULT_MANAGER_EMAIL).first()
    if stray and not stray.tasks:
        db.session.delete(stray)
    db.session.commit()


def _resolve_manager_id(value):
    try:
        if value not in (None, "") and Bank_manager.query.get(int(value)):
            return int(value)
    except (TypeError, ValueError):
        pass
    default = Bank_manager.query.filter_by(email=DEFAULT_MANAGER_EMAIL).first() or Bank_manager.query.first()
    return default.id if default else None


def _employee_json(emp):
    done = len([t for t in emp.tasks if (t.status or "").lower() in ("complete", "completed")])
    return {
        "id": emp.id, "name": emp.name, "email": emp.email,
        "contact_number": emp.contact_number,
        "designation": emp.designation or "",
        "status": emp.status or "Active",
        "joined": emp.date_of_regn.isoformat() if emp.date_of_regn else None,
        "total": len(emp.tasks), "completed": done, "pending": len(emp.tasks) - done,
    }


# ---------------------------------------------------------------------------
# Customer category (set by the Manager) + balance band (automatic).
# Staff see the labels. The customer only sees an unlabeled colour accent and
# 1-3 small dots on their dashboard/profile card, so the meaning stays internal.
# ---------------------------------------------------------------------------
SEGMENTS = {
    "Normal":   "#64748b",   # slate
    "Salaried": "#2563eb",   # blue
    "Student":  "#0d9488",   # teal
    "Premium":  "#c9a227",   # gold
    "HNI":      "#7c3aed",   # purple
}
TIERS = [  # (upper limit, level, label)
    (1_000_000, 1, "Below ₹10L"),
    (5_000_000, 2, "₹10L to ₹50L"),
    (float("inf"), 3, "Above ₹50L"),
]


def _segment_of(c):
    return c.segment if c.segment in SEGMENTS else "Normal"


def _tier_of(balance):
    b = float(balance or 0)
    for limit, level, label in TIERS:
        if b < limit:
            return level, label
    return 3, TIERS[-1][2]


def _customer_balance(c):
    return sum(float(a.balance or 0) for a in c.accounts) if c.accounts else 0.0


def _segment_json(c):
    seg = _segment_of(c)
    level, label = _tier_of(_customer_balance(c))
    return {"segment": seg, "segment_color": SEGMENTS[seg], "tier": level, "tier_label": label}


@app.route('/api/staff/segments', methods=['GET'])
def staff_segment_key():
    """The colour key for staff screens."""
    return jsonify({"segments": [{"name": k, "color": v} for k, v in SEGMENTS.items()],
                    "tiers": [{"level": lv, "label": lb} for _, lv, lb in TIERS]}), 200


@app.route('/api/staff/customers', methods=['GET'])
def staff_list_customers():
    """Read-only customer list for employees (and managers)."""
    customers = Customer.query.order_by(Customer.id.desc()).all()
    return jsonify([_customer_json(c) for c in customers]), 200


@app.route('/api/manager/customers/<int:cust_id>/segment', methods=['PUT'])
def manager_set_segment(cust_id):
    c = Customer.query.get(cust_id)
    if not c:
        return jsonify({"message": "Customer not found"}), 404
    seg = str((request.get_json(silent=True) or {}).get("segment", "")).strip()
    if seg not in SEGMENTS:
        return jsonify({"message": "Choose one of: " + ", ".join(SEGMENTS)}), 400
    c.segment = seg
    db.session.commit()
    return jsonify({"message": f"{c.full_name} is now marked {seg}", "customer": _customer_json(c)}), 200


@app.route('/customer/card-style/<int:customer_id>', methods=['GET'])
def customer_card_style(customer_id):
    """Only a colour and a dot count for the customer's own cards. No category names on purpose."""
    c = Customer.query.get(customer_id)
    if not c:
        return jsonify({"message": "Customer not found"}), 404
    s = _segment_json(c)
    return jsonify({"accent": s["segment_color"], "dots": s["tier"]}), 200


def _customer_json(c):
    kyc = KYC.query.filter_by(customer_id=c.id).order_by(KYC.id.desc()).first()
    kyc_status = kyc.status if kyc else None
    account = c.accounts[0] if c.accounts else None
    if c.is_active:
        status = "Active"
    elif kyc_status == "approved":
        status = "Blocked"
    elif kyc_status == "rejected":
        status = "KYC rejected"
    elif kyc_status == "pending":
        status = "KYC review"
    else:
        status = "Awaiting KYC"
    return {
        "id": c.id, "name": c.full_name, "email": c.email, "phone": c.phone,
        "joined": c.created_at.isoformat() if c.created_at else None,
        "status": status, "is_active": bool(c.is_active),
        "kyc_status": kyc_status, "kyc_id": kyc.id if kyc else None,
        "account_number": account.account_number if account else None,
        "balance": account.balance if account else None,
        "open_remarks": CustomerRemark.query.filter_by(customer_id=c.id, status="Open").count(),
        **_segment_json(c),
    }


@app.route('/api/manager/employees', methods=['GET'])
def manager_list_employees():
    emps = Bank_employee.query.order_by(Bank_employee.id.desc()).all()
    return jsonify([_employee_json(e) for e in emps]), 200


@app.route('/api/manager/employee-roles', methods=['GET'])
def manager_employee_roles():
    used = {e.designation for e in Bank_employee.query.all() if e.designation}
    return jsonify(EMPLOYEE_ROLES + sorted(used - set(EMPLOYEE_ROLES))), 200


@app.route('/api/manager/employees', methods=['POST'])
def manager_add_employee():
    d = request.get_json() or {}
    for f in ("name", "email", "password", "contact_number"):
        if not (d.get(f) or "").strip():
            return jsonify({"message": f"{f.replace('_', ' ').title()} is required"}), 400
    if Bank_employee.query.filter_by(email=d["email"].strip()).first() or Bank_manager.query.filter_by(email=d["email"].strip()).first():
        return jsonify({"message": "This email is already registered"}), 400
    emp = Bank_employee(name=d["name"].strip(), email=d["email"].strip(),
                        password=generate_password_hash(d["password"]),
                        contact_number=d["contact_number"].strip(), role=2, status="Active",
                        designation=_clean_designation(d.get("designation")),
                        date_of_regn=datetime.now().date(),
                        manager_id=_resolve_manager_id(d.get("manager_id")))
    db.session.add(emp)
    db.session.commit()
    return jsonify({"message": "Employee onboarded", "employee": _employee_json(emp)}), 201


@app.route('/api/manager/employees/<int:emp_id>', methods=['PUT'])
def manager_update_employee(emp_id):
    emp = Bank_employee.query.get(emp_id)
    if not emp:
        return jsonify({"message": "Employee not found"}), 404
    d = request.get_json() or {}
    if "status" in d:
        if d["status"] not in ("Active", "Pending", "Blocked"):
            return jsonify({"message": "Status must be Active, Pending or Blocked"}), 400
        emp.status = d["status"]
    if (d.get("name") or "").strip():
        emp.name = d["name"].strip()
    if (d.get("contact_number") or "").strip():
        emp.contact_number = d["contact_number"].strip()
    if (d.get("email") or "").strip() and d["email"].strip() != emp.email:
        if Bank_employee.query.filter_by(email=d["email"].strip()).first():
            return jsonify({"message": "This email is already registered"}), 400
        emp.email = d["email"].strip()
    if (d.get("password") or "").strip():
        emp.password = generate_password_hash(d["password"])
    if "designation" in d:
        emp.designation = _clean_designation(d.get("designation"))
    db.session.commit()
    return jsonify({"message": "Employee updated", "employee": _employee_json(emp)}), 200


@app.route('/api/manager/employees/<int:emp_id>', methods=['DELETE'])
def manager_remove_employee(emp_id):
    emp = Bank_employee.query.get(emp_id)
    if not emp:
        return jsonify({"message": "Employee not found"}), 404
    reassign_to = request.args.get("reassign_to", type=int)
    if emp.tasks:
        target = Bank_employee.query.get(reassign_to) if reassign_to else None
        if not target or target.id == emp.id:
            return jsonify({"message": f"{emp.name} has {len(emp.tasks)} task(s). Choose who should take them over.",
                            "needs_reassign": True}), 409
        for t in list(emp.tasks):
            t.employee_id = target.id
        db.session.flush()
        db.session.expire(emp, ["tasks"])
    db.session.delete(emp)
    db.session.commit()
    return jsonify({"message": "Employee removed"}), 200


@app.route('/api/manager/customers', methods=['GET'])
def manager_list_customers():
    customers = Customer.query.order_by(Customer.id.desc()).all()
    return jsonify([_customer_json(c) for c in customers]), 200


@app.route('/api/manager/customers/<int:cust_id>/status', methods=['PUT'])
def manager_customer_status(cust_id):
    c = Customer.query.get(cust_id)
    if not c:
        return jsonify({"message": "Customer not found"}), 404
    action = (request.get_json() or {}).get("action")
    if action == "block":
        c.is_active = False
        msg = "Customer blocked"
    elif action == "unblock":
        if not c.accounts:
            return jsonify({"message": "Approve this customer's KYC first so an account is created."}), 400
        c.is_active = True
        msg = "Customer unblocked"
    else:
        return jsonify({"message": "Action must be block or unblock"}), 400
    db.session.commit()
    try:
        send_email(c.email, "Account status updated",
                   f"Your GIRO Bank account has been {'re-activated' if c.is_active else 'temporarily blocked'} by the bank.")
    except Exception as e:
        print("Status email failed:", e)
    return jsonify({"message": msg, "customer": _customer_json(c)}), 200


@app.route('/api/manager/customers/<int:cust_id>', methods=['DELETE'])
def manager_remove_customer(cust_id):
    c = Customer.query.get(cust_id)
    if not c:
        return jsonify({"message": "Customer not found"}), 404
    # Remove everything that points at this customer (and their accounts), then the customer
    account_ids = [a.id for a in c.accounts]
    for model in db.Model.registry._class_registry.values():
        table = getattr(model, "__table__", None)
        if table is None or model in (Customer, Account):
            continue
        for col in table.columns:
            for fk in col.foreign_keys:
                target = fk.target_fullname
                if target == "customers.id":
                    model.query.filter(col == c.id).delete(synchronize_session=False)
                elif target == "accounts.id" and account_ids:
                    model.query.filter(col.in_(account_ids)).delete(synchronize_session=False)
    Account.query.filter_by(customer_id=c.id).delete(synchronize_session=False)
    db.session.flush()
    db.session.expire_all()
    db.session.delete(Customer.query.get(cust_id))
    db.session.commit()
    return jsonify({"message": "Customer removed"}), 200


@app.route('/api/manager/tasks/<int:task_id>', methods=['PUT'])
def manager_update_task(task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({"message": "Task not found"}), 404
    d = request.get_json() or {}
    if d.get("employee_id"):
        if not Bank_employee.query.get(int(d["employee_id"])):
            return jsonify({"message": "Employee not found"}), 400
        task.employee_id = int(d["employee_id"])
    if d.get("priority") in ("High", "Medium", "Low"):
        task.priority = d["priority"]
    if d.get("due_date"):
        task.due_date = datetime.strptime(d["due_date"], "%Y-%m-%d")
    if d.get("status") in ("Pending", "complete"):
        task.status = d["status"]
    db.session.commit()
    return jsonify({"message": "Task updated"}), 200


@app.route('/api/manager/tasks/<int:task_id>', methods=['DELETE'])
def manager_delete_task(task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({"message": "Task not found"}), 404
    db.session.delete(task)
    db.session.commit()
    return jsonify({"message": "Task deleted"}), 200


########################################### Customer remarks (bank requests) ############################################

REMARK_CATEGORIES = ("Document required", "Update details", "Account review", "General")


def _remark_json(r, staff=True):
    data = {
        "id": r.id, "customer_id": r.customer_id, "category": r.category,
        "message": r.message, "status": r.status,
        "created_at": r.created_at.isoformat() if r.created_at else None,
        "resolved_at": r.resolved_at.isoformat() if r.resolved_at else None,
    }
    if staff:
        emp = Bank_employee.query.get(r.employee_id) if r.employee_id else None
        data.update({"internal_note": r.internal_note, "employee_id": r.employee_id,
                     "employee": emp.name if emp else None, "task_id": r.task_id})
    return data


@app.route('/api/manager/customers/<int:cust_id>/remarks', methods=['GET'])
def manager_list_remarks(cust_id):
    rows = CustomerRemark.query.filter_by(customer_id=cust_id).order_by(CustomerRemark.id.desc()).all()
    return jsonify([_remark_json(r) for r in rows]), 200


@app.route('/api/manager/customers/<int:cust_id>/remarks', methods=['POST'])
def manager_add_remark(cust_id):
    c = Customer.query.get(cust_id)
    if not c:
        return jsonify({"message": "Customer not found"}), 404
    d = request.get_json() or {}
    message = (d.get("message") or "").strip()
    if not message:
        return jsonify({"message": "Write what the customer needs to do"}), 400
    category = d.get("category") if d.get("category") in REMARK_CATEGORIES else "General"
    remark = CustomerRemark(customer_id=c.id, category=category, message=message,
                            internal_note=(d.get("internal_note") or "").strip() or None,
                            created_by=d.get("manager_id") or None, status="Open")

    # Optional: hand the follow-up to an employee as a normal task
    emp_id = d.get("employee_id")
    if emp_id:
        emp = Bank_employee.query.get(int(emp_id))
        if not emp:
            return jsonify({"message": "Employee not found"}), 400
        try:
            due = datetime.strptime(d["due_date"], "%Y-%m-%d") if d.get("due_date") else datetime.now() + timedelta(days=3)
        except ValueError:
            return jsonify({"message": "Due date must be YYYY-MM-DD"}), 400
        task = Task(employee_id=emp.id, customer_id=c.id, title=f"Follow up: {category}",
                    description=message + (f"\nNote: {remark.internal_note}" if remark.internal_note else ""),
                    priority=d.get("priority") if d.get("priority") in ("High", "Medium", "Low") else "Medium",
                    due_date=due, status="Pending")
        db.session.add(task)
        db.session.flush()
        remark.employee_id = emp.id
        remark.task_id = task.id

    db.session.add(remark)
    db.session.commit()

    try:
        send_notification(c.id, f"Action needed: {category}",
                          f"GIRO Bank is asking for the following:\n\n{message}\n\n"
                          "Please log in to your account to see the details.", c.email)
    except Exception as e:
        print("Remark notification failed:", e)
    return jsonify({"message": "Remark sent to the customer", "remark": _remark_json(remark)}), 201


@app.route('/api/manager/remarks/<int:remark_id>', methods=['PUT'])
def manager_update_remark(remark_id):
    r = CustomerRemark.query.get(remark_id)
    if not r:
        return jsonify({"message": "Remark not found"}), 404
    status = (request.get_json() or {}).get("status")
    if status not in ("Open", "Resolved"):
        return jsonify({"message": "Status must be Open or Resolved"}), 400
    r.status = status
    r.resolved_at = datetime.utcnow() if status == "Resolved" else None
    if status == "Resolved" and r.task_id:
        task = Task.query.get(r.task_id)
        if task:
            task.status = "complete"
    db.session.commit()
    return jsonify({"message": "Remark updated", "remark": _remark_json(r)}), 200


@app.route('/api/manager/remarks/<int:remark_id>', methods=['DELETE'])
def manager_delete_remark(remark_id):
    r = CustomerRemark.query.get(remark_id)
    if not r:
        return jsonify({"message": "Remark not found"}), 404
    db.session.delete(r)
    db.session.commit()
    return jsonify({"message": "Remark deleted"}), 200


@app.route('/api/customer/<int:cust_id>/remarks', methods=['GET'])
def customer_remarks(cust_id):
    """What the customer sees: only the message, never internal notes or staff names."""
    rows = CustomerRemark.query.filter_by(customer_id=cust_id).order_by(CustomerRemark.id.desc()).all()
    return jsonify([_remark_json(r, staff=False) for r in rows]), 200


########################################### Staff Overview (dashboards) ############################################

@app.route('/api/staff/overview', methods=['GET'])
def staff_overview():
    """Live numbers for the Manager and Employee dashboards."""
    def is_done(status):
        return (status or '').lower() in ('complete', 'completed', 'resolved')

    tasks = Task.query.all()
    employees = Bank_employee.query.all()
    issues = Issue.query.all()
    kyc_all = KYC.query.all()

    per_employee = []
    for emp in employees:
        emp_tasks = [t for t in tasks if t.employee_id == emp.id]
        done = len([t for t in emp_tasks if is_done(t.status)])
        per_employee.append({
            "id": emp.id,
            "name": emp.name,
            "email": emp.email,
            "status": emp.status,
            "designation": emp.designation or "",
            "total": len(emp_tasks),
            "completed": done,
            "pending": len(emp_tasks) - done,
        })

    kyc_counts = {"pending": 0, "approved": 0, "rejected": 0}
    for k in kyc_all:
        key = (k.status or 'pending').lower()
        kyc_counts[key] = kyc_counts.get(key, 0) + 1

    completed = len([t for t in tasks if is_done(t.status)])
    return jsonify({
        "employees": per_employee,
        "customers": [{"id": c.id, "name": c.full_name, "email": c.email} for c in Customer.query.order_by(Customer.id).all()],
        "tasks": {
            "total": len(tasks),
            "completed": completed,
            "pending": len(tasks) - completed,
            "high_priority": len([t for t in tasks if (t.priority or '').lower() == 'high' and not is_done(t.status)]),
            "overdue": len([t for t in tasks if not is_done(t.status) and t.due_date and t.due_date.date() < datetime.now().date()]),
        },
        "issues": {
            "total": len(issues),
            "open": len([i for i in issues if not is_done(i.status)]),
        },
        "kyc": kyc_counts,
        "accounts": Account.query.count(),
    }), 200


# ==============================================================================
# AI FEATURES (Team 41 Integration)
# ==============================================================================
from ai_service import ai

# --- Feature 1: Robust KYC Analyzer ---
@app.route('/api/kyc/analyze/<int:kyc_id>', methods=['POST'])
def analyze_kyc_document(kyc_id):
    try:
        kyc_record = KYC.query.get(kyc_id)
        if not kyc_record:
            response = jsonify({"message": "Record not found"})
            return response, 404
        
        # 1. Collect all 4 files (Robust check)
        documents = {
            "Aadhaar": kyc_record.aadhaar_file,
            "PAN": kyc_record.pan_file,
            "Photo": kyc_record.photo_file,
            "Signature": kyc_record.signature_file
        }

        # 2. Run AI
        customer = Customer.query.get(kyc_record.customer_id)
        result = ai.analyze_kyc(documents, customer_name=customer.full_name if customer else None)
        
        # 3. Save
        kyc_record.ai_remarks = result
        kyc_record.ai_validation_status = ai.last_kyc_status or ("Valid" if "Valid" in result else "Review Needed")
        db.session.commit()

        response = jsonify({
            "ai_status": kyc_record.ai_validation_status,
            "ai_remarks": result
        })
        return response, 200
    except Exception as e:
        print(f"Error in analyze_kyc_document: {str(e)}")
        import traceback
        traceback.print_exc()
        response = jsonify({"message": f"Internal server error: {str(e)}"})
        return response, 500


# --- Feature 2: Dispute Drafter (Smart Context) ---
@app.route('/api/employee/draft-dispute/<int:issue_id>', methods=['GET'])
def draft_dispute(issue_id):
    issue = Issue.query.get(issue_id)
    if not issue: return jsonify({"error": "Issue not found"}), 404

    # 1. Fetch Account Info
    account = Account.query.filter_by(customer_id=issue.customer_id).first()
    recent_txns = []
    current_balance = 0.0 # Default
    
    if account:
        current_balance = account.balance  # <--- CAPTURE BALANCE
        
        # Get last 5 transactions
        txns = Transaction.query.filter_by(account_id=account.id)\
               .order_by(Transaction.timestamp.desc()).limit(5).all()
        recent_txns = [
            {"date": format_datetime_ist(t.timestamp).split()[0] if t.timestamp else None, "desc": t.description, "amount": t.amount}
            for t in txns
        ]

    # 2. Memory: Get past resolved issues
    resolved = Issue.query.filter_by(status="Complete").all()
    past_history = [i.resolution_summary for i in resolved if i.resolution_summary]

    # 3. Generate (Passing Balance now)
    draft = ai.draft_dispute_response(issue.description, recent_txns, past_history, current_balance)
    return jsonify({"suggested_response": draft})

# --- Send Dispute Email to Customer ---
@app.route('/api/employee/send-dispute-email/<int:issue_id>', methods=['POST'])
def send_dispute_email(issue_id):
    try:
        issue = Issue.query.get(issue_id)
        if not issue:
            return jsonify({"error": "Issue not found"}), 404

        data = request.get_json()
        draft_message = data.get("draft_message", "")
        employee_name = data.get("employee_name", "Bank Representative")

        if not draft_message:
            return jsonify({"error": "Draft message is required"}), 400

        # Get customer email
        customer = Customer.query.get(issue.customer_id)
        if not customer or not customer.email:
            return jsonify({"error": "Customer email not found"}), 404

        # Replace [Your name] or similar placeholders with employee name if not already done
        final_message = draft_message.replace("[Your name]", employee_name)
        final_message = final_message.replace("[your name]", employee_name)
        final_message = final_message.replace("Your name", employee_name)

        # Send email
        subject = f"Response to Your Issue: {issue.title}"
        send_email(customer.email, subject, final_message)

        # Update issue status to complete and store resolution summary
        issue.status = "Complete"
        issue.resolution_summary = final_message
        db.session.commit()

        return jsonify({
            "message": "Email sent successfully",
            "email_sent": True
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"Error sending dispute email: {str(e)}")
        return jsonify({"error": f"Failed to send email: {str(e)}"}), 500

def _coach_profile(customer_id):
    """Everything the spending coach needs about one customer."""
    account = Account.query.filter_by(customer_id=customer_id).first()
    customer = Customer.query.get(customer_id)
    if not account or not customer:
        return None
    since = datetime.utcnow() - timedelta(days=120)
    txns = Transaction.query.filter_by(account_id=account.id)\
        .filter(Transaction.timestamp >= since)\
        .order_by(Transaction.timestamp.desc()).limit(300).all()
    budgets = {c.category_name: c.budget_limit for c in SpendingCategory.query.filter_by(customer_id=customer_id).all()
               if c.budget_limit}
    return {
        "name": customer.full_name,
        "balance": account.balance,
        "txns": [{"type": t.transaction_type, "amount": t.amount, "desc": t.description or "", "ts": t.timestamp}
                 for t in txns],
        "budgets": budgets,
    }


# --- Feature 3: Spending Coach (Simple) ---
@app.route('/api/customer/coach/<int:customer_id>', methods=['GET'])
def spending_coach(customer_id):
    try:
        account = Account.query.filter_by(customer_id=customer_id).first()
        if not account: 
            response = jsonify({"error": "No account"})
            return response, 404

        # 1. Get recent debits
        txns = Transaction.query.filter_by(account_id=account.id)\
               .filter(Transaction.transaction_type == 'debit')\
               .order_by(Transaction.timestamp.desc()).limit(15).all()
        
        txn_data = [{"desc": t.description, "amount": t.amount} for t in txns]

        # 2. Personalised coach: real analysis + suggestions (works without the AI model)
        profile = _coach_profile(customer_id)
        if profile:
            advice = ai.coach(profile, request.args.get("q", ""))
        else:
            advice = ai.spending_tips(txn_data)
        response = jsonify({"advice": advice})
        return response, 200
    except Exception as e:
        print(f"Error in spending_coach: {str(e)}")
        import traceback
        traceback.print_exc()
        response = jsonify({"error": f"Internal server error: {str(e)}"})
        return response, 500

# --- Feature 4: Smart Banking Chatbot ---
# --- Feature 4: Smart Banking Chatbot ---
@app.route('/api/chat', methods=['POST'])
def chat_bot():
    data = request.get_json()
    user_message = data.get('message', '')
    user_id = data.get('user_id') 
    
    # Detect if user is asking about a specific category
    requested_category = detect_category_from_query(user_message)
    
    # Detect if user is asking for spending advice
    is_advice_query = is_spending_advice_query(user_message)
    
    # Spending questions go to the personalised coach when the language model isn't installed
    coach_words = ("spend", "analy", "save", "saving", "habit", "expense", "budget", "tip", "advice", "coach", "suggest")
    if user_id and not ai.llm and (requested_category or any(w in user_message.lower() for w in coach_words)):
        profile = _coach_profile(user_id)
        if profile:
            return jsonify({"response": ai.coach(profile, user_message)}), 200

    # 1. Fetch Context (Balance + Spending Habits + Account Details)
    context_data = "User is a guest (No ID provided)."
    coach_advice = None
    
    if user_id:
        account = Account.query.filter_by(customer_id=user_id).first()
        customer = Customer.query.get(user_id)
        
        # Get spending coach advice if it's an advice query
        if is_advice_query and account:
            try:
                # Get recent debits (same as spending_coach endpoint)
                txns = Transaction.query.filter_by(account_id=account.id)\
                       .filter(Transaction.transaction_type == 'debit')\
                       .order_by(Transaction.timestamp.desc()).limit(15).all()
                
                if txns:
                    txn_data = [{"desc": t.description, "amount": t.amount} for t in txns]
                    coach_advice = ai.spending_tips(txn_data)
            except Exception as e:
                print(f"Error getting spending coach advice: {str(e)}")
                coach_advice = None
        
        if account and customer:
            # A. Basic Account Details
            # We hardcode IFSC because it's usually constant for a specific branch
            account_info = (
                f"Customer Name: {customer.full_name}\n"
                f"Account Number: {account.account_number}\n"
                f"IFSC Code: GIRO0001 (GIROBANK Main Branch)\n"
                f"Account Type: {account.account_type}\n"
                f"Current Balance: Rs. {account.balance}"
            )
            
            # B. Get Spending Summary
            txns = Transaction.query.filter_by(account_id=account.id)\
                   .filter(Transaction.transaction_type == 'debit')\
                   .order_by(Transaction.timestamp.desc()).limit(30).all()
            
            # If specific category requested, filter transactions for that category
            if requested_category:
                category_txns = [t for t in txns if detect_category(t.description).lower() == requested_category.lower()]
                if category_txns:
                    spending_text = f"Recent {requested_category.capitalize()} Transactions: " + ", ".join([f"{t.description} (Rs. {t.amount})" for t in category_txns])
                else:
                    spending_text = f"No recent {requested_category} transactions found."
            else:
                spending_text = "No recent transactions."
                if txns:
                    spending_text = "Recent Transactions: " + ", ".join([f"{t.description} (Rs. {t.amount})" for t in txns])
            
            # C. Get Beneficiaries List (only if not category-specific query)
            beneficiaries_text = ""
            if not requested_category:
                beneficiaries = Beneficiary.query.filter_by(customer_id=user_id).all()
                if beneficiaries:
                    beneficiary_list = []
                    for i, ben in enumerate(beneficiaries, 1):
                        status = "Verified" if ben.verified else "Pending Verification"
                        beneficiary_list.append(
                            f"{i}. {ben.name} - Account: {ben.account_number}, "
                            f"Bank: {ben.bank_name}, IFSC: {ben.ifsc_code}, "
                            f"Status: {status}"
                        )
                    beneficiaries_text = "\n\nBeneficiaries:\n" + "\n".join(beneficiary_list)
            
            # D. Get Spending Categories
            spending_categories = SpendingCategory.query.filter_by(customer_id=user_id).all()
            
            if requested_category:
                # Focus on the specific category requested (case-insensitive matching)
                category_data = next((cat for cat in spending_categories if cat.category_name.lower() == requested_category.lower()), None)
                if category_data:
                    total_spent = sum(cat.spent_amount for cat in spending_categories)
                    percentage = (category_data.spent_amount / total_spent * 100) if total_spent > 0 else 0
                    budget_info = f"\nBudget Limit: Rs. {category_data.budget_limit}" if category_data.budget_limit and category_data.budget_limit > 0 else ""
                    remaining = f"\nRemaining Budget: Rs. {category_data.budget_limit - category_data.spent_amount:.2f}" if category_data.budget_limit and category_data.budget_limit > 0 else ""
                    categories_text = (
                        f"\n\n{requested_category.capitalize()} Category Details:\n"
                        f"Total Spent: Rs. {category_data.spent_amount:.2f}\n"
                        f"Percentage of Total Spending: {percentage:.1f}%{budget_info}{remaining}"
                    )
                else:
                    categories_text = f"\n\n{requested_category.capitalize()} Category: No spending tracked in this category yet."
            else:
                # Show all categories
                categories_text = "\n\nNo spending categories tracked yet."
                if spending_categories:
                    total_spent = sum(cat.spent_amount for cat in spending_categories)
                    category_list = []
                    for cat in sorted(spending_categories, key=lambda x: x.spent_amount, reverse=True):
                        percentage = (cat.spent_amount / total_spent * 100) if total_spent > 0 else 0
                        budget_info = f", Budget: Rs. {cat.budget_limit}" if cat.budget_limit and cat.budget_limit > 0 else ""
                        remaining = f", Remaining: Rs. {cat.budget_limit - cat.spent_amount}" if cat.budget_limit and cat.budget_limit > 0 else ""
                        category_list.append(
                            f"- {cat.category_name.capitalize()}: Rs. {cat.spent_amount:.2f} "
                            f"({percentage:.1f}% of total){budget_info}{remaining}"
                        )
                    categories_text = f"\n\nSpending by Category (Total: Rs. {total_spent:.2f}):\n" + "\n".join(category_list)
            
            # E. Add Spending Coach Advice if available
            coach_text = ""
            if coach_advice:
                coach_text = f"\n\nSpending Coach Analysis:\n{coach_advice}"
            
            # Combine everything into one block for the AI
            if requested_category:
                # Focused context for category-specific queries
                context_data = (
                    f"{account_info}\n\n"
                    f"FOCUS: The user is asking specifically about {requested_category} spending. "
                    f"Provide detailed, actionable advice ONLY for the {requested_category} category. "
                    f"Do not discuss other categories unless directly relevant.\n\n"
                    f"{spending_text}{categories_text}{coach_text}"
                )
            else:
                # General context for non-category queries
                context_data = f"{account_info}\n\n{spending_text}{beneficiaries_text}{categories_text}{coach_text}"

    # 2. Get AI Response
    try:
        if requested_category:
            # Enhanced prompt for category-specific queries
            enhanced_message = (
                f"User Query: {user_message}\n\n"
                f"IMPORTANT: The user is asking specifically about {requested_category} spending. "
                f"Provide focused, actionable advice ONLY for the {requested_category} category. "
                f"Analyze the {requested_category} transactions and spending data provided. "
                f"Do not discuss other categories unless the user explicitly asks about them. "
                f"Give specific tips and recommendations tailored to {requested_category} spending patterns."
            )
            if coach_advice:
                enhanced_message += f"\n\nUse the Spending Coach Analysis provided in the context to enhance your response with specific, actionable advice."
            reply = ai.general_chat(enhanced_message, context_data)
        elif is_advice_query and coach_advice:
            # Enhanced prompt for spending advice queries
            enhanced_message = (
                f"User Query: {user_message}\n\n"
                f"The user is asking for spending advice. Use the Spending Coach Analysis provided in the context "
                f"to give personalized, actionable financial advice. Reference specific transactions and spending patterns. "
                f"Provide practical tips that the user can implement immediately."
            )
            reply = ai.general_chat(enhanced_message, context_data)
        else:
            reply = ai.general_chat(user_message, context_data)
        response = jsonify({"response": reply})
        return response, 200
    except Exception as e:
        print(f"Error in chat_bot: {str(e)}")
        import traceback
        traceback.print_exc()
        response = jsonify({"error": f"Internal server error: {str(e)}"})
        return response, 500
DEMO_EMPLOYEE_EMAIL = "priya@giro.com"
DEMO_EMPLOYEE_PASSWORD = "priya@123"


def ensure_demo_data():
    """On a brand-new database (no employees yet), add one approved demo employee (a Cashier)
    so the Employee portal can be tried right away. Customers register themselves."""
    if Bank_employee.query.count() or os.getenv("GIRO_DEMO_DATA", "1") == "0":
        return
    manager = Bank_manager.query.filter_by(email=DEFAULT_MANAGER_EMAIL).first()
    db.session.add(Bank_employee(name="Priya Sharma", email=DEMO_EMPLOYEE_EMAIL,
                                 password=generate_password_hash(DEMO_EMPLOYEE_PASSWORD),
                                 designation="Cashier / Teller", status="Active", contact_number="9000000201",
                                 manager_id=manager.id if manager else 1))
    db.session.commit()
    print(f"Demo employee added: {DEMO_EMPLOYEE_EMAIL} / {DEMO_EMPLOYEE_PASSWORD}")


def prepare_database():
    """Create tables, add new columns to an old database, and make sure the default manager exists."""
    with app.app_context():
        db.create_all()
        ensure_employee_columns()
        ensure_security_columns()
        ensure_default_manager()
        ensure_demo_data()


# Runs on import too, so `flask run`, tests and `python app.py` all get an up-to-date database
prepare_database()

if __name__ == "__main__":
    # Debug mode (shows code on errors) only when FLASK_DEBUG=1 is set
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")