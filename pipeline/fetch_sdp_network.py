"""
Fetch every Independent Facilitator listed on The SDP Network's public directory
(https://www.thecasdpnetwork.org/independent-facilitators/) and save an extract
to pipeline/data/sdp_network_extract.json.

How the site works (all public, no login):
  1. The search page calls a JSON endpoint
       /api/s4s-advanced-search/directory-search/get-list?searchParams={...}
     which returns name, organisation, ZIP, phone, email, rate and a short bio
     for 50 facilitators a page (534 listed on 2026-12-11).
  2. Each profile page  /independent-facilitators/?id=<id>  is plain server-
     rendered HTML with the full bio, Languages Supported, Services Provided,
     Regional Centers, Qualifications and "IF trained" date.

We fetch politely (one request at a time, a pause between each).  For every
profile we keep:
  * the structured fields (name, org, ZIP, contact, languages, services, RC,
    trained date, rate),
  * the FULL profile text (bio + qualifications + notes), so the scorer can run
    every pattern over everything the person actually wrote, and
  * every external link the facilitator put on their own profile (their website
    and any social links), minus the directory operator's own footer links.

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
HEADERS = {"User-Agent": "learnability-if-map/0.2 (public directory research)", "Accept": "application/json, text/html"}
PAUSE = 0.7  # seconds between requests

HEADS = ["Languages Supported", "Services Provided", "Regional Centers",
         "Qualifications, training and certificates", "Independent facilitator trained:",
         "Contact now", "Add to shortlist", "Additional information"]
SERVICES = ["Ongoing Independent Facilitation", "Spending Plan Development", "Individual Budget Support",
            "Individual Program Plan (IPP)", "Person Centered Plan (PCP) Development"]

# Links that belong to the directory / its operator (PPL), not to the facilitator.
OPERATOR_DOMAINS = ("thecasdpnetwork.org", "pplfirst.com", "publicpartnerships.com",
                    "userway.org", "s4shosting.com", "wixsite.com/thecasdpnetwork")
OPERATOR_LINK_BITS = ("facebook.com/publicpartnerships", "youtube.com/channel/ucawqw9ao1hduzd")


def list_all(session):
    items, page = [], 1
    while True:
        params = {"searchTab": "directorySearchTab", "templateId": TEMPLATE_ID, "searchText": "",
                  "sortOption": "Rank;asc", "pageNumber": page, "pageSize": 50, "categories": []}
        r = session.get(LIST_API, params={"searchParams": json.dumps(params)}, headers=HEADERS, timeout=30)
        v = json.loads(r.content.decode("utf-8-sig"))["value"]
        items += v["pageItems"]
        if page >= v["totalPages"]:
            return items, v["totalItems"]
        page += 1
        time.sleep(PAUSE)


def external_links(main):
    out = []
    for link in main.find_all("a"):
        href = (link.get("href") or "").strip()
        if not href.lower().startswith("http"):
            continue
        low = href.lower()
        netloc = urlsplit(href).netloc.lower()
        if any(d in netloc for d in OPERATOR_DOMAINS):
            continue
        if any(b in low for b in OPERATOR_LINK_BITS):
            continue
        label = link.get_text(" ", strip=True)[:40]
        out.append({"url": href, "label": label})
    # de-dup by url, keep first label
    seen, uniq = set(), []
    for l in out:
        if l["url"] in seen:
            continue
        seen.add(l["url"])
        uniq.append(l)
    return uniq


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

    rc_lines = S.get("Regional Centers", [])
    rcs = [x for x in rc_lines if x in C.REGIONAL_CENTERS]
    extra = [x for x in rc_lines if x not in C.REGIONAL_CENTERS]
    services = [x for x in S.get("Services Provided", []) if x in SERVICES]
    langs = [x for x in S.get("Languages Supported", []) if len(x) < 30]
    quals = " ".join(S.get("Qualifications, training and certificates", []))
    trained_lines = S.get("Independent facilitator trained:", [])
    trained = next((x for x in trained_lines if re.search(r"\d{1,2}/\d{1,2}/\d{4}", x)), "")
    notes = " | ".join(dict.fromkeys(x for x in extra + trained_lines if x != trained))

    # FULL searchable text: everything the person wrote about themselves.
    full = " \n ".join(x for x in [bio, quals, notes, item.get("cost") or ""] if x)
    full = re.sub(r"\s+", " ", full).strip()[:6000]

    links = external_links(main)
    web = next((l["url"].rstrip("/") for l in links), "")  # first personal link as the "website"

    return {"id": item["id"], "name": name, "org": (item.get("organizationName") or "").strip(),
            "zip": (item.get("postcode") or "").strip(), "cost": item.get("cost") or "",
            "phone": item.get("phone") or "", "email": item.get("email") or "", "web": web,
            "links": links, "langs": langs, "services": services, "rcs": rcs, "trained": trained,
            "plen": len(bio) + len(quals), "bio": bio[:200], "full": full}


def main():
    s = requests.Session()
    items, total = list_all(s)
    print(f"{len(items)} of {total} listed", flush=True)
    recs = []
    for i, it in enumerate(items, 1):
        try:
            r = s.get(BASE + "/independent-facilitators/", params={"id": it["id"]}, headers=HEADERS, timeout=30)
            recs.append(extract(it, r.text))
        except Exception as e:
            print(f"  ! {i} {it.get('name')}: {type(e).__name__}", flush=True)
        if i % 25 == 0:
            print(f"  {i}/{len(items)}", flush=True)
        time.sleep(PAUSE)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    meta = {"source": C.SOURCES["sdp_network"]["url"], "fetched": datetime.date.today().isoformat(),
            "total": total, "method": "Live fetch: list API + each public profile page (full text + links)."}
    json.dump({"meta": meta, "records": recs}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("wrote", OUT, "-", len(recs), "records", flush=True)


if __name__ == "__main__":
    main()
