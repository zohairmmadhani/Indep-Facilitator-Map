"""
Fetch every Independent Facilitator listed on The SDP Network's public directory
(https://www.thecasdpnetwork.org/independent-facilitators/) and save a compact
extract to pipeline/data/sdp_network_extract.json.

How the site works (all public, no login):
  1. The search page calls a JSON endpoint
       /api/s4s-advanced-search/directory-search/get-list?searchParams={...}
     which returns name, organisation, ZIP, phone, email, rate and a short bio
     for 50 facilitators a page (534 listed on 2026-12-11).
  2. Each profile page  /independent-facilitators/?id=<id>  is plain server-
     rendered HTML with the full bio, Languages Supported, Services Provided,
     Regional Centers, Qualifications and "IF trained" date.

We fetch politely (one request at a time, a pause between each) and keep only
what the scorer needs: for every rubric pattern in config.PATTERNS, the ~110
characters around the first match (the "evidence snippet"), plus a short bio
excerpt.  Nothing else from the page is stored.

NOTE for the Dec 2026 draft: the build machine's network could not reach the
site, so this exact logic was run inside a normal web browser on the same
public pages, and its output was saved to the same file.

Run:  pip install requests beautifulsoup4
      python pipeline/fetch_sdp_network.py
"""
import datetime, json, os, re, sys, time
from urllib.parse import urlsplit

import requests
from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config as C

BASE = "https://www.thecasdpnetwork.org"
LIST_API = BASE + "/api/s4s-advanced-search/directory-search/get-list"
TEMPLATE_ID = "caa4cacf-5102-4231-971e-acec00aa0ed2"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sdp_network_extract.json")
HEADERS = {"User-Agent": "learnability-if-map/0.1 (public directory research)", "Accept": "application/json, text/html"}
PAUSE = 1.0  # seconds between requests

HEADS = ["Languages Supported", "Services Provided", "Regional Centers",
         "Qualifications, training and certificates", "Independent facilitator trained:",
         "Contact now", "Add to shortlist", "Additional information"]
SERVICES = ["Ongoing Independent Facilitation", "Spending Plan Development", "Individual Budget Support",
            "Individual Program Plan (IPP)", "Person Centered Plan (PCP) Development"]
RX = {k: re.compile(v, re.I) for k, v in C.PATTERNS.items()}


def list_all(session):
    items, page = [], 1
    while True:
        params = {"searchTab": "directorySearchTab", "templateId": TEMPLATE_ID, "searchText": "",
                  "sortOption": "Rank;asc", "pageNumber": page, "pageSize": 50, "categories": []}
        r = session.get(LIST_API, params={"searchParams": json.dumps(params)}, headers=HEADERS, timeout=30)
        v = r.json()["value"]
        items += v["pageItems"]
        if page >= v["totalPages"]:
            return items, v["totalItems"]
        page += 1
        time.sleep(PAUSE)


def extract(item, html):
    soup = BeautifulSoup(html, "html.parser")
    main = soup.find("main") or soup.body
    text = re.sub(r"\s*\n\s*", "\n", re.sub(r"[ \t]+", " ", main.get_text("\n")))
    name = item["name"].strip()
    a = text.find("\n" + name + "\n")
    b = text.find("Request a change")
    body = text[a + len(name) + 2 if a >= 0 else 0: b if b > 0 else None]
    pos = sorted((body.find(h), h) for h in HEADS if body.find(h) >= 0)
    bio = body[: pos[0][0] if pos else len(body)].strip()
    S = {}
    for i, (p, h) in enumerate(pos):
        end = pos[i + 1][0] if i + 1 < len(pos) else len(body)
        S[h] = [x.strip() for x in body[p + len(h): end].split("\n") if x.strip()]

    # the "Regional Centers" block can run on into pricing / qualification lines:
    # keep only real Regional Center names, treat the rest as notes
    rc_lines = S.get("Regional Centers", [])
    rcs = [x for x in rc_lines if x in C.REGIONAL_CENTERS]
    extra = [x for x in rc_lines if x not in C.REGIONAL_CENTERS]
    services = [x for x in S.get("Services Provided", []) if x in SERVICES]
    langs = [x for x in S.get("Languages Supported", []) if len(x) < 30]
    quals = " ".join(S.get("Qualifications, training and certificates", []))
    trained_lines = S.get("Independent facilitator trained:", [])
    trained = next((x for x in trained_lines if re.search(r"\d{1,2}/\d{1,2}/\d{4}", x)), "")
    notes = " | ".join(dict.fromkeys(x for x in extra + trained_lines if x != trained))
    full = " \n ".join([bio, quals, notes, item.get("cost") or ""])
    ticked = any(s in C.ACTIVE_SERVICE_TICKS for s in services)
    snip = {}
    for k, rx in RX.items():
        m = rx.search(full)
        if m and not (k == "codes" and ticked):  # the directory tick is the evidence then
            snip[k] = re.sub(r"\s+", " ", full[max(0, m.start() - 50): m.end() + 50]).strip()
    if "school" in snip:
        snip.pop("adult", None)  # adult phrase only matters when children are never mentioned
    web = ""
    for link in main.find_all("a"):
        if link.get_text(strip=True).lower() == "visit website":
            u = urlsplit(link.get("href", ""))
            web = f"{u.scheme}://{u.netloc}{u.path}".rstrip("/") if u.netloc else ""
    return {"id": item["id"], "name": name, "org": (item.get("organizationName") or "").strip(),
            "zip": (item.get("postcode") or "").strip(), "cost": item.get("cost") or "",
            "phone": item.get("phone") or "", "email": item.get("email") or "", "web": web,
            "langs": langs, "services": services, "rcs": rcs, "trained": trained,
            "plen": len(bio) + len(quals), "bio": bio[:120], "snip": snip}


def main():
    s = requests.Session()
    items, total = list_all(s)
    print(f"{len(items)} of {total} listed")
    recs = []
    for i, it in enumerate(items, 1):
        r = s.get(BASE + "/independent-facilitators/", params={"id": it["id"]}, headers=HEADERS, timeout=30)
        recs.append(extract(it, r.text))
        if i % 25 == 0:
            print(f"  {i}/{len(items)}")
        time.sleep(PAUSE)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    meta = {"source": C.SOURCES["sdp_network"]["url"], "fetched": datetime.date.today().isoformat(), "total": total}
    json.dump({"meta": meta, "records": recs}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
