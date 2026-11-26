"""
Built-in recharge plans for Mobile (prepaid) and DTH operators in India.

These are representative demo plans (prices and benefits modelled on common
2025 plans), so the Payments page can show plans without a paid plans API.
"""

MOBILE_OPERATORS = ["Jio", "Airtel", "Vi (Vodafone Idea)", "BSNL", "MTNL"]
DTH_OPERATORS = ["Tata Play", "Airtel Digital TV", "Dish TV", "d2h", "Sun Direct"]


def _p(price, validity, data, calls="Unlimited calls", sms="100 SMS/day", extra=""):
    return {"price": price, "validity": validity, "data": data, "calls": calls, "sms": sms, "extra": extra}


# Private operators (Jio / Airtel / Vi) share a similar plan ladder; prices differ slightly.
_PRIVATE = {
    "Jio": {
        "Popular": [
            _p(299, "28 days", "1.5 GB/day", extra="JioTV + JioCloud"),
            _p(349, "28 days", "2 GB/day", extra="Unlimited 5G + JioHotstar mobile 90 days"),
            _p(749, "72 days", "2 GB/day", extra="Unlimited 5G"),
            _p(899, "90 days", "2 GB/day + 20 GB", extra="Unlimited 5G"),
        ],
        "Unlimited": [
            _p(199, "18 days", "1.5 GB/day"),
            _p(239, "22 days", "1.5 GB/day"),
            _p(399, "28 days", "2.5 GB/day", extra="Unlimited 5G"),
            _p(449, "28 days", "3 GB/day", extra="Unlimited 5G"),
            _p(629, "56 days", "2 GB/day", extra="Unlimited 5G"),
            _p(859, "84 days", "2 GB/day", extra="Unlimited 5G"),
        ],
        "Data packs": [
            _p(19, "1 day", "1 GB", calls="No calls", sms="No SMS", extra="Needs an active plan"),
            _p(29, "2 days", "2 GB", calls="No calls", sms="No SMS", extra="Needs an active plan"),
            _p(69, "7 days", "6 GB", calls="No calls", sms="No SMS", extra="Needs an active plan"),
            _p(139, "7 days", "12 GB", calls="No calls", sms="No SMS", extra="Needs an active plan"),
        ],
        "Talktime": [
            _p(10, "No expiry", "-", calls="₹7.47 talktime", sms="-"),
            _p(50, "No expiry", "-", calls="₹39.37 talktime", sms="-"),
            _p(100, "No expiry", "-", calls="₹81.75 talktime", sms="-"),
        ],
        "Annual": [
            _p(1899, "336 days", "24 GB total", sms="3600 SMS", extra="For light data users"),
            _p(3599, "365 days", "2.5 GB/day", extra="Unlimited 5G"),
        ],
    },
    "Airtel": {
        "Popular": [
            _p(299, "28 days", "1 GB/day", extra="Spam alerts + Xstream Play"),
            _p(349, "28 days", "1.5 GB/day", extra="Unlimited 5G + Apollo 24|7"),
            _p(838, "56 days", "3 GB/day", extra="Unlimited 5G + Amazon Prime"),
            _p(979, "84 days", "2 GB/day", extra="Unlimited 5G + Xstream Play"),
        ],
        "Unlimited": [
            _p(199, "28 days", "2 GB total", sms="300 SMS"),
            _p(379, "1 month", "2 GB/day", extra="Unlimited 5G"),
            _p(409, "28 days", "2.5 GB/day", extra="Unlimited 5G"),
            _p(449, "28 days", "3 GB/day", extra="Unlimited 5G"),
            _p(649, "56 days", "2 GB/day", extra="Unlimited 5G"),
            _p(859, "84 days", "1.5 GB/day", extra="Unlimited 5G"),
        ],
        "Data packs": [
            _p(22, "1 day", "1 GB", calls="No calls", sms="No SMS", extra="Needs an active plan"),
            _p(33, "1 day", "2 GB", calls="No calls", sms="No SMS", extra="Needs an active plan"),
            _p(77, "7 days", "5 GB", calls="No calls", sms="No SMS", extra="Needs an active plan"),
            _p(161, "30 days", "12 GB", calls="No calls", sms="No SMS", extra="Needs an active plan"),
        ],
        "Talktime": [
            _p(10, "No expiry", "-", calls="₹7.47 talktime", sms="-"),
            _p(100, "No expiry", "-", calls="₹81.75 talktime", sms="-"),
            _p(500, "No expiry", "-", calls="₹423.73 talktime", sms="-"),
        ],
        "Annual": [
            _p(1849, "365 days", "-", sms="3600 SMS", extra="Calls-only annual plan"),
            _p(3599, "365 days", "2 GB/day", extra="Unlimited 5G"),
        ],
    },
    "Vi (Vodafone Idea)": {
        "Popular": [
            _p(299, "28 days", "1 GB/day", extra="Binge All Night"),
            _p(349, "28 days", "1.5 GB/day", extra="Weekend data rollover"),
            _p(859, "84 days", "1.5 GB/day", extra="Binge All Night"),
            _p(979, "84 days", "2 GB/day", extra="Binge All Night + data delights"),
        ],
        "Unlimited": [
            _p(199, "28 days", "2 GB total", sms="300 SMS"),
            _p(379, "1 month", "2 GB/day", extra="Binge All Night"),
            _p(409, "28 days", "3.5 GB/day", extra="Binge All Night"),
            _p(579, "56 days", "1.5 GB/day"),
            _p(649, "56 days", "2 GB/day"),
        ],
        "Data packs": [
            _p(22, "1 day", "1 GB", calls="No calls", sms="No SMS", extra="Needs an active plan"),
            _p(48, "3 days", "6 GB", calls="No calls", sms="No SMS", extra="Needs an active plan"),
            _p(98, "21 days", "9 GB", calls="No calls", sms="No SMS", extra="Needs an active plan"),
        ],
        "Talktime": [
            _p(10, "No expiry", "-", calls="₹7.47 talktime", sms="-"),
            _p(100, "No expiry", "-", calls="₹81.75 talktime", sms="-"),
        ],
        "Annual": [
            _p(1849, "365 days", "-", sms="3600 SMS", extra="Calls-only annual plan"),
            _p(3499, "365 days", "1.5 GB/day", extra="Binge All Night"),
        ],
    },
}

