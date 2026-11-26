import os
import re
import shutil
import pytesseract
from PIL import Image, ImageOps
from pdf2image import convert_from_path
try:
    from llama_cpp import Llama  # optional: only needed for the 4 GB local language model
except ImportError:
    Llama = None
import json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# --- CONFIGURATION ---
MODEL_PATH = "models/mistral-7b-instruct-v0.2.Q4_K_M.gguf"

# Tesseract (used to read text from Aadhaar / PAN) is a separate program.
# On Windows it is usually installed here; set TESSERACT_CMD to override.
_TESSERACT_CANDIDATES = [
    os.environ.get("TESSERACT_CMD", ""),
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]


def _find_tesseract():
    if shutil.which("tesseract"):
        return shutil.which("tesseract")
    for path in _TESSERACT_CANDIDATES:
        if path and os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            return path
    return None


class AIEngine:
    def __init__(self):
        print("--- INITIALIZING AI ENGINE ---")
        self.llm = None
        self.last_kyc_status = None
        if Llama is not None and os.path.exists(MODEL_PATH):
            try:
                self.llm = Llama(model_path=MODEL_PATH, n_gpu_layers=0, n_ctx=2048, verbose=True)
            except Exception as e:
                print(f"Could not load the AI model ({e}). Using the built-in rule-based assistant.")
        else:
            print(f"AI model not found at {MODEL_PATH}. Using the built-in rule-based assistant.")
        self.tesseract = _find_tesseract()
        print(f"OCR (Tesseract): {'found at ' + self.tesseract if self.tesseract else 'not installed'}")

    @property
    def mode(self):
        return "llm" if self.llm else "rules"

    def _query(self, system, user):
        prompt = f"<s>[INST] {system} \n\n Data: {user} [/INST]"
        return self.llm(prompt, max_tokens=512)['choices'][0]['text'].strip()

    # ------------------------------------------------------------------ helpers
    def _ocr(self, path):
        """Read text from an image or PDF. Returns (text, error)."""
        if not self.tesseract:
            return "", "OCR not installed"
        try:
            if path.lower().endswith('.pdf'):
                images = convert_from_path(path, first_page=1, last_page=2)
            else:
                images = [Image.open(path)]
            text = ""
            for im in images:
                g = ImageOps.grayscale(im)
                if g.width < 1000:  # small scans read much better when enlarged
                    scale = max(2, 1000 // max(g.width, 1))
                    g = g.resize((g.width * scale, g.height * scale))
                g = ImageOps.autocontrast(g)
                text += pytesseract.image_to_string(g, config="--psm 6") + "\n"
            return text, None
        except Exception as e:
            return "", str(e)[:120]

    @staticmethod
    def _image_info(path):
        if path.lower().endswith('.pdf'):
            return None
        try:
            with Image.open(path) as im:
                return im.size
        except Exception:
            return None

    # ==============================================================================
    # FEATURE 1: ROBUST KYC CHECKER (Checks 4 Files)
    # ==============================================================================
    def analyze_kyc(self, files_dict, customer_name=None):
        """
        Expects dict: {'Aadhaar': path, 'PAN': path, 'Photo': path, 'Signature': path}
        """
        if not self.llm:
            return self._analyze_kyc_rules(files_dict, customer_name)

        report = ""
        # 1. Loop through all 4 files
        for name, path in files_dict.items():
            if not path or not os.path.exists(path):
                report += f"- {name}: MISSING or File Not Found\n"
                continue

            # For Photo/Signature, just confirm they exist (OCR useless here)
            if name in ["Photo", "Signature"]:
                report += f"- {name}: Present (Verified)\n"
            else:
                # For Aadhaar/PAN, extract text
                try:
                    text = ""
                    if path.lower().endswith('.pdf'):
                        pages = convert_from_path(path)
                        for page in pages: text += pytesseract.image_to_string(page)
                    else:
                        text = pytesseract.image_to_string(Image.open(path))

                    clean_text = " ".join(text.split())[:300] # Limit text size
                    report += f"- {name} Content: {clean_text}\n"
                except Exception as e:
                    report += f"- {name}: File valid but OCR Failed ({str(e)})\n"

        # 2. Read Rules
        try:
            with open("kyc_rules.txt", "r") as f: rules = f.read()
        except: rules = "Standard KYC Rules apply."

        prompt = "You are a Compliance Officer. Validate if all 4 docs are present. Check if extracted names/numbers look valid."
        result = self._query(prompt, f"RULES:\n{rules}\n\nSTATUS:\n{report}")
        self.last_kyc_status = None  # let the caller read the model's wording
        return result

    def _analyze_kyc_rules(self, files_dict, customer_name=None):
        """KYC check without the language model: file checks, OCR and the rules in kyc_rules.txt."""
        ok, issues, lines = [], [], []
        name_hits = []
        name_parts = [p.lower() for p in (customer_name or "").split() if len(p) > 2]

        for doc, path in files_dict.items():
            if not path or not os.path.exists(path):
                issues.append(f"{doc} is missing")
                lines.append(f"✗ {doc}: file not found")
                continue

            size_kb = os.path.getsize(path) / 1024
            dims = self._image_info(path)
            dim_txt = f"{dims[0]}×{dims[1]}px, " if dims else ""
            if size_kb < 0.3:
                issues.append(f"{doc} file looks empty or broken")
                lines.append(f"✗ {doc}: file is only {size_kb:.1f} KB")
                continue

            if doc in ("Photo", "Signature"):
                if dims and min(dims) < 120:
                    issues.append(f"{doc} is very small, may be unclear")
                    lines.append(f"! {doc}: present but low resolution ({dim_txt}{size_kb:.0f} KB)")
                else:
                    lines.append(f"✓ {doc}: present ({dim_txt}{size_kb:.0f} KB)")
                continue

            # Aadhaar / PAN: read the text and look for the number
            text, err = self._ocr(path)
            flat = " ".join(text.split())
            low_res = dims and min(dims) < 400
            if err:
                lines.append(f"! {doc}: present ({dim_txt}{size_kb:.0f} KB), text not read ({err})")
                issues.append(f"{doc} number not checked automatically")
                continue

            if doc == "Aadhaar":
                keyword = re.search(r"aadhaa?r|adhaar|unique\s*\w*\s*identi|authority\s*of\s*india|uidai|government\s*of\s*india|mera\s*aadhaar", flat, re.I)
                number = re.search(r"\b\d{4}\s?\d{4}\s?\d{4}\b", flat)
                masked = number and "XXXX XXXX " + re.sub(r"\D", "", number.group())[-4:]
            else:
                keyword = re.search(r"income\s*tax|permanent\s*account|\bpan\b|govt\.?\s*of\s*india", flat, re.I)
                number = re.search(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", flat)
                masked = number and number.group()[:2] + "XXX" + number.group()[5:]

            details = []
            details.append(f"looks like {doc} card" if keyword else f"{doc} heading not found")
            if number:
                details.append(f"number {masked} matches the {'12-digit' if doc == 'Aadhaar' else '10-character'} format")
            else:
                details.append("number not readable")
                issues.append(f"{doc} number could not be read")
            if not keyword:
                issues.append(f"{doc} may be the wrong document")
            if low_res:
                details.append("low resolution scan")
            if name_parts:
                found = [p for p in name_parts if p in flat.lower()]
                if found:
                    name_hits.append(doc)
                    details.append("customer name found")
            mark = "✓" if keyword and number else "!"
            lines.append(f"{mark} {doc}: " + ", ".join(details))

        if name_parts and self.tesseract:
            if name_hits:
                lines.append(f"✓ Name '{customer_name}' found on: {', '.join(name_hits)}")
            else:
                lines.append(f"! Name '{customer_name}' not found on Aadhaar/PAN text")
                issues.append("customer name not matched on documents")

        status = "Valid" if not issues else "Review Needed"
        self.last_kyc_status = status
        head = (f"Overall: {status}. All 4 documents present and checks passed."
                if status == "Valid" else
                f"Overall: {status}. " + "; ".join(issues[:4]) + ".")
        tail = "Checked by GIRO rule-based KYC assistant"
        if not self.tesseract:
            tail += " (install Tesseract OCR to also read Aadhaar/PAN numbers)"
        return head + "\n" + "\n".join(lines) + "\n" + tail + "."

    # ==============================================================================
    # FEATURE 2: DISPUTE DRAFTER (Updated for Balance Checks)
    # ==============================================================================
    def draft_dispute_response(self, issue_desc, recent_txns, past_issues, current_balance):
        """
        Now checks for 'Insufficient Balance' by comparing Complaint vs Wallet.
        """
        # 1. Analyze Transactions (Look for duplicates)
        logs = f"Current Account Balance: Rs. {current_balance}\n\nRecent Successful Transactions:\n"
        seen_amounts = []
        possible_duplicates = []

        for t in recent_txns:
            logs += f"- {t['date']}: {t['desc']} (Rs. {t['amount']})\n"
            if t['amount'] in seen_amounts:
                possible_duplicates.append(str(t['amount']))
            seen_amounts.append(t['amount'])

        # 2. Generate System Notes
        system_note = "System Status: Normal."

        # Check A: Double Deduction?
        if possible_duplicates:
            system_note = f"System Flag: Potential Double Deduction found for Rs. {', '.join(possible_duplicates)}"

        # Check B: Implicit Low Balance Check (The AI will do this via logic below)
        # We don't write python logic for text parsing; we let Mistral-7B read the user's text.

        # 3. Memory Work
        context = "No similar history."
        similar = None
        if past_issues:
            texts = past_issues + [issue_desc]
            tfidf = TfidfVectorizer().fit_transform(texts)
            sim = cosine_similarity(tfidf[-1], tfidf[:-1])
            if sim.max() > 0.1:
                similar = past_issues[sim.argmax()]
                context = f"Similar Past Case Resolution: {similar}"

        if not self.llm:
            return self._draft_dispute_rules(issue_desc, possible_duplicates, similar, current_balance)

        prompt = (
            "You are a Bank Support Agent. Draft a polite reply.\n"
            "1. COMPARE the amount mentioned in 'Complaint' vs 'Current Account Balance'. If request > balance, suggest 'Insufficient Funds'.\n"
            "2. Check 'System Flag' for double deductions.\n"
            "3. Use 'Similar Past Case' for other technical issues (like OTP).\n"
        )
        data = f"Complaint: {issue_desc}\n{system_note}\n{logs}\n{context}"
        return self._query(prompt, data)

    @staticmethod
    def _draft_dispute_rules(issue_desc, duplicates, similar, balance):
        amounts = [float(a.replace(",", "")) for a in re.findall(r"(?:rs\.?|₹|inr)\s*([\d,]+(?:\.\d+)?)", issue_desc or "", re.I)]
        body = []
        if duplicates:
            body.append(f"We checked your recent transactions and found a possible double deduction of Rs. {', '.join(duplicates)}. "
                        "We have flagged it for reversal, and the extra amount will be credited back to your account within 5-7 working days.")
        elif amounts and balance is not None and max(amounts) > float(balance or 0):
            body.append(f"We noticed the amount in your request (Rs. {max(amounts):,.2f}) is higher than your current balance "
                        f"(Rs. {float(balance):,.2f}). The transaction could not go through because of insufficient funds. "
                        "Please add funds and try again.")
        elif similar:
            body.append("We have seen a similar case before. Here is what resolved it: " + similar.strip()[:400])
        else:
            body.append("We have reviewed your account and our team is looking into this. "
                        "We will update you as soon as the check is complete, usually within 2 working days.")
        return ("Dear Customer,\n\nThank you for contacting GIRO Bank about: \"" + (issue_desc or "").strip()[:200] + "\".\n\n"
                + "\n\n".join(body)
                + "\n\nIf you have any more questions, just reply to this email.\n\nRegards,\n[Your name]\nGIRO Bank Support")

    # ==============================================================================
    # FEATURE 3: SPENDING COACH (Simple Description Parsing)
    # ==============================================================================
    def spending_tips(self, transactions):
        """
        Categorizes based on description keywords (e.g. 'Swiggy')
        """
        summary = {}
        proof_list = []

        # Simple Keyword Matcher
        keywords = {
            "Food": ["swiggy", "zomato", "kfc", "pizza", "burger", "dine"],
            "Travel": ["uber", "ola", "fuel", "petrol", "rail", "flight"],
            "Shopping": ["amazon", "flipkart", "myntra", "store", "mall"]
        }

        for t in transactions:
            desc_lower = t['desc'].lower()
            cat = "Others"
            for k, v in keywords.items():
                if any(word in desc_lower for word in v):
                    cat = k
                    break

            summary[cat] = summary.get(cat, 0) + t['amount']
            if len(proof_list) < 5:
                proof_list.append(f"{t['desc']} (Rs.{t['amount']})")

        if not self.llm:
            return self._spending_tips_rules(summary, transactions)

        prompt = (
            "You are a Financial Coach. "
            "1. Analyze the spending summary. "
            "2. Give 3 short tips. "
            "3. Cite specific transactions from the 'Proof' list as evidence."
        )
        # Don't cache spending tips as user's spending changes over time
        summary_str = json.dumps(summary, sort_keys=True)
        return self._query(prompt, f"Summary: {summary_str}\nProof: {'; '.join(proof_list)}")

    @staticmethod
    def _spending_tips_rules(summary, transactions):
        if not transactions:
            return "No spending yet. Once you make a few payments, I will show where your money goes and how to save."
        total = sum(summary.values()) or 1
        ranked = sorted(summary.items(), key=lambda kv: kv[1], reverse=True)
        lines = ["Your recent spending: " + ", ".join(f"{c} Rs.{a:,.0f} ({a / total * 100:.0f}%)" for c, a in ranked) + "."]
        top_cat, top_amt = ranked[0]
        biggest = max(transactions, key=lambda t: t['amount'])
        tips = {
            "Food": "Food delivery is your biggest spend. Cooking at home 2-3 days a week can save a good amount.",
            "Travel": "Travel is your biggest spend. Shared rides, metro or a monthly pass can cut this down.",
            "Shopping": "Shopping is your biggest spend. Try a 24-hour wait before non-essential buys.",
            "Others": "Most spending is in 'Others'. Check these payments to spot subscriptions you no longer use.",
        }
        lines.append(f"1. {tips.get(top_cat, tips['Others'])} (Rs.{top_amt:,.0f} so far)")
        lines.append(f"2. Your largest single payment was {biggest['desc']} (Rs.{biggest['amount']:,.0f}). Plan big payments ahead in your budget.")
        lines.append("3. Set a monthly budget per category in GIRO Bank and move 10-20% of income to savings at the start of the month.")
        return "\n".join(lines)

    # ==============================================================================
    # FEATURE 4: GENERAL CHAT (Smart Banking Chatbot)
    # ==============================================================================
    def general_chat(self, user_message, context_data):
        """
        General banking chatbot that uses account context for personalized responses.
        """
        if not self.llm:
            return self._chat_rules(user_message, context_data)

        prompt = (
            "You are a helpful banking assistant. "
            "Answer the user's question using the provided account context when relevant. "
            "Be friendly, concise, and accurate. "
            "If the question is about spending, transactions, or financial advice, use the context data. "
            "For general banking questions, provide helpful information."
        )
        data = f"User Question: {user_message}\n\nAccount Context:\n{context_data}"
        return self._query(prompt, data)

    @staticmethod
    def _chat_rules(user_message, context_data):
        m = re.search(r"User Query:\s*(.*?)(?:\n\n|$)", user_message or "", re.S)
        q = (m.group(1) if m else user_message or "").lower()
        ctx = context_data or ""

        def grab(label):
            r = re.search(rf"{label}:\s*(.+)", ctx)
            return r.group(1).strip() if r else None

        def section(title):
            r = re.search(rf"{title}[^\n]*:\n((?:[-\d].*\n?)+)", ctx)
            return r.group(1).strip() if r else None

        if "guest" in ctx.lower() and not grab("Current Balance"):
            return "Please log in so I can look at your account. I can help with balance, transactions, beneficiaries and spending tips."
        if any(w in q for w in ("balance", "how much money", "funds")):
            return f"Your current balance is {grab('Current Balance') or 'not available right now'}."
        if any(w in q for w in ("ifsc", "account number", "account no", "account details", "account type")):
            return (f"Account number: {grab('Account Number')}\nIFSC: {grab('IFSC Code')}\n"
                    f"Account type: {grab('Account Type')}")
        if "beneficiar" in q:
            return "Your beneficiaries:\n" + (section("Beneficiaries") or "You have not added any beneficiaries yet.")
        coach = re.search(r"Spending Coach Analysis:\n(.+)", ctx, re.S)
        if coach and any(w in q for w in ("tip", "advice", "save", "saving", "habit", "analy", "spend")):
            return coach.group(1).strip()
        cats = section("Spending by Category") or section(r"\w+ Category Details")
        if any(w in q for w in ("spend", "spent", "category", "food", "travel", "shopping", "bill", "budget")):
            recent = grab(r"Recent(?: \w+)? Transactions")
            parts = []
            if cats:
                parts.append("Spending by category:\n" + cats)
            if recent:
                parts.append("Recent payments: " + recent)
            return "\n\n".join(parts) or "I don't see any spending in your account yet."
        if any(w in q for w in ("transaction", "history", "payment", "statement")):
            recent = grab(r"Recent(?: \w+)? Transactions")
            return ("Your recent payments: " + recent) if recent else "I don't see any recent transactions."
        if any(w in q for w in ("hello", "hi", "hey", "namaste")):
            name = grab("Customer Name")
            return f"Hello{(' ' + name) if name else ''}! Ask me about your balance, transactions, beneficiaries or spending tips."
        return ("I can help with your balance, account and IFSC details, recent transactions, beneficiaries "
                "and spending tips. For anything else, please raise a request under Disputes or write to "
                "gauravkr.pro@gmail.com.")


    # ==============================================================================
    # FEATURE 5: PERSONALISED SPENDING COACH (full analysis with suggestions)
    # ==============================================================================
    def coach(self, profile, question=""):
        from spending_coach import build_report
        report = build_report(profile, question)
        if not self.llm:
            return report
        prompt = (
            "You are a friendly personal finance coach at GIRO Bank. Rewrite this analysis for the customer "
            "in a warm, clear way. Keep every number and suggestion, keep the numbered lists, add nothing made up."
        )
        try:
            return self._query(prompt, f"Customer question: {question}\n\n{report}") or report
        except Exception:
            return report


# Initialize singleton instance
ai = AIEngine()
