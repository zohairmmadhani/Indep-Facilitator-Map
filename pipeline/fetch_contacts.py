"""
Look for extra contact details on each facilitator's OWN website.

  input : web/data/facilitators.json   (made by build.py)
  output: pipeline/data/site_contacts.json   {website: {"emails": [...], "phones": [...]}}

Only sites the facilitator linked on their public directory profile are read
(home page plus /contact and /about). Social networks are skipped.
Run:  python pipeline/fetch_contacts.py   then   python pipeline/build.py
"""
import concurrent.futures, json, os, re, sys
from urllib.parse import urljoin, urlparse

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "web", "data", "facilitators.json")
OUT = os.path.join(ROOT, "pipeline", "data", "site_contacts.json")
SKIP = ("facebook.", "fb.com", "instagram.", "linkedin.", "youtube.", "youtu.be", "tiktok.", "twitter.", "x.com",
        "yelp.", "linktr.ee", "calendly.", "threads.net", "nextdoor.", "google.", "thecasdpnetwork.org", "psychologytoday.")
PAGES = ["", "contact", "contact-us", "about"]
UA = {"User-Agent": "Mozilla/5.0 (compatible; directory-contact-check)"}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
TEL = re.compile(r'href=["\']tel:([^"\']+)', re.I)
BAD = re.compile(r"\.(png|jpe?g|gif|svg|webp|css|js)$|example\.|sentry|wixpress|godaddy|domain\.com|yourname|email\.com|dominio\.|mysite\.|@2x|squarespace|wordpress", re.I)


def read(site):
    emails, phones = [], []
    base = site if site.endswith("/") else site + "/"
    for page in PAGES:
        try:
            r = requests.get(urljoin(base, page), headers=UA, timeout=12)
        except requests.RequestException:
            if not page:
                return None            # home page unreachable: give up on this site
            continue
        if r.status_code != 200 or "html" not in r.headers.get("content-type", ""):
            continue
        html = r.text[:600_000]
        for e in EMAIL.findall(html):
            e = e.lower().strip(".")
            if not BAD.search(e) and e not in emails:
                emails.append(e)
        for t in TEL.findall(html):
            d = re.sub(r"\D", "", t)[-10:]
            if len(d) == 10 and d not in phones:
                phones.append(d)
    return {"emails": emails[:6], "phones": phones[:4]}


def main():
    recs = json.load(open(SRC, encoding="utf-8"))
    sites = sorted({x["web"].rstrip("/") for x in recs
                    if x.get("web", "").startswith("http") and not any(s in urlparse(x["web"]).netloc.lower() for s in SKIP)})
    out = {}
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        for site, res in zip(sites, ex.map(read, sites)):
            if res is None:
                print("unreachable:", site, file=sys.stderr)
            else:
                out[site] = res
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1, sort_keys=True)
    print(f"{len(out)} of {len(sites)} sites read · {sum(1 for v in out.values() if v['emails'])} with an email · "
          f"{sum(1 for v in out.values() if v['phones'])} with a phone")


if __name__ == "__main__":
    main()
