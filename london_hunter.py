import os
import re
import time
import random
import smtplib
import urllib.request
import urllib.parse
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

LONDON_AREAS = [
    "Stratford E15", "Romford RM1", "Dagenham RM10", "Ilford IG1", "Canary Wharf E14",
    "Croydon CR0", "Clapham SW4", "Islington N1", "Camden NW1", "Ealing W5",
    "Wembley HA9", "Greenwich SE10", "Barking IG11", "Hackney E8", "Brixton SW2",
    "Kensington W8", "Wimbledon SW19", "Bromley BR1", "Kingston KT1", "Hounslow TW3",
    "Enfield EN1", "Lewisham SE13", "Woolwich SE18", "Walthamstow E17", "Tottenham N17",
    "Harrow HA1", "Uxbridge UB8", "Twickenham TW1", "Sutton SM1", "Bexleyheath DA6"
]

SECTORS = [
    ("letting agents estate agents property management", "AGENCY"),
    ("block management residential property", "AGENCY"),
    ("hotel pub restaurant hospitality", "HOSPITALITY")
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
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.read().decode("utf-8", errors="ignore")
    except Exception:
        return ""

def search_uk_targets(query):
    q = urllib.parse.quote_plus(query)
    ddg_url = "".join(["https", "://", "html.duckduckgo.", "com/html/?q=", q])
    html = fetch_html(ddg_url)
    links = re.findall(r'class="result__url" href="([^"]+)"', html)
    clean_urls = []
    for l in links:
        if "uddg=" in l:
            m = re.search(r'uddg=([^&]+)', l)
            if m:
                l = urllib.parse.unquote(m.group(1))
        if l.startswith("http") and not any(x in l.lower() for x in ["zoopla", "rightmove", "onthemarket", "yelp", "yell", "facebook", "linkedin", "instagram", "trustpilot", "tripadvisor", "gov.uk"]):
            base = "/".join(l.split("/")[:3])
            if base not in clean_urls:
                clean_urls.append(base)
    return clean_urls[:12]

def extract_emails_from_site(base_url):
    found = set()
    for page in ["", "/contact", "/contact-us", "/about", "/landlords"]:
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
    return list(found)[:2]

def build_email(to_email, area, sector_type):
    if sector_type == "AGENCY":
        subj = f"24/7 Emergency Plumbing & Electrical Backup for {area} Lettings (£0 Callout)"
        body = (
            "Hello Property Management Team,\n\n"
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
        subj = f"24/7 Emergency Plumber & Electrician for {area} Venues (45-Min Response)"
        body = (
            "Hello General Manager / Duty Team,\n\n"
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

    chosen_areas = random.sample(LONDON_AREAS, 4)
    targets = []
    seen_emails = set()

    for area in chosen_areas:
        sec_query, sec_type = random.choice(SECTORS)
        sites = search_uk_targets(f"{sec_query} {area} contact email")
        for s in sites:
            if any(b in s.lower() for b in BANNED_WORDS):
                continue
            ems = extract_emails_from_site(s)
            for em in ems:
                if em not in seen_emails:
                    seen_emails.add(em)
                    targets.append((em, area, sec_type))
            if len(targets) >= len(ACCOUNTS) * 25:
                break
        if len(targets) >= len(ACCOUNTS) * 25:
            break

    smtp_host = "".join(["smtp", ".", "gmail.com"])
    sent_count = 0
    errors = 0
    for idx, (to_em, area, sec_type) in enumerate(targets):
        user, pwd = ACCOUNTS[idx % len(ACCOUNTS)]
        subj, body = build_email(to_em, area, sec_type)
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
            time.sleep(random.uniform(4.0, 8.0))
        except Exception:
            errors += 1

    send_tg(
        f"LONDON B2B HUNTER REPORT\n"
        f"Zone scanate: {', '.join(chosen_areas)}\n"
        f"Tinte gasite (Agentii & Horeca): {len(targets)}\n"
        f"Oferte trimise cu succes: {sent_count}\n"
        f"Conturi Gmail active: {len(ACCOUNTS)}"
    )

if __name__ == "__main__":
    main()
