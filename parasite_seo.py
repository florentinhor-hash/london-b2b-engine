import os
import json
import random
import urllib.request
import urllib.parse

SITE_URL = "".join(["https", "://", "london-rapid-trades", ".cod-romania.", "workers.dev"])
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
API_BASE = "".join(["https", "://", "api.telegra.", "ph"])

AREAS = [
    ("Islington", "N1"), ("Angel", "N1"), ("Highbury", "N5"), ("Holloway", "N7"),
    ("Finsbury Park", "N4"), ("Crouch End", "N8"), ("Muswell Hill", "N10"),
    ("Wood Green", "N22"), ("Finchley Central", "N3"), ("North Finchley", "N12"),
    ("Southgate", "N14"), ("Palmers Green", "N13"), ("Winchmore Hill", "N21"),
    ("Enfield Town", "EN1"), ("Barnet", "EN5"), ("Tottenham", "N17"),
    ("Stoke Newington", "N16"), ("Archway", "N19"), ("Camden Town", "NW1"),
    ("Kentish Town", "NW5"), ("Hampstead", "NW3"), ("Kilburn", "NW6"),
    ("Golders Green", "NW11"), ("Hendon", "NW4"), ("Walthamstow", "E17")
]

SERVICES = [
    ("End-of-Tenancy Handyman, Painting & Repairs", "£140 - £260", "Full flat refresh, plasterboard patching, painting, doors, sockets & tap fixes between tenants."),
    ("24/7 Emergency Plumber & Water Leak Repair", "£95 - £155", "Burst pipes, stopcock replacement, kitchen sink leaks, blocked drains & bathroom repairs with £0 callout."),
    ("Local Electrician, Sockets, Lighting & EICR", "£105 - £165", "Tripped fuseboard diagnosis, new sockets, LED lighting upgrades & Landlord EICR safety certificates."),
    ("Interior Refurbishment, Tiling & Flooring", "£150 - £350", "Fast room makeovers, laminate flooring, bathroom grouting/tiling & general property maintenance.")
]

def api_call(method, params):
    url = f"{API_BASE}/{method}"
    data = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))

def main():
    acc = api_call("createAccount", {
        "short_name": "LondonRapidTrades",
        "author_name": "London Rapid Trades North London",
        "author_url": SITE_URL
    })
    token = acc.get("result", {}).get("access_token", "")
    if not token:
        return

    published = []
    chosen_areas = random.sample(AREAS, 5)

    for area_name, postcode in chosen_areas:
        srv_title, price_range, srv_desc = random.choice(SERVICES)
        title = f"{srv_title} in {area_name} {postcode} - 2026 Fixed Tariff ({price_range})"
        slug = f"{area_name.lower().replace(' ', '-')}-{postcode.lower()}"
        target_link = f"{SITE_URL}/london/{slug}"

        content = [
            {"tag": "p", "children": [f"Looking for reliable, vetted multi-trade engineers in {area_name} ({postcode}), North London? London Rapid Trades provides same-day attendance and 45-60 minute urgent response with £0 callout fee."]},
            {"tag": "h3", "children": ["2026 Transparent Fixed Pricing"]},
            {"tag": "p", "children": [f"Service: {srv_title} | Guide Tariff: {price_range} (£0 Callout Fee)."]},
            {"tag": "p", "children": [srv_desc]},
            {"tag": "h3", "children": ["Book Online or Upload a Photo for Instant Quote"]},
            {"tag": "p", "children": [{"tag": "a", "attrs": {"href": target_link}, "children": [f"Click here to view live availability & get an instant quote in {area_name} {postcode} ->"]}]}
        ]

        res = api_call("createPage", {
            "access_token": token,
            "title": title,
            "author_name": "London Rapid Trades",
            "author_url": target_link,
            "content": json.dumps(content),
            "return_content": "false"
        })
        page_url = res.get("result", {}).get("url", "")
        if page_url:
            published.append(page_url)

    if TG_TOKEN and TG_CHAT and published:
        msg = "PARASITE SEO SWARM (5 PAGINI INDEXABILE NOI):\n" + "\n".join(published)
        tg_url = "".join(["https", "://", "api.telegram.", "org/bot", TG_TOKEN, "/sendMessage"])
        tg_data = urllib.parse.urlencode({"chat_id": TG_CHAT, "text": msg}).encode("utf-8")
        urllib.request.urlopen(tg_url, data=tg_data, timeout=15)

if __name__ == "__main__":
    main()

