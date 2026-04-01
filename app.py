"""
ZimScore - BlaqTech 2026
Zimbabwe AI-Powered SME Credit Scoring Platform
Run: python app.py
"""

from flask import Flask, render_template, jsonify, request
import random
import math
from datetime import datetime, timedelta
import json

app = Flask(__name__)
app.secret_key = "zimscore-blaqtech-2026"

# ─── Synthetic Data Engine ────────────────────────────────────────────────────

SECTORS = ["Retail", "Agriculture", "Manufacturing", "Services", "Technology", "Construction"]
PROVINCES = ["Harare", "Bulawayo", "Manicaland", "Mashonaland East", "Mashonaland West", "Midlands", "Masvingo", "Matabeleland North"]
NAMES = ["Tendai Moyo", "Rudo Chikwanda", "Farai Mwangi", "Chipo Ndlovu", "Tapiwa Sithole",
         "Nomsa Dube", "Brighton Mutasa", "Simbai Ncube", "Vongai Zimba", "Kudakwashe Mpofu",
         "Tatenda Banda", "Miriam Marufu", "Felix Charamba", "Grace Hlongwane", "Isaac Murambadoro"]
BUSINESSES = ["General Trading", "Fresh Produce", "Hardware & Tools", "Tailoring & Fashion",
              "Mobile Repair", "Poultry Farming", "Brick Making", "Catering Services",
              "Transport & Logistics", "Agro-Processing", "Retail Pharmacy", "IT Support"]

def seed_rand(seed):
    """Seeded random for consistent demo data"""
    r = random.Random(seed)
    return r

def generate_sme(idx):
    r = seed_rand(idx * 7 + 42)
    name = r.choice(NAMES)
    business = r.choice(BUSINESSES)
    sector = r.choice(SECTORS)
    province = r.choice(PROVINCES)

    zimra_score    = r.randint(40, 100)
    zesa_score     = r.randint(40, 100)
    ecocash_score  = r.randint(40, 100)
    bank_score     = r.randint(30, 100)

    # Weighted ZimScore
    raw = (zimra_score * 0.30 + ecocash_score * 0.25 + zesa_score * 0.20 +
           (zimra_score * 0.15) + bank_score * 0.10)
    zimscore = int(300 + (raw / 100) * 550)
    zimscore = max(300, min(850, zimscore))

    if zimscore >= 750:
        tier, tier_color, loan_limit = "Tier 1", "success", "$10,000"
    elif zimscore >= 650:
        tier, tier_color, loan_limit = "Tier 2", "info", "$5,000"
    elif zimscore >= 550:
        tier, tier_color, loan_limit = "Tier 3", "warning", "$2,000"
    else:
        tier, tier_color, loan_limit = "Below Threshold", "danger", "$0"

    monthly_revenue = r.randint(500, 15000)
    months_active   = r.randint(12, 84)
    tax_filings     = r.randint(int(months_active * 0.6), months_active)
    disconnections  = r.randint(0, 3)

    status_choices = ["Active", "Active", "Active", "Pending Review", "Flagged"]
    status = status_choices[r.randint(0, len(status_choices)-1)]

    return {
        "id": f"ZS{str(idx+1001).zfill(4)}",
        "name": name,
        "business": business,
        "sector": sector,
        "province": province,
        "zimscore": zimscore,
        "tier": tier,
        "tier_color": tier_color,
        "loan_limit": loan_limit,
        "monthly_revenue": monthly_revenue,
        "months_active": months_active,
        "tax_filings": tax_filings,
        "disconnections": disconnections,
        "zimra_score": zimra_score,
        "zesa_score": zesa_score,
        "ecocash_score": ecocash_score,
        "bank_score": bank_score,
        "status": status,
        "registered": (datetime.now() - timedelta(days=r.randint(30, 730))).strftime("%d %b %Y"),
    }

# Generate 80 demo SMEs
ALL_SMES = [generate_sme(i) for i in range(80)]

def get_dashboard_stats():
    scores = [s["zimscore"] for s in ALL_SMES]
    avg = sum(scores) // len(scores)
    tier1 = sum(1 for s in ALL_SMES if s["zimscore"] >= 750)
    tier2 = sum(1 for s in ALL_SMES if 650 <= s["zimscore"] < 750)
    tier3 = sum(1 for s in ALL_SMES if 550 <= s["zimscore"] < 650)
    below = sum(1 for s in ALL_SMES if s["zimscore"] < 550)
    total_revenue = sum(s["monthly_revenue"] for s in ALL_SMES)
    active = sum(1 for s in ALL_SMES if s["status"] == "Active")
    return {
        "total": len(ALL_SMES),
        "avg_score": avg,
        "tier1": tier1, "tier2": tier2, "tier3": tier3, "below": below,
        "total_revenue": total_revenue,
        "active": active,
    }

# ─── Routes ──────────────────────────────────────────────────────────────────

@app.route("/")
def dashboard():
    stats = get_dashboard_stats()
    recent = sorted(ALL_SMES, key=lambda x: x["registered"], reverse=False)[-8:][::-1]
    return render_template("dashboard.html", stats=stats, recent=recent)

@app.route("/smes")
def sme_list():
    search  = request.args.get("search", "").lower()
    sector  = request.args.get("sector", "all")
    tier    = request.args.get("tier", "all")
    sort_by = request.args.get("sort", "zimscore")

    filtered = ALL_SMES.copy()
    if search:
        filtered = [s for s in filtered if search in s["name"].lower() or search in s["business"].lower() or search in s["id"].lower()]
    if sector != "all":
        filtered = [s for s in filtered if s["sector"] == sector]
    if tier != "all":
        filtered = [s for s in filtered if s["tier"] == tier]

    reverse = sort_by in ["zimscore", "monthly_revenue"]
    filtered.sort(key=lambda x: x.get(sort_by, 0), reverse=reverse)

    return render_template("smes.html", smes=filtered, search=search,
                           sector=sector, tier=tier, sort_by=sort_by,
                           sectors=SECTORS, total=len(filtered))

