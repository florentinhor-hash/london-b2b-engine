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

MY_INBOX = "florinh407@gmail.com"
SITE_URL = "".join(["https", "://", "london-rapid-trades", ".cod-romania.", "workers.dev"])
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
NL = chr(10)

ACCOUNTS = []
for i in range(1, 6):
    u = os.environ.get(f"GMAIL_USER_{i}", "").strip()
    p = os.environ.get(f"GMAIL_PASS_{i}", "").strip().replace(" ", "")
    if u and p:
        ACCOUNTS.append((u, p))

LONDON_ZONES = [
    ("Islington & Angel N1", 51.532, -0.115, 51.552, -0.085),
    ("Enfield & Southgate N14 EN1", 51.625, -0.135, 51.665, -0.055),
    ("Barnet & Finchley N3 EN5", 51.595, -0.215, 51.655, -0.155),
    ("Tottenham & Wood Green N17 N22", 51.580, -0.125, 51.615, -0.060),
    ("Camden & Hampstead NW1 NW3", 51.535, -0.185, 51.565, -0.135),
    ("Wembley & Harrow HA1 HA9", 51.545, -0.350, 51.590, -0.275),
    ("Walthamstow & Chingford E17 E4", 51.575, -0.035, 51.635, 0.015),
    ("Hendon & Golders Green NW4 NW11", 51.565, -0.240, 51.600, -0.185)
]

BANNED_WORDS = [
    "builder", "construction", "plumbing", "electrician", "contractor", "scaffolding",
    "roofing", "carpentry", "trades", "handyman", "noreply", "no-reply", "wix", "sentry",
    "example", "domain", "gov.uk", "ac.uk", "nhs.uk"
]

def load_sent_history():
    try:
        if os.path.exists("sent_history.json"):
            with open("sent_history.json", "r", encoding="utf-8") as f:
                return set(json.load(f))
    except Exception:
        pass
    return set()

def save_sent_history(history_set):
    try:
        with open("sent_history.json", "w", encoding="utf-8") as f:
            json.dump(sorted(list(history_set)), f, indent=2)
    except Exception:
        pass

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
    out tags 90;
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
        subj = f"Multi-Trade Property Maintenance, Refurbishments & 24/7 Repairs - {clean_name} ({area})"
        lines = [
            f"Hello {clean_name} Team,",
            "",
            f"We provide a single-point Multi-Trade & Rapid Response service across {area} and North London for letting agents and block managers.",
            "",
            "One vetted local engineer handles both planned turnarounds and urgent callouts:",
            "- Interior Refurbishments & Handyman: Painting, plasterboard, flooring, doors, tiling & flat-pack assembly",
            "- Certified Electrical & EICR: Sockets, lighting upgrades, consumer units & Landlord Safety Certificates",
            "- Plumbing & Leaks: Tap/valve replacements, blocked drains, pipe repairs & bathroom fixes",
            "- End-of-Tenancy Turnaround: Fast all-in-one refresh between tenants (£0 Callout Fee)",
            "",
            "View our 2026 North London tariff grid or upload a photo for an instant fixed quote:",
            SITE_URL,
            "",
            f"If you have any upcoming property turnarounds or would like us on your approved contractor list for {area}, simply reply to this email.",
            "",
            "Best regards,",
            "London Rapid Trades Dispatch Desk",
            "North London Multi-Trade & Maintenance",
            "",
            "To opt out of future trade updates, simply reply STOP."
        ]
    else:
        subj = f"Venue Refurbishments, Electrical & Plumbing Support for {clean_name} ({area})"
        lines = [
            f"Hello {clean_name} Management,",
            "",
            f"Whether you need overnight interior touch-ups or rapid 45-minute emergency repairs in {area}, our North London multi-trade team keeps your venue running without disruption.",
            "",
            "Full commercial & hospitality coverage (£0 Callout Fee):",
            "- Interior Refresh & Repairs: Painting, tiling, carpentry, flooring & general venue maintenance",
            "- Certified Electrical: Lighting replacements, sockets, fuseboard faults & EICR testing",
            "- Commercial Plumbing: Kitchen & washroom leaks, blocked drains, taps & water pressure fixes",
            "",
            "Keep our direct dispatch & instant photo-quote link handy for your duty managers:",
            SITE_URL,
            "",
            "Best regards,",
            "London Rapid Trades Dispatch Desk",
            "North London Commercial & Emergency Support",
            "",
            "To opt out of future trade updates, simply reply STOP."
        ]
    return subj, NL.join(lines)

def main():
    if not ACCOUNTS:
        send_tg("London B2B Bot: Nu am gasit conturi Gmail in Secrets.")
        return

    history_emails = load_sent_history()
    chosen_zones = random.sample(LONDON_ZONES, 3)
    targets = []
    seen_emails = set(history_emails)
    max_targets = len(ACCOUNTS) * 15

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

            if len(targets) >= max_targets:
                break
        if len(targets) >= max_targets:
            break

    smtp_host = "".join(["smtp", ".", "gmail.com"])
    sent_count = 0

    for idx, (to_em, biz_name, area, sec_type) in enumerate(targets):
        user, pwd = ACCOUNTS[idx % len(ACCOUNTS)]
        subj, body = build_email(biz_name, area, sec_type)

        msg = MIMEMultipart()
        msg["From"] = f"London Rapid Trades <{user}>"
        msg["To"] = to_em
        if "@" in MY_INBOX:
            msg["Reply-To"] = MY_INBOX
        msg["Subject"] = subj
        msg.attach(MIMEText(body, "plain", "utf-8"))

        try:
            with smtplib.SMTP_SSL(smtp_host, 465, timeout=20) as server:
                server.login(user, pwd)
                server.sendmail(user, to_em, msg.as_string())
            sent_count += 1
            history_emails.add(to_em)
            time.sleep(random.uniform(3.0, 6.0))
        except Exception:
            pass

    save_sent_history(history_emails)
    scanned_names = [z[0] for z in chosen_zones]
    report_lines = [
        "LONDON B2B HUNTER REPORT (NORTH LONDON MULTI-TRADE)",
        f"Zone scanate: {', '.join(scanned_names)}",
        f"Tinte noi gasite: {len(targets)}",
        f"Oferte trimise cu succes: {sent_count}",
        f"Total firme unice in memorie: {len(history_emails)}"
    ]
    send_tg(NL.join(report_lines))

if __name__ == "__main__":
    main()