_BSNL = {
    "Popular": [
        _p(107, "35 days", "3 GB total", calls="200 minutes", sms="-"),
        _p(199, "30 days", "2 GB/day"),
        _p(397, "150 days", "2 GB/day for 30 days", extra="Long validity"),
        _p(797, "300 days", "2 GB/day for 60 days", extra="Long validity"),
    ],
    "Unlimited": [
        _p(153, "26 days", "1 GB/day"),
        _p(229, "30 days", "2 GB/day"),
        _p(485, "82 days", "1.5 GB/day"),
        _p(599, "84 days", "3 GB/day"),
    ],
    "Data packs": [
        _p(16, "1 day", "2 GB", calls="No calls", sms="No SMS"),
        _p(94, "30 days", "3 GB", calls="No calls", sms="No SMS"),
        _p(198, "40 days", "2 GB/day", calls="No calls", sms="No SMS"),
    ],
    "Talktime": [
        _p(10, "No expiry", "-", calls="₹7.47 talktime", sms="-"),
        _p(110, "No expiry", "-", calls="₹110 talktime", sms="-"),
    ],
    "Annual": [
        _p(1198, "365 days", "3 GB/month", calls="300 minutes/month", sms="30 SMS/month"),
        _p(1999, "365 days", "600 GB total"),
    ],
}