@app.route("/sme/<sme_id>")
def sme_detail(sme_id):
    sme = next((s for s in ALL_SMES if s["id"] == sme_id), None)
    if not sme:
        return "SME not found", 404
    # Generate 12-month score history
    r = random.Random(hash(sme_id))
    base = sme["zimscore"]
    history = []
    for i in range(12):
        month = (datetime.now() - timedelta(days=(11-i)*30)).strftime("%b %Y")
        score = max(300, min(850, base + r.randint(-40, 40)))
        history.append({"month": month, "score": score})
    history[-1]["score"] = base  # Current month = actual score

    # EcoCash monthly inflows (last 12 months)
    inflows = []
    for i in range(12):
        month = (datetime.now() - timedelta(days=(11-i)*30)).strftime("%b")
        val = int(sme["monthly_revenue"] * (0.7 + r.random() * 0.6))
        inflows.append({"month": month, "value": val})

    improvements = []
    if sme["zimra_score"] < 75:
        improvements.append({"action": "File VAT returns consistently for 3 months", "impact": "+35 pts", "color": "teal"})
    if sme["ecocash_score"] < 70:
        improvements.append({"action": "Maintain 20%+ inflow/outflow ratio on EcoCash", "impact": "+28 pts", "color": "purple"})
    if sme["zesa_score"] < 70:
        improvements.append({"action": "Avoid ZESA disconnections for 6 months", "impact": "+20 pts", "color": "amber"})
    if not improvements:
        improvements.append({"action": "Maintain current behaviour — score is excellent", "impact": "Stable", "color": "teal"})

    return render_template("sme_detail.html", sme=sme,
                           history=json.dumps(history),
                           inflows=json.dumps(inflows),
                           improvements=improvements)

@app.route("/score")
def score_calculator():
    return render_template("score_calc.html")

@app.route("/api/calculate", methods=["POST"])
def api_calculate():
    data = request.get_json()
    zimra    = int(data.get("zimra_months", 0))
    zesa_age = int(data.get("zesa_years", 0))
    zesa_ok  = int(data.get("zesa_clean", 1))
    eco_in   = float(data.get("eco_inflow", 0))
    eco_out  = float(data.get("eco_outflow", 0))
    bank_ok  = int(data.get("bank_clean", 1))
    months   = int(data.get("total_months", 24))

    # Scoring logic
    zimra_s  = min(100, int((zimra / max(months, 1)) * 100))
    zesa_s   = min(100, int(zesa_age * 12 + zesa_ok * 20))
    zesa_s   = min(100, zesa_s)
    ratio    = (eco_in - eco_out) / max(eco_in, 1) if eco_in > 0 else 0
    eco_s    = min(100, max(0, int(ratio * 120 + 40)))
    rev_s    = min(100, int((eco_in / 5000) * 80))
    bank_s   = 60 + bank_ok * 30

    raw = zimra_s * 0.30 + eco_s * 0.25 + zesa_s * 0.20 + rev_s * 0.15 + bank_s * 0.10
    score = int(300 + (raw / 100) * 550)
    score = max(300, min(850, score))

    if score >= 750:
        tier, loan, color = "Tier 1 — Pre-Approved", "$10,000", "success"
    elif score >= 650:
        tier, loan, color = "Tier 2 — Standard Review", "$5,000", "info"
    elif score >= 550:
        tier, loan, color = "Tier 3 — Micro-Loan Eligible", "$2,000", "warning"
    else:
        tier, loan, color = "Below Threshold", "$0 — Improve score first", "danger"

    factors = [
        {"label": "Tax filing regularity", "score": zimra_s, "weight": "30%"},
        {"label": "EcoCash cash flow ratio", "score": eco_s, "weight": "25%"},
        {"label": "ZESA stability", "score": zesa_s, "weight": "20%"},
        {"label": "Revenue trend", "score": rev_s, "weight": "15%"},
        {"label": "Banking behaviour", "score": bank_s, "weight": "10%"},
    ]

    return jsonify({
        "score": score, "tier": tier, "loan": loan,
        "color": color, "factors": factors,
        "raw_inputs": {"zimra": zimra_s, "eco": eco_s, "zesa": zesa_s, "rev": rev_s, "bank": bank_s}
    })

@app.route("/analytics")
def analytics():
    # Sector distribution
    sector_counts = {}
    for s in ALL_SMES:
        sector_counts[s["sector"]] = sector_counts.get(s["sector"], 0) + 1

    # Province distribution
    province_counts = {}
    for s in ALL_SMES:
        province_counts[s["province"]] = province_counts.get(s["province"], 0) + 1

    # Score distribution buckets
    buckets = {"300-399": 0, "400-499": 0, "500-549": 0, "550-649": 0, "650-749": 0, "750-850": 0}
    for s in ALL_SMES:
        sc = s["zimscore"]
        if sc < 400: buckets["300-399"] += 1
        elif sc < 500: buckets["400-499"] += 1
        elif sc < 550: buckets["500-549"] += 1
        elif sc < 650: buckets["550-649"] += 1
        elif sc < 750: buckets["650-749"] += 1
        else: buckets["750-850"] += 1

    # Monthly scoring trend (simulated)
    months_trend = []
    r = random.Random(99)
    for i in range(12):
        month = (datetime.now() - timedelta(days=(11-i)*30)).strftime("%b %Y")
        count = r.randint(3, 12)
        avg_sc = r.randint(540, 680)
        months_trend.append({"month": month, "count": count, "avg": avg_sc})

    stats = get_dashboard_stats()

    return render_template("analytics.html",
        sector_data=json.dumps(sector_counts),
        province_data=json.dumps(province_counts),
        bucket_data=json.dumps(buckets),
        trend_data=json.dumps(months_trend),
        stats=stats)

@app.route("/blockchain")
def blockchain():
    r = random.Random(55)
    records = []
    for i, sme in enumerate(ALL_SMES[:20]):
        ts = datetime.now() - timedelta(hours=r.randint(1, 720))
        tx_hash = "0x" + "".join([r.choice("abcdef0123456789") for _ in range(16)])
        records.append({
            "tx": tx_hash,
            "sme_id": sme["id"],
            "sme_name": sme["name"],
            "score": sme["zimscore"],
            "timestamp": ts.strftime("%d %b %Y %H:%M"),
            "block": r.randint(2800000, 2900000),
            "status": "Confirmed",
        })
    records.sort(key=lambda x: x["timestamp"], reverse=True)
    return render_template("blockchain.html", records=records)

if __name__ == "__main__":
    print("\n" + "="*55)
    print("  BlaqTech ZimScore  |  2026")
    print("  Zimbabwe SME Credit Intelligence Platform")
    print("="*55)
    print("  Opening at:  http://127.0.0.1:5000")
    print("  Press Ctrl+C to stop\n")
    app.run(debug=False, host="127.0.0.1", port=5000)


