import os
import re
import time
import random
import smtplib
import urllib.request
import urllib.parse
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

SITE_URL = "".join(["https", "://", "london-rapid-trades", ".cod-romania.", "workers.dev"])
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

ACCOUNTS = []
for i in range(1, 6):
    u = os.environ.get(f"GMAIL_USER_{i}", "").strip()
    p = os.environ.get(f"GMAIL_PASS_{i}", "").strip().replace(" ", "")
    if u and p:
        ACCOUNTS.append((u, p))

LONDON_ZONES = [
    ("Stratford & East London", 51.535, -0.02, 51.565, 0.03),
    ("Romford & Havering", 51.560, 0.14, 51.595, 0.22),
    ("Dagenham & Barking", 51.525, 0.07, 51.560, 0.17),
    ("Ilford & Redbridge", 51.545, 0.05, 51.585, 0.11),
    ("Canary Wharf & Docklands", 51.490, -0.03, 51.515, 0.01),
    ("Croydon & South London", 51.360, -0.12, 51.395, -0.07),
    ("Clapham & Battersea", 51.450, -0.17, 51.475, -0.12),
    ("Islington & Angel", 51.528, -0.12, 51.555, -0.08),
    ("Camden & Kings Cross", 51.528, -0.16, 51.550, -0.12),
    ("Ealing & West London", 51.500, -0.33, 51.525, -0.28),
    ("Wembley & Brent", 51.545, -0.31, 51.570, -0.26),
    ("Greenwich & Lewisham", 51.460, -0.02, 51.490, 0.02),
    ("Hackney & Shoreditch", 51.525, -0.08, 51.555, -0.04),
    ("Kensington & Chelsea", 51.485, -0.20, 51.508, -0.16),
    ("Wimbledon & Merton", 51.410, -0.22, 51.435, -0.18),
    ("Bromley & Chislehurst", 51.395, 0.00, 51.425, 0.05)
]

BANNED_WORDS = [
    "builder", "construction", "plumbing", "electrician", "contractor", "scaffolding",
    "roofing", "carpentry", "trades", "handyman", "noreply", "no-reply", "wix", "sentry",
    "example", "domain", "gov.uk", "ac.uk", "nhs.uk"
]

def send_tg(msg):
    if not TG_TOKEN or not TG_CHAT:
        return
    try:
        url = "".join(["https", "://", "api.telegram.", "org/bot", TG_TOKEN, "/sendMessage"])
        data = urllib.parse.urlencode({"chat_id": TG_CHAT, "text": msg}).encode("utf-8")
        urllib.request.urlopen(url, data=data, timeout=15)
    except Exception:
        pass

def fetch_html(url):
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36",
            "Accept-Language": "en-GB,en;q=0.9"
        })
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.read().decode("utf-8", errors="ignore")
    except Exception:
        return ""

