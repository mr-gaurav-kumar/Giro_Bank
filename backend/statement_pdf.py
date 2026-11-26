"""
GIRO Bank account statement PDF (FPDF 1.7).

Navy header with the white GIRO Bank logo, a different banking quote on every
statement, account holder + account boxes, a summary strip, and a transaction
table with running balance.
"""
import os
import random
from datetime import datetime

from fpdf import FPDF

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_SRC = os.path.join(BASE_DIR, "static", "email", "logo.png")          # white wordmark
LOGO_FLAT = os.path.join(BASE_DIR, "static", "statement", "logo_on_navy.png")

NAVY = (11, 31, 58)
NAVY_2 = (19, 41, 75)
BLUE = (10, 92, 255)
GOLD = (201, 162, 39)
CREAM = (251, 246, 234)
INK = (31, 41, 55)
MUTED = (100, 116, 139)
LINE = (226, 232, 240)
ZEBRA = (246, 249, 255)
GREEN = (4, 120, 87)
RED = (190, 18, 60)

QUOTES = [
    ("Do not save what is left after spending, but spend what is left after saving.", "Warren Buffett"),
    ("A budget is telling your money where to go instead of wondering where it went.", "Dave Ramsey"),
    ("Beware of little expenses. A small leak will sink a great ship.", "Benjamin Franklin"),
    ("An investment in knowledge pays the best interest.", "Benjamin Franklin"),
    ("The habit of saving is itself an education.", "T.T. Munger"),
    ("Money is a terrible master but an excellent servant.", "P.T. Barnum"),
    ("Financial freedom is available to those who learn about it and work for it.", "Robert Kiyosaki"),
    ("It's not how much money you make, but how much money you keep.", "Robert Kiyosaki"),
    ("Compound interest is the eighth wonder of the world.", "Attributed to Albert Einstein"),
    ("Wealth consists not in having great possessions, but in having few wants.", "Epictetus"),
    ("The best time to start saving was yesterday. The next best time is today.", "GIRO Bank"),
    ("Small deposits, made often, build big futures.", "GIRO Bank"),
    ("Trust is the currency of banking. We keep yours safe.", "GIRO Bank"),
    ("Every rupee saved is a rupee that works for you.", "GIRO Bank"),
    ("Rich people stay rich by living like they're broke.", "Naval Ravikant"),
    ("Never depend on a single income. Make investment to create a second source.", "Warren Buffett"),
    ("A penny saved is a penny earned.", "Benjamin Franklin"),
    ("Price is what you pay. Value is what you get.", "Warren Buffett"),
    ("The quickest way to double your money is to fold it in half and put it back in your pocket.", "Will Rogers"),
    ("Know what you own, and know why you own it.", "Peter Lynch"),
]

PERIOD_LABELS = {
    "last_24h": "Last 24 hours",
    "last_week": "Last 7 days",
    "last_month": "Last 30 days",
    "lifetime": "Full history",
}