@app.route("/lender")
def lender_view():
    """Lender dashboard — real-time approvals, investments, transfers"""
    return render_template("lender_view.html",
                           applications=LOAN_APPLICATIONS,
                           investments=PENDING_INVESTMENTS,
                           transfers=FUND_TRANSFERS,
                           all_smes=ALL_SMES[:20])


# ─── SME Portal Routes ────────────────────────────────────────────────────────

DEMO_PHONES = {
    "0771234567": 0,
    "0772345678": 5,
    "0773456789": 12,
    "0774567890": 3,
    "0775678901": 8,
}

@app.route("/portal")
def portal_login():
    return render_template("portal_login.html", demo_phones=list(DEMO_PHONES.keys()))

@app.route("/portal/verify", methods=["POST"])
def portal_verify():
    phone = request.form.get("phone","").strip().replace(" ","")
    if phone.startswith("263"): phone = "0" + phone[3:]
    if phone.startswith("+263"): phone = "0" + phone[4:]
    if phone not in DEMO_PHONES:
        return render_template("portal_login.html", demo_phones=list(DEMO_PHONES.keys()),
                               error="Number not found. Use a demo number below.")
    sme = ALL_SMES[DEMO_PHONES[phone]]
    return render_template("portal_otp.html", phone=phone, sme_id=sme["id"])

@app.route("/portal/dashboard/<sme_id>")
def portal_dashboard(sme_id):
    sme = next((s for s in ALL_SMES if s["id"] == sme_id), None)
    if not sme:
        return render_template("portal_login.html", demo_phones=list(DEMO_PHONES.keys()),
                               error="Session expired. Please log in again.")
    r = random.Random(hash(sme_id))
    history = []
    for i in range(6):
        month = (datetime.now() - timedelta(days=(5-i)*30)).strftime("%b")
        score = max(300, min(850, sme["zimscore"] + r.randint(-35, 35)))
        history.append({"month": month, "score": score})
    history[-1]["score"] = sme["zimscore"]

    tips = []
    if sme["zimra_score"] < 75:
        tips.append({"icon":"📋","action":"File your VAT return on time for 3 months","impact":"+35 pts","source":"ZIMRA","color":"teal","detail":"Consistency is the #1 factor. Regular small filings beat occasional large ones."})
    if sme["ecocash_score"] < 70:
        tips.append({"icon":"📱","action":"Keep 20%+ of EcoCash inflows unspent each month","impact":"+28 pts","source":"EcoCash","color":"purple","detail":"A healthy inflow-to-outflow ratio signals strong cash management to lenders."})
    if sme["zesa_score"] < 70:
        tips.append({"icon":"⚡","action":"Avoid ZESA disconnections for 6 months","impact":"+20 pts","source":"ZESA","color":"amber","detail":"Uninterrupted utility service is a strong business stability signal."})
    if not tips:
        tips.append({"icon":"⭐","action":"Maintain your current behaviour — excellent score","impact":"Stable","source":"ZimScore AI","color":"teal","detail":"Keep filing regularly and maintaining your EcoCash margin."})
    while len(tips) < 3:
        tips.append({"icon":"🏦","action":"Connect your bank account for a bonus boost","impact":"+10 pts","source":"Bank Data","color":"chain","detail":"Opt-in bank data sharing adds bonus points at no risk."})

    if sme["zimscore"] >= 750:
        products = [
            {"name":"SMEDCO Fast Track","amount":"$10,000","rate":"12% p.a.","term":"24 months","status":"Pre-Approved","color":"success"},
            {"name":"CBZ SME Boost","amount":"$8,000","rate":"14% p.a.","term":"18 months","status":"Pre-Approved","color":"success"},
            {"name":"ZAMFI Growth Loan","amount":"$5,000","rate":"15% p.a.","term":"12 months","status":"Pre-Approved","color":"success"},
        ]
    elif sme["zimscore"] >= 650:
        products = [
            {"name":"SMEDCO Standard","amount":"$5,000","rate":"15% p.a.","term":"18 months","status":"Apply Now","color":"info"},
            {"name":"ZAMFI Working Capital","amount":"$3,000","rate":"16% p.a.","term":"12 months","status":"Apply Now","color":"info"},
            {"name":"MicroKing Loan","amount":"$2,000","rate":"18% p.a.","term":"9 months","status":"Apply Now","color":"info"},
        ]
    elif sme["zimscore"] >= 550:
        products = [
            {"name":"ZAMFI Micro Loan","amount":"$2,000","rate":"18% p.a.","term":"12 months","status":"Apply Now","color":"warning"},
            {"name":"Women's Fund","amount":"$1,500","rate":"16% p.a.","term":"9 months","status":"Apply Now","color":"warning"},
        ]
    else:
        products = [{"name":"Improve Score First","amount":"–","rate":"–","term":"–","status":"Not Yet","color":"danger"}]

    r2 = random.Random(hash(sme_id)+1)
    tx_hash = "0x" + "".join([r2.choice("abcdef0123456789") for _ in range(16)])
    block_num = r2.randint(2800000, 2900000)

    return render_template("portal_dashboard.html", sme=sme,
                           history=json.dumps(history), tips=tips[:3],
                           products=products, tx_hash=tx_hash, block_num=block_num)

@app.route("/portal/apply/<sme_id>/<product_name>")
def portal_apply(sme_id, product_name):
    sme = next((s for s in ALL_SMES if s["id"] == sme_id), None)
    return render_template("portal_apply.html", sme=sme, product=product_name)

@app.route("/portal/logout")
def portal_logout():
    return render_template("portal_login.html", demo_phones=list(DEMO_PHONES.keys()),
                           message="You have been logged out successfully.")


# ─── ZimPool — Investor Protocol Routes ──────────────────────────────────────

