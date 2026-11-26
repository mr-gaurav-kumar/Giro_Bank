"""
Personalised Spending Coach (works without the language model).

Looks at a customer's real transactions and budgets and gives specific, numbered
suggestions with rupee amounts: where the money goes, what to cut, what looks
unusual, how long the balance will last and how much to save.
"""
import re
from collections import defaultdict
from datetime import datetime, timedelta
from statistics import median

# Category -> keywords found in transaction descriptions
CATEGORIES = [
    ("Food & Dining", ["swiggy", "zomato", "restaurant", "dine", "cafe", "pizza", "kfc", "burger",
                       "mcdonald", "domino", "starbucks", "food", "biryani", "eatsure"]),
    ("Groceries", ["bigbasket", "blinkit", "zepto", "instamart", "dmart", "grocery", "grofers", "jiomart", "kirana"]),
    ("Travel", ["uber", "ola", "rapido", "fuel", "petrol", "diesel", "metro", "irctc", "rail", "flight",
                "indigo", "air india", "redbus", "fastag", "cab", "taxi", "toll"]),
    ("Shopping", ["amazon", "flipkart", "myntra", "ajio", "meesho", "nykaa", "mall", "store", "shopping",
                  "electronics", "croma", "reliance digital"]),
    ("Bills & Recharges", ["bill payment", "electricity", "water", "gas", "recharge", "broadband", "dth",
                           "postpaid", "prepaid", "wifi", "internet"]),
    ("Subscriptions & Fun", ["netflix", "spotify", "prime", "hotstar", "bookmyshow", "movie", "youtube",
                             "zee5", "sonyliv", "gaming", "pvr", "inox"]),
    ("Health", ["pharmacy", "apollo", "medplus", "hospital", "clinic", "medicine", "1mg", "pharmeasy", "doctor"]),
    ("Rent & EMI", ["rent", "emi", "loan", "housing"]),
    ("Transfers", ["transfer to", "upi to", "neft", "imps", "rtgs"]),
]
# Spending you can usually reduce, with a sensible monthly share of income (or of spend)
FLEXIBLE = {
    "Food & Dining": 0.10, "Shopping": 0.10, "Subscriptions & Fun": 0.05, "Travel": 0.10,
}
SUBSCRIPTION_WORDS = ["netflix", "spotify", "prime", "hotstar", "youtube", "zee5", "sonyliv", "subscription"]
FOCUS_WORDS = {
    "Food & Dining": ["food", "dining", "eat", "swiggy", "zomato", "restaurant", "meal"],
    "Groceries": ["grocer", "kirana", "blinkit", "zepto"],
    "Travel": ["travel", "transport", "uber", "ola", "cab", "fuel", "petrol", "commute", "trip"],
    "Shopping": ["shop", "amazon", "flipkart", "myntra", "buy", "purchase"],
    "Bills & Recharges": ["bill", "recharge", "electricity", "utility"],
    "Subscriptions & Fun": ["subscription", "netflix", "movie", "entertainment", "ott"],
}
CUT_TIPS = {
    "Food & Dining": [
        "Cook at home 3 days a week and keep ordering for weekends.",
        "Order with friends to share the delivery and platform fees, and use the app's membership only if you order 8+ times a month.",
    ],
    "Travel": [
        "Use metro, bus or shared rides for daily office trips and keep cabs for late nights.",
        "Book train and flight tickets 2-3 weeks early; last-minute fares cost 30-50% more.",
    ],
    "Shopping": [
        "Keep a 48-hour rule: add to cart, buy only if you still want it after 2 days.",
        "Unsubscribe from sale emails and shop from a list once a month.",
    ],
    "Subscriptions & Fun": [
        "Keep one OTT app at a time and rotate monthly instead of paying for all.",
        "Pick one paid outing a week and look for free events for the rest.",
    ],
    "Groceries": [
        "Plan the week's meals and buy in one trip; quick-commerce apps cost more per item.",
    ],
    "Bills & Recharges": [
        "Switch to a yearly mobile/broadband plan; it is usually 15-20% cheaper than monthly.",
        "Set bill reminders so you never pay late fees.",
    ],
}


def rs(x):
    """Indian style rupee format: Rs. 1,25,000"""
    x = round(float(x))
    s = str(abs(x))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
        s = head + "," + tail
    return ("-" if x < 0 else "") + "Rs. " + s


def categorize(desc):
    d = (desc or "").lower()
    for name, words in CATEGORIES:
        if any(w in d for w in words):
            return name
    return "Others"


def detect_focus(question):
    q = (question or "").lower()
    for cat, words in FOCUS_WORDS.items():
        if any(w in q for w in words):
            return cat
    return None


def _merchant(desc):
    d = re.sub(r"[#(].*$", "", desc or "").strip()
    d = re.sub(r"\b(order|payment|ride|to office|bill payment:?)\b", "", d, flags=re.I).strip(" -:")
    return (d.split(" - ")[0] or desc or "Payment").strip()[:40]