def _t(text):
    """FPDF 1.7 core fonts are Latin-1 only."""
    text = str(text if text is not None else "")
    for a, b in (("₹", "Rs. "), ("–", "-"), ("—", "-"), ("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'),
                 ("•", "-"), ("…", "...")):
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1")


def _money(x):
    x = float(x or 0)
    neg = x < 0
    whole, frac = f"{abs(x):.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups) + "," + tail
    return ("-" if neg else "") + whole + "." + frac


def _logo_path():
    """FPDF 1.7 can't draw PNG transparency, so put the white logo on the navy header colour once."""
    if os.path.exists(LOGO_FLAT):
        return LOGO_FLAT
    try:
        from PIL import Image
        os.makedirs(os.path.dirname(LOGO_FLAT), exist_ok=True)
        src = Image.open(LOGO_SRC).convert("RGBA")
        bg = Image.new("RGB", src.size, NAVY)
        bg.paste(src, mask=src.split()[3])
        bg.save(LOGO_FLAT)
        return LOGO_FLAT
    except Exception as e:
        print(f"Statement logo not available: {e}")
        return None


class StatementPDF(FPDF):
    def __init__(self, footer_note):
        super().__init__("P", "mm", "A4")
        self.footer_note = footer_note
        self.set_margins(14, 14, 14)
        self.set_auto_page_break(False)
        self.alias_nb_pages()

    def footer(self):
        self.set_y(-18)
        self.set_draw_color(*GOLD)
        self.set_line_width(0.5)
        self.line(14, self.get_y(), 196, self.get_y())
        self.ln(2)
        self.set_font("Arial", "", 7)
        self.set_text_color(*MUTED)
        self.cell(140, 4, _t(self.footer_note), 0, 0, "L")
        self.cell(42, 4, _t(f"Page {self.page_no()} of {{nb}}"), 0, 1, "R")
        self.cell(182, 4, _t("GIRO Bank  |  IFSC GIRO0001  |  Support: gauravkr.pro@gmail.com  |  This is a computer-generated statement and needs no signature."), 0, 0, "L")


def build_statement(customer, account, txns_desc, time_filter="lifetime", all_txns_desc=None, to_local=None):
    """
    customer, account: model objects.
    txns_desc: transactions in the period, newest first.
    all_txns_desc: every transaction of the account, newest first (for running balance).
    Returns PDF bytes.
    """
    all_txns_desc = all_txns_desc if all_txns_desc is not None else txns_desc
    to_local = to_local or (lambda d: d)
    effect = lambda t: t.amount if (t.transaction_type or "").lower() == "credit" else -t.amount

    # Running balance after each transaction, from today's balance backwards
    bal = float(account.balance or 0)
    after = {}
    for t in all_txns_desc:
        after[t.id] = bal
        bal -= effect(t)

    period_txns = list(reversed(txns_desc))  # oldest first for the statement
    credits = sum(t.amount for t in period_txns if effect(t) > 0)
    debits = sum(t.amount for t in period_txns if effect(t) < 0)
    if period_txns:
        opening = after[period_txns[0].id] - effect(period_txns[0])
        closing = after[period_txns[-1].id]
    else:
        opening = closing = float(account.balance or 0)

    now = datetime.now()
    if period_txns and period_txns[0].timestamp:
        start = to_local(period_txns[0].timestamp)
    else:
        start = now
    period_text = f"{PERIOD_LABELS.get(time_filter, 'Full history')}  |  {start:%d %b %Y} to {now:%d %b %Y}"
    stmt_no = f"GB{now:%y%m%d}{account.id:04d}{random.randint(100, 999)}"
    quote, author = random.choice(QUOTES)

    pdf = StatementPDF("Please check this statement and report any mistake within 30 days.")
    pdf.add_page()

    # ---------- Header ----------
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, 210, 40, "F")
    pdf.set_fill_color(*NAVY_2)
    pdf.rect(120, 0, 90, 40, "F")
    logo = _logo_path()
    if logo:
        pdf.image(logo, 14, 11, 64)
    else:
        pdf.set_xy(14, 12)
        pdf.set_font("Arial", "B", 20)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(60, 10, "GIRO Bank")
    pdf.set_xy(14, 25)
    pdf.set_font("Arial", "", 7.5)
    pdf.set_text_color(170, 190, 220)
    pdf.cell(80, 5, _t("BANKING MADE SIMPLE"), 0, 0, "L")

    pdf.set_xy(120, 10)
    pdf.set_font("Arial", "B", 15)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(76, 7, "ACCOUNT STATEMENT", 0, 2, "R")
    pdf.set_font("Arial", "", 8)
    pdf.set_text_color(196, 212, 235)
    pdf.cell(76, 5, _t(period_text), 0, 2, "R")
    pdf.cell(76, 5, _t(f"Statement No. {stmt_no}"), 0, 2, "R")
    pdf.cell(76, 5, _t(f"Generated on {now:%d %b %Y, %I:%M %p}"), 0, 2, "R")

    pdf.set_fill_color(*GOLD)
    pdf.rect(0, 40, 210, 1.4, "F")

    # ---------- Quote band ----------
    pdf.set_fill_color(*CREAM)
    pdf.rect(0, 41.4, 210, 16, "F")
    pdf.set_xy(20, 44)
    pdf.set_font("Arial", "BI", 10.5)
    pdf.set_text_color(*NAVY)
    pdf.cell(170, 5.5, _t(f'"{quote}"'), 0, 2, "C")
    pdf.set_font("Arial", "", 8)
    pdf.set_text_color(*GOLD)
    pdf.cell(170, 4.5, _t(f"-  {author}"), 0, 0, "C")

    # ---------- Info boxes ----------
    top = 64
    masked = account.account_number
    boxes = [
        ("ACCOUNT HOLDER", [
            ("Name", customer.full_name),
            ("Customer ID", f"CUST{customer.id:05d}"),
            ("Email", customer.email),
            ("Mobile", customer.phone),
        ]),
        ("ACCOUNT DETAILS", [
            ("Account No.", masked),
            ("Account Type", (account.account_type or "Savings").title()),
            ("IFSC / Branch", "GIRO0001  |  Main Branch"),
            ("Currency", "INR (Indian Rupee)"),
        ]),
    ]
    for i, (title, rows) in enumerate(boxes):
        x = 14 + i * 93
        pdf.set_draw_color(*LINE)
        pdf.set_fill_color(255, 255, 255)
        pdf.set_line_width(0.3)
        pdf.rect(x, top, 89, 33, "DF")
        pdf.set_fill_color(*BLUE)
        pdf.rect(x, top, 1.4, 33, "F")
        pdf.set_xy(x + 5, top + 3)
        pdf.set_font("Arial", "B", 7.5)
        pdf.set_text_color(*BLUE)
        pdf.cell(80, 4, title, 0, 2)
        pdf.ln(1)
        for label, value in rows:
            pdf.set_x(x + 5)
            pdf.set_font("Arial", "", 8)
            pdf.set_text_color(*MUTED)
            pdf.cell(24, 5.6, _t(label), 0, 0)
            pdf.set_font("Arial", "B", 8.5)
            pdf.set_text_color(*INK)
            value = _t(value)
            while pdf.get_string_width(value) > 56 and len(value) > 4:
                value = value[:-4] + "..."
            pdf.cell(56, 5.6, value, 0, 1)

    # ---------- Summary strip ----------
    top = 103
    tiles = [
        ("OPENING BALANCE", opening, NAVY),
        ("TOTAL CREDITS", credits, GREEN),
        ("TOTAL DEBITS", debits, RED),
        ("CLOSING BALANCE", closing, BLUE),
    ]
    w = 44
    for i, (label, value, colour) in enumerate(tiles):
        x = 14 + i * (w + 2.67)
        pdf.set_fill_color(*ZEBRA)
        pdf.rect(x, top, w, 18, "F")
        pdf.set_fill_color(*colour)
        pdf.rect(x, top + 16.8, w, 1.2, "F")
        pdf.set_xy(x + 4, top + 3)
        pdf.set_font("Arial", "B", 6.8)
        pdf.set_text_color(*MUTED)
        pdf.cell(w - 8, 4, label, 0, 2)
        pdf.set_font("Arial", "B", 11)
        pdf.set_text_color(*colour)
        pdf.cell(w - 8, 7, _t(f"Rs. {_money(value)}"), 0, 0)
    pdf.set_xy(14, top + 20)
    pdf.set_font("Arial", "", 7.5)
    pdf.set_text_color(*MUTED)
    pdf.cell(182, 5, _t(f"{len(period_txns)} transactions in this statement  |  "
                         f"{sum(1 for t in period_txns if effect(t) > 0)} credits, "
                         f"{sum(1 for t in period_txns if effect(t) < 0)} debits"), 0, 1, "L")

    # ---------- Table ----------
    cols = [("DATE", 24, "L"), ("DESCRIPTION", 76, "L"), ("DEBIT (Rs.)", 26, "R"), ("CREDIT (Rs.)", 26, "R"), ("BALANCE (Rs.)", 30, "R")]

    def table_header(y):
        pdf.set_xy(14, y)
        pdf.set_fill_color(*NAVY)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Arial", "B", 7.5)
        for name, width, align in cols:
            pdf.cell(width, 8, "  " + name if align == "L" else name + "  ", 0, 0, align, True)
        pdf.ln(8)

    def continuation_header():
        pdf.add_page()
        pdf.set_fill_color(*NAVY)
        pdf.rect(0, 0, 210, 16, "F")
        if logo:
            pdf.image(logo, 14, 4.5, 37)
        pdf.set_xy(110, 4)
        pdf.set_font("Arial", "B", 9)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(86, 4, _t(f"Account Statement  |  {masked}"), 0, 2, "R")
        pdf.set_font("Arial", "", 7)
        pdf.set_text_color(196, 212, 235)
        pdf.cell(86, 4, _t(f"Statement No. {stmt_no}  (continued)"), 0, 0, "R")
        pdf.set_fill_color(*GOLD)
        pdf.rect(0, 16, 210, 1, "F")
        table_header(24)

    table_header(130)
    row_h = 9
    if not period_txns:
        pdf.set_font("Arial", "I", 9)
        pdf.set_text_color(*MUTED)
        pdf.cell(182, 14, "No transactions in this period.", "B", 1, "C")
    for idx, t in enumerate(period_txns):
        if pdf.get_y() + row_h > 272:
            continuation_header()
        y = pdf.get_y()
        if idx % 2:
            pdf.set_fill_color(*ZEBRA)
            pdf.rect(14, y, 182, row_h, "F")
        desc = _t(t.description or "-")
        title, _, rest = desc.partition(" - ")
        ts = to_local(t.timestamp) if t.timestamp else None
        # Date
        pdf.set_xy(14, y + 1.2)
        pdf.set_font("Arial", "B", 7.8)
        pdf.set_text_color(*INK)
        pdf.cell(24, 3.6, "  " + (f"{ts:%d %b %Y}" if ts else "-"), 0, 2)
        pdf.set_font("Arial", "", 6.6)
        pdf.set_text_color(*MUTED)
        pdf.cell(24, 3.4, "  " + (f"{ts:%I:%M %p}" if ts else ""), 0, 0)
        # Description: title + detail line
        pdf.set_xy(38, y + 1.2)
        pdf.set_font("Arial", "B", 7.8)
        pdf.set_text_color(*INK)
        while pdf.get_string_width(title) > 73 and len(title) > 4:
            title = title[:-4] + "..."
        pdf.cell(76, 3.6, title, 0, 2)
        pdf.set_font("Arial", "", 6.6)
        pdf.set_text_color(*MUTED)
        detail = rest or f"Ref {str(t.transaction_uuid or t.id)[:8].upper()}"
        while pdf.get_string_width(detail) > 73 and len(detail) > 4:
            detail = detail[:-4] + "..."
        pdf.cell(76, 3.4, detail, 0, 0)
        # Amounts
        pdf.set_xy(114, y)
        is_credit = effect(t) > 0
        pdf.set_font("Arial", "B", 8)
        pdf.set_text_color(*RED)
        pdf.cell(26, row_h, ("" if is_credit else _money(t.amount)) + "  ", 0, 0, "R")
        pdf.set_text_color(*GREEN)
        pdf.cell(26, row_h, (_money(t.amount) if is_credit else "") + "  ", 0, 0, "R")
        pdf.set_text_color(*NAVY)
        pdf.cell(30, row_h, _money(after.get(t.id, 0)) + "  ", 0, 0, "R")
        pdf.set_draw_color(*LINE)
        pdf.set_line_width(0.2)
        pdf.line(14, y + row_h, 196, y + row_h)
        pdf.set_xy(14, y + row_h)

    # ---------- Closing block ----------
    if pdf.get_y() + 30 > 272:
        continuation_header()
    y = pdf.get_y() + 6
    pdf.set_fill_color(*NAVY)
    pdf.rect(114, y, 82, 11, "F")
    pdf.set_xy(117, y)
    pdf.set_font("Arial", "B", 8)
    pdf.set_text_color(196, 212, 235)
    pdf.cell(36, 11, "CLOSING BALANCE", 0, 0, "L")
    pdf.set_font("Arial", "B", 11)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(40, 11, _t(f"Rs. {_money(closing)}"), 0, 0, "R")
    pdf.set_xy(14, y)
    pdf.set_font("Arial", "", 7.5)
    pdf.set_text_color(*MUTED)
    pdf.multi_cell(94, 4, _t("Thank you for banking with GIRO Bank. Keep your OTP, PIN and transaction "
                             "password private. GIRO Bank will never ask for them on call, SMS or email."))
    pdf.set_xy(14, y + 18)
    pdf.set_font("Arial", "B", 7.5)
    pdf.set_text_color(*GOLD)
    pdf.cell(182, 5, "* * *   END OF STATEMENT   * * *", 0, 0, "C")

    return pdf.output(dest="S").encode("latin-1")
