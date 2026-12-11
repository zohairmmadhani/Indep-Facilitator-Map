"""
Turn the compact rows captured in the browser into pipeline/data/sdp_network_extract.json,
the same shape fetch_sdp_network.py writes, and tidy obvious junk on the way.

Why this exists: the machine that built the draft could not reach thecasdpnetwork.org
directly, so the same extraction logic ran inside a normal browser tab and the rows were
copied out as JSON lines (one per directory listing). Each row is:

  [id, name, org, zip, cost, phone, email, web, "lang;lang", svcBits, rcIndexes,
   trained, profileLength, bio120, snippets]

  svcBits   = 5 characters, 1/0, in this order: Ongoing Independent Facilitation,
              Spending Plan Development, Individual Budget Support,
              Individual Program Plan (IPP), Person Centered Plan (PCP) Development
  rcIndexes = positions in the alphabetical list of the 21 regional centers

Run:  python pipeline/convert_browser_extract.py <folder with c*.jsonl>
"""
import glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config as C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "pipeline", "data", "sdp_network_extract.json")

SERVICES = ["Ongoing Independent Facilitation", "Spending Plan Development", "Individual Budget Support",
            "Individual Program Plan (IPP)", "Person Centered Plan (PCP) Development"]
RC_LIST = sorted(C.REGIONAL_CENTERS)  # alphabetical, matches the browser export
LANGS = {"English", "Spanish", "Vietnamese", "Korean", "Mandarin", "Cantonese", "Chinese", "Armenian",
         "Tagalog", "Japanese", "Farsi", "Persian", "Arabic", "Russian", "Hindi", "Punjabi", "Urdu",
         "Portuguese", "French", "Hebrew", "Thai", "Khmer", "Hmong", "Lao", "German", "Italian",
         "American Sign Language", "ASL", "Spanish Creole", "Gujarati", "Bengali", "Tamil", "Telugu",
         "Ukrainian", "Polish", "Samoan", "Tongan", "Ilocano", "Indonesian", "Burmese", "Swahili",
         "Amharic", "Somali", "Turkish", "Greek", "Romanian", "Hungarian", "Dutch", "Marathi"}
LANG_FIX = {"asl": "American Sign Language", "farsi": "Farsi"}


def clean_text(s, name=""):
    s = s or ""
    s = re.sub(r"^Start searching\s*\n" + (re.escape(name) + r"\s*\n" if name else ""), "", s)
    s = s.replace("Start searching", "").strip()
    return s


def main(folder):
    rows = []
    for f in sorted(glob.glob(os.path.join(folder, "c*.jsonl"))):
        rows += [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]

    recs = []
    for (rid, name, org, zp, cost, phone, email, web, langs, bits, rci, trained, plen, bio, snip) in rows:
        name = re.sub(r"\s+", " ", name).strip()
        # Regional centers: indexes, plus any RC names that leaked into the language list.
        rcs = [RC_LIST[i] for i in rci if 0 <= i < len(RC_LIST)]
        lang_out = []
        for l in (langs or "").split(";"):
            l = l.strip()
            if l in C.REGIONAL_CENTERS:
                rcs.append(l)
            elif l in LANGS:
                lang_out.append(l)
            elif l.lower() in LANG_FIX:
                lang_out.append(LANG_FIX[l.lower()])
        rcs = sorted(set(rcs))
        cost = re.sub(r"\s+", " ", cost or "").strip()
        if len(cost) > 160:
            cost = cost[:157].rsplit(" ", 1)[0] + "…"
        snip = {k: clean_text(v) for k, v in (snip or {}).items() if clean_text(v)}
        recs.append({
            "id": rid, "name": name, "org": "" if org.strip().lower() in ("", "n/a", "na", "unknown") else org.strip(),
            "zip": zp.strip(), "cost": cost, "phone": phone.strip(), "email": email.strip(),
            "web": web.strip(), "langs": sorted(set(lang_out), key=lang_out.index),
            "services": [s for s, b in zip(SERVICES, bits) if b == "1"],
            "rcs": rcs, "trained": trained, "plen": plen,
            "bio": clean_text(bio, name), "snip": snip,
        })

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    meta = {"source": C.SOURCES["sdp_network"]["url"], "fetched": "2026-12-11", "total": len(recs),
            "method": "Browser capture of the public directory (list API + each public profile page)."}
    json.dump({"meta": meta, "records": recs}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"wrote {len(recs)} records -> {OUT}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "raw_chunks")