def build_report(profile, question=""):
    """
    profile = {
      "name": str, "balance": float,
      "txns": [{"type": "debit"|"credit", "amount": float, "desc": str, "ts": datetime|None}],
      "budgets": {category_name_lowercase: limit}
    }
    """
    name = (profile.get("name") or "there").split()[0]
    balance = float(profile.get("balance") or 0)
    txns = profile.get("txns") or []
    now = datetime.utcnow()
    focus = detect_focus(question)

    debits = [t for t in txns if (t.get("type") or "").lower() == "debit" and t.get("amount", 0) > 0]
    credits = [t for t in txns if (t.get("type") or "").lower() == "credit"
               and "initial account funding" not in (t.get("desc") or "").lower()]

    if not debits:
        return (
            f"Hi {name}! I don't see any spending in your account yet, so here is a plan to start right:\n\n"
            "💡 Suggestions\n"
            f"1. Your balance is {rs(balance)}. Keep {rs(balance * 0.2)} (20%) aside as savings before you start spending.\n"
            "2. Follow the 50-30-20 rule: 50% needs (rent, bills, groceries), 30% wants (food out, shopping, fun), 20% savings.\n"
            "3. Set a monthly budget for food and shopping in GIRO Bank so I can warn you when you get close.\n\n"
            "Make a few payments and ask me again, and I'll analyse your real spending."
        )

    # Window: last 30 days if there is enough data, otherwise everything
    recent = [t for t in debits if t.get("ts") and t["ts"] >= now - timedelta(days=30)]
    window = recent if len(recent) >= 3 else debits
    dated = [t["ts"] for t in window if t.get("ts")]
    if window is recent:
        days = 30
    else:
        days = max(7, (now - min(dated)).days + 1) if dated else 30
    total = sum(t["amount"] for t in window)
    monthly = total / days * 30
    income = sum(t["amount"] for t in credits if t.get("ts") is None or t["ts"] >= now - timedelta(days=30))

    by_cat = defaultdict(lambda: {"total": 0.0, "count": 0, "items": []})
    for t in window:
        c = categorize(t.get("desc"))
        by_cat[c]["total"] += t["amount"]
        by_cat[c]["count"] += 1
        by_cat[c]["items"].append(t)
    ranked = sorted(by_cat.items(), key=lambda kv: kv[1]["total"], reverse=True)

    # ---------- Snapshot ----------
    period = "last 30 days" if window is recent else "your transactions so far"
    out = [f"Hi {name}! Here's your personal spending check ({period}).", "", "📊 Snapshot"]
    out.append(f"• You spent {rs(total)} in {len(window)} payments" +
               (f", against {rs(income)} coming in." if income else "."))
    out.append("• Biggest areas: " + ", ".join(
        f"{c} {rs(v['total'])} ({v['total'] / total * 100:.0f}%)" for c, v in ranked[:3]) + ".")
    daily = total / days
    if daily > 0:
        runway = balance / daily
        out.append(f"• At this pace ({rs(daily)}/day) your balance of {rs(balance)} lasts about "
                   f"{int(runway)} days." if runway < 365 else
                   f"• At this pace ({rs(daily)}/day) your balance of {rs(balance)} is very comfortable.")

    # ---------- Suggestions ----------
    tips = []
    base = income if income else monthly
    base_word = "income" if income else "spending"

    # Focus category (user asked about food / travel / shopping ...)
    if focus:
        f = by_cat.get(focus)
        if not f:
            tips.append(f"You have no {focus.lower()} payments in this period. Nice! Keep it that way, "
                        f"and if you start, cap it at {rs(base * FLEXIBLE.get(focus, 0.1))} a month.")
        else:
            avg = f["total"] / f["count"]
            per_month = f["total"] / days * 30
            cut = per_month * 0.3
            merchants = defaultdict(lambda: [0.0, 0])
            for t in f["items"]:
                m = merchants[_merchant(t["desc"])]
                m[0] += t["amount"]
                m[1] += 1
            top = sorted(merchants.items(), key=lambda kv: kv[1][0], reverse=True)[:3]
            tips.append(f"{focus}: {f['count']} payments, {rs(f['total'])} total, about {rs(avg)} each "
                        f"({f['total'] / total * 100:.0f}% of your spending). Most went to " +
                        ", ".join(f"{m} {rs(v[0])} ({v[1]}x)" for m, v in top) + ".")
            tips.append(f"Cutting {focus.lower()} by 30% saves about {rs(cut)} a month, "
                        f"or {rs(cut * 12)} in a year.")
            for tip in CUT_TIPS.get(focus, [])[:2]:
                tips.append(tip)

    # Possible double charge
    seen = {}
    for t in sorted(window, key=lambda t: t.get("ts") or now):
        key = (_merchant(t["desc"]).lower()[:12], round(t["amount"], 2))
        prev = seen.get(key)
        if prev and (not t.get("ts") or not prev.get("ts") or abs((t["ts"] - prev["ts"]).days) <= 2):
            tips.append(f"⚠ {_merchant(t['desc'])} charged {rs(t['amount'])} twice close together. "
                        "If it wasn't you, raise it under Disputes and we'll check for a refund.")
            break
        seen[key] = t

    # Flexible categories above a healthy share
    for c, v in ranked:
        if focus and c == focus:
            continue
        if c in FLEXIBLE:
            share = (v["total"] / days * 30) / base if base else 0
            if share > FLEXIBLE[c]:
                per_month = v["total"] / days * 30
                target = base * FLEXIBLE[c]
                tips.append(f"{c} is {share * 100:.0f}% of your monthly {base_word} "
                            f"(healthy is under {FLEXIBLE[c] * 100:.0f}%). Bring it from {rs(per_month)} to "
                            f"{rs(target)} and you save {rs(per_month - target)} a month. "
                            + CUT_TIPS.get(c, [""])[0])
                break

    # Many small payments
    small = [t for t in window if t["amount"] <= 500]
    if len(small) >= 4:
        s_total = sum(t["amount"] for t in small)
        tips.append(f"{len(small)} small payments under Rs. 500 add up to {rs(s_total)}. "
                    "Small spends feel harmless but add up; try a weekly limit for them.")

    # Unusually large payment
    amounts = [t["amount"] for t in window]
    if len(amounts) >= 3:
        med = median(amounts)
        big = max(window, key=lambda t: t["amount"])
        if big["amount"] >= 3 * med and big["amount"] >= 1000 and categorize(big["desc"]) != "Rent & EMI":
            tips.append(f"Your largest payment was {_merchant(big['desc'])} for {rs(big['amount'])}, "
                        f"{big['amount'] / med:.0f}x your usual payment. For big buys, save up for them in advance "
                        "instead of taking it from your monthly money.")

    # Subscriptions
    subs = [t for t in window if any(w in (t.get("desc") or "").lower() for w in SUBSCRIPTION_WORDS)]
    if subs:
        tips.append(f"You pay for {len({_merchant(t['desc']) for t in subs})} subscription(s) "
                    f"({rs(sum(t['amount'] for t in subs))}). Cancel the ones you didn't use this month.")

    # Budgets
    budgets = {k.lower(): v for k, v in (profile.get("budgets") or {}).items() if v}
    for c, v in ranked:
        for bname, limit in budgets.items():
            if bname and bname in c.lower() and limit > 0:
                used = v["total"] / limit
                if used >= 0.8:
                    tips.append(f"You've used {used * 100:.0f}% of your {c} budget ({rs(v['total'])} of {rs(limit)}). "
                                "Slow down here till the month ends.")

    # Savings
    if income:
        saved = income - total
        rate = saved / income
        if rate < 0.18:
            need = income * 0.2 - max(saved, 0)
            tips.append(f"You're saving {max(rate, 0) * 100:.0f}% of your income. Aim for 20%: "
                        f"that means spending {rs(need)} less, or setting up an auto-transfer on salary day.")
        else:
            tips.append(f"Great, you're saving {rate * 100:.0f}% of your income. Put {rs(saved * 0.5)} "
                        "into an FD or SIP so it grows instead of sitting idle.")
    emergency = monthly * 3
    if balance < emergency:
        gap = emergency - balance
        per_month = max(500, round((income * 0.1 if income else monthly * 0.1), -2))
        months = max(1, round(gap / per_month))
        tips.append(f"Build an emergency fund of 3 months' spending ({rs(round(emergency, -3))}). You have {rs(balance)} now. "
                    f"Saving {rs(per_month)} a month in a separate FD gets you there in about {months} months.")

    if not tips:
        tips.append("Your spending looks balanced. Keep it up and move any money left at month-end to savings.")

    out += ["", "💡 Suggestions for you"]
    out += [f"{i}. {t}" for i, t in enumerate(tips[:7], 1)]

    # ---------- Plan ----------
    if focus and focus in by_cat:
        target_cat, target_val = focus, by_cat[focus]
    else:
        target_cat, target_val = next(((c, v) for c, v in ranked if c in FLEXIBLE), ranked[0])
    now_month = target_val["total"] / days * 30
    cap = round(now_month * 0.8, -2)
    healthy = round(base * FLEXIBLE.get(target_cat, 1), -2) if base else 0
    step = (f"1. Cap {target_cat} at {rs(cap)} this month (now {rs(now_month)}), "
            f"then keep lowering it towards {rs(healthy)}." if healthy and healthy < cap else
            f"1. Cap {target_cat} at {rs(cap)} this month (20% less than now).")
    save_amt = max(round((income or monthly) * 0.1, -2), 500)
    out += ["", "✅ Your plan for this month",
            step,
            f"2. Move {rs(save_amt)} to savings on day 1, before spending.",
            "3. Ask me again next week and I'll check your progress."]
    return "\n".join(out)