def generate_pools():
    """Generate ZimPool investment pools from SME data"""
    r = random.Random(777)

    pools = [
        {
            "id": "ZP-T1-RETAIL",
            "name": "Tier 1 Urban Retail Pool",
            "tier": "Tier 1",
            "tier_color": "success",
            "sector": "Retail",
            "description": "Pre-approved urban retail SMEs with ZimScore 750+",
            "target": 150000,
            "funded": 112400,
            "apy": 13.5,
            "term": "90 days",
            "min_invest": 100,
            "sme_count": 18,
            "avg_score": 781,
            "bad_debt": 0.12,
            "currency": "USDC",
            "status": "Open",
            "status_color": "success",
            "partner": "DeFa Protocol",
            "chain": "Hedera + Ozean RWA",
            "maturity": (datetime.now() + timedelta(days=72)).strftime("%d %b %Y"),
        },
        {
            "id": "ZP-T1-AGRI",
            "name": "Tier 1 Agriculture Pool",
            "tier": "Tier 1",
            "tier_color": "success",
            "sector": "Agriculture",
            "description": "Smallholder agri-SMEs in Mashonaland with ZimScore 750+",
            "target": 200000,
            "funded": 200000,
            "apy": 15.0,
            "term": "180 days",
            "min_invest": 250,
            "sme_count": 24,
            "avg_score": 762,
            "bad_debt": 0.08,
            "currency": "USDC",
            "status": "Full",
            "status_color": "warning",
            "partner": "Ozean RWA",
            "chain": "Hedera + Ozean RWA",
            "maturity": (datetime.now() + timedelta(days=140)).strftime("%d %b %Y"),
        },
        {
            "id": "ZP-T2-MFG",
            "name": "Tier 2 Manufacturing Pool",
            "tier": "Tier 2",
            "tier_color": "info",
            "sector": "Manufacturing",
            "description": "Informal manufacturing SMEs, ZimScore 650–749",
            "target": 80000,
            "funded": 31200,
            "apy": 16.5,
            "term": "90 days",
            "min_invest": 50,
            "sme_count": 11,
            "avg_score": 694,
            "bad_debt": 0.21,
            "currency": "USDC",
            "status": "Open",
            "status_color": "success",
            "partner": "DeFa Protocol",
            "chain": "Hedera + Ozean RWA",
            "maturity": (datetime.now() + timedelta(days=85)).strftime("%d %b %Y"),
        },
        {
            "id": "ZP-T2-SVC",
            "name": "Tier 2 Services Pool",
            "tier": "Tier 2",
            "tier_color": "info",
            "sector": "Services",
            "description": "Transport, catering & logistics SMEs, ZimScore 650–749",
            "target": 60000,
            "funded": 44800,
            "apy": 14.8,
            "term": "60 days",
            "min_invest": 50,
            "sme_count": 9,
            "avg_score": 703,
            "bad_debt": 0.18,
            "currency": "USDC",
            "status": "Open",
            "status_color": "success",
            "partner": "Gate Launchpad",
            "chain": "Hedera + Ozean RWA",
            "maturity": (datetime.now() + timedelta(days=48)).strftime("%d %b %Y"),
        },
        {
            "id": "ZP-DIASPORA",
            "name": "Diaspora Impact Pool",
            "tier": "Mixed",
            "tier_color": "info",
            "sector": "Mixed",
            "description": "Curated mixed-tier pool for Zimbabwe diaspora investors",
            "target": 500000,
            "funded": 187600,
            "apy": 14.2,
            "term": "180 days",
            "min_invest": 25,
            "sme_count": 42,
            "avg_score": 721,
            "bad_debt": 0.15,
            "currency": "USDC",
            "status": "Open",
            "status_color": "success",
            "partner": "Gate Exchange",
            "chain": "Hedera + Ozean RWA",
            "maturity": (datetime.now() + timedelta(days=155)).strftime("%d %b %Y"),
        },
    ]

    # Add fill percentage
    for p in pools:
        p["fill_pct"] = min(100, int(p["funded"] / p["target"] * 100))
        p["remaining"] = max(0, p["target"] - p["funded"])

    return pools

ZIMPOOL_DATA = generate_pools()
# Mutable funded amounts — updates in real time when investments confirmed
POOL_BALANCES = {p["id"]: p["funded"] for p in ZIMPOOL_DATA}

# In-memory store for demo investments (resets on server restart)
PENDING_INVESTMENTS = []
LOAN_APPLICATIONS = []   # {id, sme_id, amount, status, approved_by, timestamp, tx_hash, ecocash_ref}
FUND_TRANSFERS = []      # {id, type, from_, to_, amount, status, timestamp, tx_hash, ref}

def get_pending_investments():
    return PENDING_INVESTMENTS

def make_tx_hash():
    r = random.Random()
    return "0x" + "".join([r.choice("abcdef0123456789") for _ in range(16)])

def make_ecocash_ref():
    r = random.Random()
    return "ECO" + "".join([str(r.randint(0,9)) for _ in range(9)])

def make_block():
    return random.randint(2880000, 2960000)

# Seed some initial loan applications so the lender dashboard is never empty
def seed_loan_applications():
    r = random.Random(99)
    for i, sme in enumerate(ALL_SMES[:8]):
        limit = int(sme["loan_limit"].replace("$","").replace(",","").replace(" USD","")) if sme["loan_limit"] != "$0" else 0
        if limit == 0:
            status = "Declined"
        elif i < 3:
            status = "Pending"
        elif i < 6:
            status = "Approved"
        else:
            status = "Funds Sent"

        amount = r.randint(500, limit) if limit > 0 else 0
        ts = datetime.now() - timedelta(hours=r.randint(1, 36))
        tx = make_tx_hash() if status in ["Approved","Funds Sent"] else None
        eco = make_ecocash_ref() if status == "Funds Sent" else None

        ir = 0.12 if sme["zimscore"]>=750 else (0.15 if sme["zimscore"]>=650 else 0.18)
        tm = 24 if sme["zimscore"]>=750 else (18 if sme["zimscore"]>=650 else 12)
        itotal = round(amount * ir * (tm/12), 2) if amount > 0 else 0
        mpay = round((amount + itotal)/tm, 2) if amount > 0 else 0
        LOAN_APPLICATIONS.append({
            "id": f"LA-{1001+i}",
            "sme_id": sme["id"],
            "sme_name": sme["name"],
            "business": sme["business"],
            "sector": sme["sector"],
            "zimscore": sme["zimscore"],
            "tier": sme["tier"],
            "tier_color": sme["tier_color"],
            "amount_requested": amount,
            "amount_approved": amount if status in ["Approved","Funds Sent","Auto-Approved"] else 0,
            "status": status,
            "timestamp": ts.strftime("%d %b %Y %H:%M"),
            "zk_verified": sme["zimscore"] >= 550,
            "tx_hash": tx,
            "ecocash_ref": eco,
            "loan_limit": sme["loan_limit"],
            "province": sme["province"],
            "interest_rate": ir*100,
            "interest_total": itotal,
            "monthly_payment": mpay,
            "term_months": tm,
            "total_repayable": round(amount+itotal,2),
            "auto_approved": sme["zimscore"]>=750,
        })

seed_loan_applications()