_DTH = {
    "Tata Play": {
        "Popular packs": [
            _p(220, "1 month", "", calls="Hindi Basic: 180+ channels", sms="", extra="Includes NCF"),
            _p(299, "1 month", "", calls="Hindi Smart: 210+ channels", sms="", extra="Includes 5 HD"),
            _p(399, "1 month", "", calls="Family HD: 240+ channels", sms="", extra="Includes 25 HD"),
            _p(499, "1 month", "", calls="Sports + Movies: 260+ channels", sms="", extra="Star Sports, Sony Ten"),
        ],
        "Regional": [
            _p(249, "1 month", "", calls="Tamil Value: 170+ channels", sms=""),
            _p(259, "1 month", "", calls="Telugu Value: 170+ channels", sms=""),
            _p(239, "1 month", "", calls="Kannada Value: 160+ channels", sms=""),
            _p(245, "1 month", "", calls="Bangla Value: 165+ channels", sms=""),
        ],
        "Long term": [
            _p(1299, "6 months", "", calls="Hindi Smart (6 months)", sms="", extra="Save 15 days"),
            _p(2499, "12 months", "", calls="Hindi Smart (12 months)", sms="", extra="Save 1 month"),
        ],
    },
    "Airtel Digital TV": {
        "Popular packs": [
            _p(210, "1 month", "", calls="Value Lite: 170+ channels", sms="", extra="Includes NCF"),
            _p(290, "1 month", "", calls="Hindi Value: 220+ channels", sms=""),
            _p(375, "1 month", "", calls="Family HD: 240+ channels", sms="", extra="Includes 20 HD"),
            _p(470, "1 month", "", calls="Mega Sports + Movies: 260+ channels", sms=""),
        ],
        "Regional": [
            _p(250, "1 month", "", calls="Tamil Value: 170+ channels", sms=""),
            _p(255, "1 month", "", calls="Telugu Value: 170+ channels", sms=""),
            _p(240, "1 month", "", calls="Kannada Value: 160+ channels", sms=""),
        ],
        "Long term": [
            _p(1620, "6 months", "", calls="Hindi Value (6 months)", sms="", extra="1 week free"),
            _p(3100, "12 months", "", calls="Hindi Value (12 months)", sms="", extra="1 month free"),
        ],
    },
    "Dish TV": {
        "Popular packs": [
            _p(199, "1 month", "", calls="Super Family: 170+ channels", sms=""),
            _p(270, "1 month", "", calls="Hindi Value: 210+ channels", sms=""),
            _p(360, "1 month", "", calls="Titanium HD: 230+ channels", sms="", extra="Includes 20 HD"),
            _p(450, "1 month", "", calls="Sports Max: 250+ channels", sms=""),
        ],
        "Regional": [
            _p(235, "1 month", "", calls="South Value: 170+ channels", sms=""),
            _p(230, "1 month", "", calls="Bangla Super: 160+ channels", sms=""),
        ],
        "Long term": [
            _p(1500, "6 months", "", calls="Hindi Value (6 months)", sms="", extra="Save 1 week"),
            _p(2900, "12 months", "", calls="Hindi Value (12 months)", sms="", extra="1 month free"),
        ],
    },
    "d2h": {
        "Popular packs": [
            _p(199, "1 month", "", calls="Gold Plus: 170+ channels", sms=""),
            _p(265, "1 month", "", calls="Diamond: 200+ channels", sms=""),
            _p(355, "1 month", "", calls="Platinum HD: 230+ channels", sms="", extra="Includes 20 HD"),
        ],
        "Regional": [
            _p(230, "1 month", "", calls="Tamil Silver: 160+ channels", sms=""),
            _p(235, "1 month", "", calls="Telugu Silver: 160+ channels", sms=""),
        ],
        "Long term": [
            _p(1450, "6 months", "", calls="Diamond (6 months)", sms=""),
            _p(2800, "12 months", "", calls="Diamond (12 months)", sms="", extra="1 month free"),
        ],
    },
    "Sun Direct": {
        "Popular packs": [
            _p(180, "1 month", "", calls="Tamil Basic: 150+ channels", sms=""),
            _p(240, "1 month", "", calls="Value Pack: 190+ channels", sms=""),
            _p(330, "1 month", "", calls="Sun HD Family: 210+ channels", sms="", extra="Includes 15 HD"),
        ],
        "Regional": [
            _p(220, "1 month", "", calls="Telugu Value: 170+ channels", sms=""),
            _p(210, "1 month", "", calls="Kannada Value: 160+ channels", sms=""),
            _p(225, "1 month", "", calls="Malayalam Value: 160+ channels", sms=""),
        ],
        "Long term": [
            _p(1300, "6 months", "", calls="Value Pack (6 months)", sms=""),
            _p(2500, "12 months", "", calls="Value Pack (12 months)", sms="", extra="1 month free"),
        ],
    },
}


def get_plans(recharge_type, operator):
    """Return {category: [plans]} for an operator, or {} if unknown."""
    if (recharge_type or "").lower() == "dth":
        plans = _DTH.get(operator, {})
    elif operator in _PRIVATE:
        plans = _PRIVATE[operator]
    elif operator in ("BSNL", "MTNL"):
        plans = _BSNL
    else:
        plans = {}
    out = {}
    for cat, items in plans.items():
        out[cat] = []
        for i, p in enumerate(items):
            plan = dict(p)
            plan["id"] = f"{cat[:3].upper()}{i + 1}-{p['price']}"
            plan["title"] = plan["calls"] if (recharge_type or "").lower() == "dth" else f"₹{p['price']} · {p['validity']}"
            out[cat].append(plan)
    return out