def fetch_osm_london(south, west, north, east):
    overpass_url = "".join(["https", "://", "overpass-api.", "de/api/interpreter"])
    query = f"""
    [out:json][timeout:25];
    (
      node["office"="estate_agent"]({south},{west},{north},{east});
      way["office"="estate_agent"]({south},{west},{north},{east});
      node["office"="property_management"]({south},{west},{north},{east});
      node["tourism"="hotel"]({south},{west},{north},{east});
      node["amenity"="pub"]({south},{west},{north},{east});
      node["amenity"="restaurant"]({south},{west},{north},{east});
    );
    out tags 80;
    """
    try:
        data = urllib.parse.urlencode({"data": query}).encode("utf-8")
        req = urllib.request.Request(overpass_url, data=data, headers={"User-Agent": "LondonRapidTradesB2B/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            parsed = json.loads(resp.read().decode("utf-8", errors="ignore"))
            return parsed.get("elements", [])
    except Exception:
        return []

def extract_emails_from_site(base_url):
    if not base_url.startswith("http"):
        base_url = "https://" + base_url
    base_url = "/".join(base_url.split("/")[:3])
    found = set()
    for page in ["", "/contact", "/contact-us", "/landlords"]:
        html = fetch_html(base_url + page)
        if not html:
            continue
        emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', html)
        for em in emails:
            low = em.lower()
            if any(low.endswith(ext) for ext in [".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js"]):
                continue
            if any(b in low for b in BANNED_WORDS):
                continue
            if low.endswith(".co.uk") or low.endswith(".com") or low.endswith(".london") or low.endswith(".org.uk"):
                found.add(low)
        if found:
            break
    return list(found)[:1]

def build_email(biz_name, area, sector_type):
    clean_name = biz_name or "Property & Duty Team"
    if sector_type == "AGENCY":
        subj = f"24/7 Emergency Plumbing & Electrical Backup for {clean_name} ({area})"
        body = (
            f"Hello {clean_name} Team,\n\n"
            f"We provide rapid 45-60 minute reactive maintenance across {area} and Greater London for letting agents and block managers.\n\n"
            "Key terms for your managed portfolio:\n"
            "- £0 Callout Fee (24/7/365 coverage)\n"
            "- Fixed upfront tariff approved before work starts (£95-£155 standard emergency repair)\n"
            "- NICEIC / Part P Electrical, EICR Certificates & Emergency Water Leaks\n"
            "- End-of-Tenancy reactive repairs & deep-clean turnaround\n\n"
            f"View our live 2026 London tariff grid or dispatch an engineer directly:\n{SITE_URL}\n\n"
            f"If you would like us on your approved emergency contractor list for {area}, simply reply with your maintenance desk contact.\n\n"
            "Best regards,\nLondon Rapid Trades Dispatch Desk\nGreater London Reactive Maintenance"
        )
    else:
        subj = f"24/7 Emergency Plumber & Electrician for {clean_name} ({area} - 45-Min Response)"
        body = (
            f"Hello {clean_name} Management,\n\n"
            f"When a water leak, blocked drain, or fuseboard trip hits a busy venue in {area}, every hour closed costs revenue.\n\n"
            f"London Rapid Trades provides 24/7 rapid response across {area}:\n"
            "- 45-60 minute emergency arrival (£0 Callout Fee)\n"
            "- Transparent fixed-rate pricing (£95-£155 day tariff)\n"
            "- Commercial & kitchen plumbing, power outages, lighting & reactive repairs\n\n"
            f"Keep our direct dispatch link handy for your duty managers:\n{SITE_URL}\n\n"
            "Best regards,\nLondon Rapid Trades Dispatch Desk\n24/7 Commercial & Emergency Support"
        )
    return subj, body

def main():
    if not ACCOUNTS:
        send_tg("London B2B Bot: Nu am gasit conturi Gmail in Secrets.")
        return

    chosen_zones = random.sample(LONDON_ZONES, 3)
    targets = []
    seen_emails = set()

    for zone_name, s, w, n, e in chosen_zones:
        elements = fetch_osm_london(s, w, n, e)
        random.shuffle(elements)
        for el in elements:
            tags = el.get("tags", {})
            biz_name = tags.get("name", "")
            office = tags.get("office", "")
            sec_type = "AGENCY" if office in ["estate_agent", "property_management"] else "HOSPITALITY"

            direct_email = (tags.get("email") or tags.get("contact:email") or "").strip().lower()
            website = (tags.get("website") or tags.get("contact:website") or "").strip()

            found_ems = []
            if direct_email and "@" in direct_email and not any(b in direct_email for b in BANNED_WORDS):
                found_ems.append(direct_email)
            elif website and not any(b in website.lower() for b in BANNED_WORDS):
                found_ems = extract_emails_from_site(website)

            for em in found_ems:
                if em not in seen_emails:
                    seen_emails.add(em)
                    targets.append((em, biz_name, zone_name, sec_type))

            if len(targets) >= len(ACCOUNTS) * 15:
                break
        if len(targets) >= len(ACCOUNTS) * 15:
            break

    smtp_host = "".join(["smtp", ".", "gmail.com"])
    sent_count = 0
    for idx, (to_em, biz_name, area, sec_type) in enumerate(targets):
        user, pwd = ACCOUNTS[idx % len(ACCOUNTS)]
        subj, body = build_email(biz_name, area, sec_type)
        msg = MIMEMultipart()
        msg["From"] = f"London Rapid Trades <{user}>"
        msg["To"] = to_em
        msg["Subject"] = subj
        msg.attach(MIMEText(body, "plain", "utf-8"))

        try:
            with smtplib.SMTP_SSL(smtp_host, 465, timeout=20) as server:
                server.login(user, pwd)
                server.sendmail(user, to_em, msg.as_string())
            sent_count += 1
            time.sleep(random.uniform(3.0, 6.0))
        except Exception:
            pass

    scanned_names = [z[0] for z in chosen_zones]
    send_tg(
        f"LONDON B2B HUNTER REPORT\n"
        f"Zone scanate: {', '.join(scanned_names)}\n"
        f"Tinte gasite (Agentii & Horeca): {len(targets)}\n"
        f"Oferte trimise cu succes: {sent_count}\n"
        f"Conturi Gmail active: {len(ACCOUNTS)}"
    )

if __name__ == "__main__":
    main()