def get_protocol_stats():
    pools = ZIMPOOL_DATA
    total_capital = sum(p["funded"] for p in pools)
    target_capital = sum(p["target"] for p in pools)
    total_smes = sum(p["sme_count"] for p in pools)
    avg_apy = round(sum(p["apy"] for p in pools) / len(pools), 1)
    open_pools = sum(1 for p in pools if p["status"] == "Open")
    return {
        "total_capital": total_capital,
        "target_capital": target_capital,
        "total_smes": total_smes,
        "avg_apy": avg_apy,
        "open_pools": open_pools,
        "pool_count": len(pools),
        "fill_pct": int(total_capital / target_capital * 100),
    }

@app.route("/zimpool")
def zimpool():
    pools = ZIMPOOL_DATA
    stats = get_protocol_stats()
    return render_template("zimpool.html", pools=pools, stats=stats)

@app.route("/zimpool/<pool_id>")
def zimpool_detail(pool_id):
    pool = next((p for p in ZIMPOOL_DATA if p["id"] == pool_id), None)
    if not pool:
        return "Pool not found", 404

    # SMEs in this pool
    sector_smes = [s for s in ALL_SMES if s["sector"] == pool["sector"] or pool["sector"] == "Mixed"]
    pool_smes = sector_smes[:pool["sme_count"]]

    # Monthly repayment projection
    r = random.Random(hash(pool_id))
    repayments = []
    for i in range(6):
        month = (datetime.now() + timedelta(days=i*30)).strftime("%b %Y")
        amount = int(pool["funded"] * (pool["apy"]/100) / 12 * (0.9 + r.random()*0.2))
        repayments.append({"month": month, "amount": amount})

    # Investor breakdown
    investors = [
        {"type": "Diaspora (Gate)",     "pct": 42, "color": "#1DB584"},
        {"type": "DeFi (DeFa/Ozean)",   "pct": 31, "color": "#7C6FE3"},
        {"type": "Local Institutions",  "pct": 18, "color": "#F0B429"},
        {"type": "Retail Investors",    "pct": 9,  "color": "#8B949E"},
    ]

    return render_template("zimpool_detail.html",
                           pool=pool, pool_smes=pool_smes,
                           repayments=json.dumps(repayments),
                           investors=json.dumps(investors))

@app.route("/zimpool/invest/<pool_id>", methods=["POST"])
def zimpool_invest(pool_id):
    pool = next((p for p in ZIMPOOL_DATA if p["id"] == pool_id), None)
    amount = request.form.get("amount", "0")
    wallet = request.form.get("wallet", "demo-wallet")

    # Calculate return
    try:
        amt = float(amount)
        term_days = int(str(pool["term"]).split()[0])
        term_years = term_days / 365
        yield_amt = round(amt * (pool["apy"]/100) * term_years, 2)
        total = round(amt + yield_amt, 2)
    except:
        amt, yield_amt, total = 0, 0, 0

    # Store in pending investments
    inv = {
        "id": f"INV-{len(PENDING_INVESTMENTS)+1001}",
        "pool_id": pool_id,
        "pool_name": pool["name"],
        "amount": amount,
        "wallet": wallet[:20] + "..." if len(wallet) > 20 else wallet,
        "apy": pool["apy"],
        "term": pool["term"],
        "maturity": pool["maturity"],
        "yield_amt": yield_amt,
        "total": total,
        "status": "Pending Confirmation",
        "timestamp": datetime.now().strftime("%d %b %Y %H:%M"),
        "sme_count": pool["sme_count"],
        "avg_score": pool["avg_score"],
    }
    PENDING_INVESTMENTS.insert(0, inv)

    return render_template("zimpool_confirm.html",
                           pool=pool, amount=amount, wallet=wallet,
                           yield_amt=yield_amt, total=total, inv=inv)


# ─── Approval & Transfer Action Routes ───────────────────────────────────────

@app.route("/lender/approve-loan/<app_id>", methods=["POST"])
def approve_loan(app_id):
    app_rec = next((a for a in LOAN_APPLICATIONS if a["id"] == app_id), None)
    if not app_rec:
        return jsonify({"error": "Not found"}), 404
    amount = float(request.form.get("amount", app_rec["amount_requested"]))
    app_rec["status"] = "Approved"
    app_rec["amount_approved"] = amount
    app_rec["tx_hash"] = make_tx_hash()
    app_rec["approved_at"] = datetime.now().strftime("%d %b %Y %H:%M")
    # Record fund transfer (pending disbursement)
    FUND_TRANSFERS.insert(0, {
        "id": f"FT-{len(FUND_TRANSFERS)+2001}",
        "type": "Loan Approval",
        "from_": "MFI Reserve Pool",
        "to_": app_rec["sme_name"] + " (EcoCash pending)",
        "sme_id": app_rec["sme_id"],
        "amount": amount,
        "status": "Approved — Pending Disbursement",
        "timestamp": datetime.now().strftime("%d %b %Y %H:%M"),
        "tx_hash": app_rec["tx_hash"],
        "ecocash_ref": None,
        "color": "warning",
    })
    return jsonify({"success": True, "status": "Approved",
                    "tx_hash": app_rec["tx_hash"], "amount": amount})

@app.route("/lender/send-funds/<app_id>", methods=["POST"])
def send_funds(app_id):
    app_rec = next((a for a in LOAN_APPLICATIONS if a["id"] == app_id), None)
    if not app_rec:
        return jsonify({"error": "Not found"}), 404
    eco_ref = make_ecocash_ref()
    app_rec["status"] = "Funds Sent"
    app_rec["ecocash_ref"] = eco_ref
    app_rec["sent_at"] = datetime.now().strftime("%d %b %Y %H:%M")
    # Update transfer record
    ft = next((f for f in FUND_TRANSFERS if f.get("sme_id") == app_rec["sme_id"]), None)
    if ft:
        ft["status"] = "Completed — Funds Sent"
        ft["ecocash_ref"] = eco_ref
        ft["color"] = "success"
        ft["completed_at"] = datetime.now().strftime("%d %b %Y %H:%M")
    else:
        FUND_TRANSFERS.insert(0, {
            "id": f"FT-{len(FUND_TRANSFERS)+2001}",
            "type": "Loan Disbursement",
            "from_": "MFI Reserve Pool",
            "to_": app_rec["sme_name"],
            "sme_id": app_rec["sme_id"],
            "amount": app_rec["amount_approved"],
            "status": "Completed — Funds Sent",
            "timestamp": datetime.now().strftime("%d %b %Y %H:%M"),
            "tx_hash": app_rec["tx_hash"] or make_tx_hash(),
            "ecocash_ref": eco_ref,
            "color": "success",
        })
    return jsonify({"success": True, "status": "Funds Sent",
                    "ecocash_ref": eco_ref, "amount": app_rec["amount_approved"]})

@app.route("/lender/decline-loan/<app_id>", methods=["POST"])
def decline_loan(app_id):
    app_rec = next((a for a in LOAN_APPLICATIONS if a["id"] == app_id), None)
    if not app_rec:
        return jsonify({"error": "Not found"}), 404
    app_rec["status"] = "Declined"
    app_rec["declined_at"] = datetime.now().strftime("%d %b %Y %H:%M")
    return jsonify({"success": True, "status": "Declined"})

@app.route("/lender/approve-investment/<inv_id>", methods=["POST"])
def approve_investment(inv_id):
    inv = next((i for i in PENDING_INVESTMENTS if i["id"] == inv_id), None)
    if not inv:
        return jsonify({"error": "Not found"}), 404
    inv["status"] = "Confirmed"
    inv["tx_hash"] = make_tx_hash()
    inv["block"] = make_block()
    inv["confirmed_at"] = datetime.now().strftime("%d %b %Y %H:%M")
    # Update live pool balance
    pool = next((p for p in ZIMPOOL_DATA if p["id"] == inv["pool_id"]), None)
    if pool:
        new_funded = min(pool["funded"] + float(inv["amount"]), pool["target"])
        POOL_BALANCES[inv["pool_id"]] = new_funded
        pool["funded"] = int(new_funded)
        pool["remaining"] = max(0, pool["target"] - pool["funded"])
        pool["fill_pct"] = min(100, int(pool["funded"] / pool["target"] * 100))
        if pool["fill_pct"] >= 100:
            pool["status"] = "Full"
            pool["status_color"] = "warning"

    FUND_TRANSFERS.insert(0, {
        "id": f"FT-{len(FUND_TRANSFERS)+2001}",
        "type": "ZimPool Investment",
        "from_": inv.get("wallet", "Investor Wallet"),
        "to_": inv["pool_name"],
        "sme_id": None,
        "amount": float(inv["amount"]),
        "status": "Confirmed — On Chain",
        "timestamp": datetime.now().strftime("%d %b %Y %H:%M"),
        "tx_hash": inv["tx_hash"],
        "ecocash_ref": None,
        "color": "success",
    })
    new_fill = pool["fill_pct"] if pool else 0
    return jsonify({"success": True, "tx_hash": inv["tx_hash"],
                    "block": inv["block"], "status": "Confirmed",
                    "new_funded": pool["funded"] if pool else 0,
                    "new_fill_pct": new_fill,
                    "new_remaining": pool["remaining"] if pool else 0})

@app.route("/lender/add-application", methods=["POST"])
def add_application():
    """Add a new loan application from an SME"""
    sme_id = request.form.get("sme_id")
    amount = request.form.get("amount", "1000")
    sme = next((s for s in ALL_SMES if s["id"] == sme_id), None)
    if not sme:
        return jsonify({"error": "SME not found"}), 404
    amt = float(amount)
    # Calculate interest
    interest_rate = 0.12 if sme["zimscore"] >= 750 else (0.15 if sme["zimscore"] >= 650 else 0.18)
    term_months = 24 if sme["zimscore"] >= 750 else (18 if sme["zimscore"] >= 650 else 12)
    interest_total = round(amt * interest_rate * (term_months/12), 2)
    monthly_payment = round((amt + interest_total) / term_months, 2)

    # Tier 1 auto-approves
    auto_approve = sme["zimscore"] >= 750
    status = "Auto-Approved" if auto_approve else "Pending"
    tx = make_tx_hash() if auto_approve else None
    eco = make_ecocash_ref() if auto_approve else None

    app_rec = {
        "id": f"LA-{1001+len(LOAN_APPLICATIONS)}",
        "sme_id": sme["id"],
        "sme_name": sme["name"],
        "business": sme["business"],
        "sector": sme["sector"],
        "zimscore": sme["zimscore"],
        "tier": sme["tier"],
        "tier_color": sme["tier_color"],
        "amount_requested": amt,
        "amount_approved": amt if auto_approve else 0,
        "status": status,
        "timestamp": datetime.now().strftime("%d %b %Y %H:%M"),
        "zk_verified": sme["zimscore"] >= 550,
        "tx_hash": tx,
        "ecocash_ref": eco,
        "loan_limit": sme["loan_limit"],
        "province": sme["province"],
        "interest_rate": interest_rate * 100,
        "interest_total": interest_total,
        "monthly_payment": monthly_payment,
        "term_months": term_months,
        "total_repayable": round(amt + interest_total, 2),
        "auto_approved": auto_approve,
    }
    LOAN_APPLICATIONS.insert(0, app_rec)
    if auto_approve:
        FUND_TRANSFERS.insert(0, {
            "id": f"FT-{len(FUND_TRANSFERS)+2001}",
            "type": "Auto-Approved Loan (Tier 1)",
            "from_": "ZimScore Reserve Pool",
            "to_": sme["name"] + " — EcoCash",
            "sme_id": sme["id"],
            "amount": amt,
            "status": "Completed — Auto-Disbursed",
            "timestamp": datetime.now().strftime("%d %b %Y %H:%M"),
            "tx_hash": tx,
            "ecocash_ref": eco,
            "color": "success",
        })
    return jsonify({"success": True, "app_id": app_rec["id"],
                    "auto_approved": auto_approve, "status": status,
                    "ecocash_ref": eco, "interest_total": interest_total,
                    "monthly_payment": monthly_payment})



@app.route("/sme/<sme_id>/improvement-pdf")
def improvement_pdf(sme_id):
    """Generate Shona/Ndebele improvement plan PDF"""
    sme = next((s for s in ALL_SMES if s["id"] == sme_id), None)
    if not sme:
        return "SME not found", 404

    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
    from reportlab.lib.units import cm
    import io

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)

    TEAL = colors.HexColor("#0D7A5F")
    TEAL_L = colors.HexColor("#E1F5EE")
    DARK = colors.HexColor("#0D1117")
    GOLD = colors.HexColor("#C9952A")

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("title", parent=styles["Title"],
        fontSize=20, textColor=TEAL, spaceAfter=6)
    head_style = ParagraphStyle("head", parent=styles["Heading2"],
        fontSize=13, textColor=TEAL, spaceBefore=14, spaceAfter=6)
    body_style = ParagraphStyle("body", parent=styles["Normal"],
        fontSize=11, leading=16, spaceAfter=6)
    shona_style = ParagraphStyle("shona", parent=styles["Normal"],
        fontSize=12, leading=18, textColor=colors.HexColor("#1D9E75"),
        fontName="Helvetica-BoldOblique", spaceAfter=8)

    story = []

    # Header
    story.append(Paragraph("ZimScore — Chikamu Chekugadzirisa", title_style))
    story.append(Paragraph("Improvement Plan · Chirongwa Chekuwandisa Score Yako", head_style))
    story.append(HRFlowable(width="100%", thickness=2, color=TEAL))
    story.append(Spacer(1, 0.3*cm))

    # SME details table
    data = [
        ["SME ID", sme["id"], "Score Yako / Your Score",
         str(sme["zimscore"]) + " / 850"],
        ["Zita / Name", sme["name"], "Tier",
         sme["tier"]],
        ["Bhizinesi / Business", sme["business"], "Limit yeKuroora",
         sme["loan_limit"]],
        ["Dunhu / Province", sme["province"], "Zuva / Date",
         datetime.now().strftime("%d %b %Y")],
    ]
    t = Table(data, colWidths=[3.5*cm, 5*cm, 4.5*cm, 4.5*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), TEAL_L),
        ("TEXTCOLOR", (0,0), (0,-1), TEAL),
        ("TEXTCOLOR", (2,0), (2,-1), TEAL),
        ("FONTNAME", (0,0), (-1,-1), "Helvetica"),
        ("FONTSIZE", (0,0), (-1,-1), 9),
        ("FONTNAME", (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTNAME", (2,0), (2,-1), "Helvetica-Bold"),
        ("GRID", (0,0), (-1,-1), 0.5, TEAL),
        ("ROWBACKGROUNDS", (0,0), (-1,-1), [TEAL_L, colors.white]),
        ("PADDING", (0,0), (-1,-1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.5*cm))

    # Build tips
    tips = []
    if sme["zimra_score"] < 75:
        tips.append({
            "en": "File your VAT return on time for the next 3 months",
            "sn": "Ipa VAT yako panguva chete mwedzi mitatu inotevera",
            "nd": "Bhadala i-VAT yakho ngesikhathi ezinyangeni ezintathu ezilandelayo",
            "impact": "+35 pts",
            "why_en": "Consistency is the #1 scoring factor. Regular small filings beat occasional large ones.",
            "why_sn": "Kuita zvinhu nguva dzose ndiko kunosimudzira score yako zvikuru.",
        })
    if sme["ecocash_score"] < 70:
        tips.append({
            "en": "Keep at least 20% of your EcoCash inflows unspent each month",
            "sn": "Siya nhumbi dzako dzeEcoCash 20% dzishandiswe mwedzi wose",
            "nd": "Shiya okungenayo kwe-EcoCash kwakho kwangaphezu kuka-20% ungakhiphi",
            "impact": "+28 pts",
            "why_en": "A healthy inflow-to-outflow ratio signals strong cash management.",
            "why_sn": "Kuratidzа kuti iwe mubatani wemari kunobatsira kuwana chikwereti.",
        })
    if sme["zesa_score"] < 70:
        tips.append({
            "en": "Avoid ZESA disconnections for the next 6 months",
            "sn": "Ramba uchipеdza mari yeZESA nguva yose mwedzi matanhatu",
            "nd": "Gwema ukukhishwa kukagesi e-ZESA ezinyangeni eziyisithupha",
            "impact": "+20 pts",
            "why_en": "Uninterrupted utility service is a strong business stability signal.",
            "why_sn": "Kubhadhara magetsi nguva dzose kunoratidza kuti bhizinesi rako rakasimba.",
        })
    if not tips:
        tips.append({
            "en": "Maintain your excellent behaviour — your score is strong",
            "sn": "Ramba uchiita zvakanaka — score yako yakanaka zvikuru",
            "nd": "Qhubeka nezenzo zakho ezinhle — isikhala sakho sikhulu",
            "impact": "Stable",
            "why_en": "Your ZimScore is above 750. You qualify for Tier 1 pre-approved loans.",
            "why_sn": "ZimScore yako iri pamusoro pa-750. Unokodzera kuwana chikwereti cheTier 1.",
        })

    story.append(Paragraph("Zvinhu Zvitatu Zvekugadzirisa / Three Actions", head_style))
    story.append(Paragraph(
        "Ita zvinhu izvi mwedzi makumi mapfumbamwe (90 mazuva) score yako ichakwira. "
        "Do these three things in 90 days and your score will improve significantly.",
        body_style))
    story.append(Spacer(1, 0.3*cm))

    for i, tip in enumerate(tips[:3], 1):
        story.append(Paragraph(f"Chirongwa {i} / Action {i}  →  {tip['impact']}", head_style))
        story.append(Paragraph(f"🇿🇼 Shona: {tip['sn']}", shona_style))
        story.append(Paragraph(f"🇿🇼 Ndebele: {tip['nd']}", shona_style))
        story.append(Paragraph(f"English: {tip['en']}", body_style))
        story.append(Paragraph(f"Sei? / Why? {tip['why_en']}", body_style))
        story.append(Paragraph(f"Chikonzero: {tip.get('why_sn','')}", body_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
        story.append(Spacer(1, 0.2*cm))

    # Footer
    story.append(Spacer(1, 0.5*cm))
    story.append(HRFlowable(width="100%", thickness=1, color=TEAL))
    story.append(Paragraph(
        f"ZimScore BlaqTech 2026 · ID: {sme['id']} · "
        f"Generated: {datetime.now().strftime('%d %b %Y %H:%M')} · "
        "Scan QR on your score card to verify on Hedera Hashgraph",
        ParagraphStyle("footer", parent=styles["Normal"],
                       fontSize=8, textColor=colors.grey, alignment=1)))

    doc.build(story)
    buf.seek(0)

    from flask import send_file
    return send_file(buf, mimetype="application/pdf",
                     as_attachment=True,
                     download_name=f"ZimScore_Plan_{sme_id}_{datetime.now().strftime('%Y%m%d')}.pdf")

@app.route("/api/pool-stats/<pool_id>")
def api_pool_stats(pool_id):
    pool = next((p for p in ZIMPOOL_DATA if p["id"] == pool_id), None)
    if not pool:
        return jsonify({"error": "not found"}), 404
    return jsonify({
        "funded": pool["funded"],
        "target": pool["target"],
        "remaining": pool["remaining"],
        "fill_pct": pool["fill_pct"],
        "status": pool["status"],
    })

@app.route("/api/fund-transfers")
def api_fund_transfers():
    return jsonify(FUND_TRANSFERS)

@app.route("/api/loan-applications")
def api_loan_applications():
    return jsonify(LOAN_APPLICATIONS)


# ─── ZK Reputation + Soulbound Token Routes ──────────────────────────────────

import hashlib
import time

def generate_zk_proof(sme, threshold):
    """
    Simulates a ZK-SNARK proof generation.
    In production: Circom circuit + snarkjs would generate a real proof.
    The proof proves score >= threshold WITHOUT revealing the actual score
    or any underlying data (ZIMRA/ZESA/EcoCash records).
    """
    r = random.Random(hash(sme["id"] + str(threshold)))

    # Simulate proof components
    proof_hash = hashlib.sha256(
        f"{sme['id']}-{threshold}-{sme['zimscore']}-BLAQTECH2026".encode()
    ).hexdigest()

    # Public signals — what the verifier DOES see
    public_signals = {
        "threshold_met": sme["zimscore"] >= threshold,
        "threshold": threshold,
        "proof_timestamp": int(time.time()),
        "issuer": "ZimScore-BlaqTech-2026",
        "circuit_version": "v1.2.0",
    }

    # What stays PRIVATE (zero-knowledge — never revealed)
    private_inputs = [
        "Actual ZimScore value",
        "ZIMRA filing records",
        "ZESA account history",
        "EcoCash transaction volume",
        "Individual factor weights",
    ]

    # Simulate proof components (A, B, C points on elliptic curve)
    proof = {
        "pi_a": [f"0x{r.randint(0,2**64):016x}", f"0x{r.randint(0,2**64):016x}"],
        "pi_b": [[f"0x{r.randint(0,2**64):016x}", f"0x{r.randint(0,2**64):016x}"],
                 [f"0x{r.randint(0,2**64):016x}", f"0x{r.randint(0,2**64):016x}"]],
        "pi_c": [f"0x{r.randint(0,2**64):016x}", f"0x{r.randint(0,2**64):016x}"],
        "protocol": "groth16",
        "curve": "bn128",
    }

    return {
        "proof_hash": proof_hash[:32],
        "public_signals": public_signals,
        "private_inputs": private_inputs,
        "proof": proof,
        "verified": sme["zimscore"] >= threshold,
    }

def generate_sbt(sme, threshold):
    """
    Generates a Soulbound Token representing verified reputation.
    SBTs are non-transferable — bound to the SME's identity permanently.
    Works across DeFa, Ozean, Gate, and any future ZimScore partner.
    """
    r = random.Random(hash(sme["id"] + "SBT"))
    token_id = f"SBT-ZW-{sme['id']}-{threshold}"
    contract_addr = "0x" + hashlib.sha256(token_id.encode()).hexdigest()[:40]
    tx_hash = "0x" + "".join([r.choice("abcdef0123456789") for _ in range(64)])

    if sme["zimscore"] >= 750:
        tier, color, perks = "Gold", "#F0B429", [
            "Pre-approved up to $10,000 on all partner platforms",
            "Skip application queues at SMEDCO & ZAMFI",
            "Eligible for ZimPool Tier 1 pools",
            "Gate Exchange KYC bypass for ZimPool products",
            "DeFa Protocol instant onboarding",
        ]
    elif sme["zimscore"] >= 650:
        tier, color, perks = "Silver", "#9E9E9E", [
            "Pre-approved up to $5,000 on partner platforms",
            "Eligible for ZimPool Tier 2 pools",
            "Standard onboarding at SMEDCO & ZAMFI",
            "DeFa Protocol eligible",
        ]
    elif sme["zimscore"] >= 550:
        tier, color, perks = "Bronze", "#CD7F32", [
            "Eligible for micro-loan products",
            "ZimPool Tier 3 access",
            "ZAMFI Women's Fund eligible",
        ]
    else:
        tier, color, perks = "Pending", "#666666", [
            "Complete 90-day improvement plan to unlock",
        ]

    return {
        "token_id": token_id,
        "contract_address": contract_addr,
        "tx_hash": tx_hash[:42],
        "tier": tier,
        "color": color,
        "perks": perks,
        "non_transferable": True,
        "chain": "Hedera Hashgraph",
        "issued_to": sme["id"],
        "issued_at": datetime.now().strftime("%d %b %Y %H:%M"),
        "compatible_with": ["ZimPool Protocol", "DeFa Protocol",
                            "Ozean RWA", "Gate Exchange", "SMEDCO", "ZAMFI"],
    }

@app.route("/zkproof")
def zkproof_home():
    """ZK Proof dashboard — shows all SMEs and their proof status"""
    smes_with_status = []
    for sme in ALL_SMES[:20]:
        r = random.Random(hash(sme["id"]) + 99)
        sbt = generate_sbt(sme, 550)
        smes_with_status.append({**sme, "sbt_tier": sbt["tier"], "sbt_color": sbt["color"]})
    return render_template("zkproof_home.html", smes=smes_with_status)

@app.route("/zkproof/generate/<sme_id>")
def zkproof_generate(sme_id):
    """Generate ZK proof + SBT for a specific SME"""
    sme = next((s for s in ALL_SMES if s["id"] == sme_id), None)
    if not sme:
        return "SME not found", 404

    threshold = int(request.args.get("threshold", 550))
    zk = generate_zk_proof(sme, threshold)
    sbt = generate_sbt(sme, threshold)

    thresholds = [
        {"value": 550, "label": "Tier 3 — Micro-loan eligible"},
        {"value": 650, "label": "Tier 2 — Standard loan eligible"},
        {"value": 750, "label": "Tier 1 — Pre-approved"},
    ]

    return render_template("zkproof_detail.html",
                           sme=sme, zk=zk, sbt=sbt,
                           threshold=threshold,
                           thresholds=thresholds)

@app.route("/zkproof/verify/<proof_hash>")
def zkproof_verify(proof_hash):
    """Public verification endpoint — simulates what a lender does"""
    # Any lender queries this endpoint with just the proof hash
    # They learn ONLY: did this SME meet the threshold? Yes or No.
    # They learn NOTHING about the actual score or underlying data.
    verified = not proof_hash.startswith("0")  # demo logic
    return render_template("zkproof_verify.html",
                           proof_hash=proof_hash, verified=verified)
