"""
Turn pipeline output + the app template into shippable web files.

  web/app.html        -> source template (fetches data/*.json at runtime)
  web/index.html      -> same file, for GitHub Pages (data/ served alongside)
  web/standalone.html -> self-contained: all JSON embedded, double-clickable

Run after pipeline/build.py:  python pipeline/build_web.py
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config as C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")
DATA = os.path.join(WEB, "data")
FILES = ["summary.json", "facilitators.json"]
RC_NAMES = set()
MARKER = '<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin=""></script>'


def sheet(embedded):
    """Spreadsheet-style lead sheet: web/sheet.html (self-contained) and
    web/sheet/ (index.html + leads.json, for hosting)."""
    sm = embedded["summary.json"]
    RC_NAMES.update(sm["regional_centers"])
    meta = {"fetched": sm.get("fetched") or "", "hot": sm["tier_cutoffs"]["Hot"], "warm": sm["tier_cutoffs"]["Warm"],
            "listings": sm["raw_listings"], "total": sm["count"]}
    # For the chat on the sheet: how the score is built, and where the data comes from.
    meta["min_score"], meta["max_score"] = sm["min_score"], sm["max_score"]
    meta["factors"] = [{"factor": f["label"], "group": sm["group_label"].get(f["group"], f["group"]),
                        "points": f.get("wlabel") or ("+%d" % f["w"] if f["w"] >= 0 else str(f["w"])),
                        "rule": f["rule"], "n": sm["factor_counts"].get(f["k"], 0)} for f in sm["factors"]]
    meta["source"] = sm["sources"]["sdp_network"]["url"]
    own = re.compile(C.OWN_FAMILY, re.I)
    mark = lambda items: [dict(i, own=1) if i.get("q") and own.search(i["q"]) else i for i in items]
    rows = [{"id": x["id"], "tier": x["tier"], "score": x["score"], "name": x["name"], "org": x["org"],
             "email": x["email"], "phone": x["phone"], "city": x["city"], "n": x["org_size"],
             "kids": x["org_kids"], "groups": x["flags"]["groups"], "langs": ", ".join(l for l in x["langs"] if l != "Regional Centers" and l not in RC_NAMES),
             "rc": x["rc_count"], "web": x["web"], "profile": x["profile"],
             "acct": x["org_key"] or x["id"], "points": mark(x["points"]), "needs": mark(x["needs"]),
             "email2": ", ".join(x["more_emails"]), "phone2": ", ".join(x["more_phones"]),
             "social": [l["url"] for l in x["social"]],
             "rate": x["cost"], "rcs": x["rcs"], "trained": x["trained_year"] or "",
             "county": x["county"], "zip": x["zip"], "orglisting": bool(x.get("org_listing")),
             # what the profile says, as short keys (used by the chat's filters)
             "says": [k for k in ("school", "academics", "edu", "behavioral", "nonverbal", "virtual", "capacity") if x["pts"].get(k)]
                     + [k for k in ("recent", "adult_only", "thin") if x["flags"].get(k)]}
            for x in embedded["facilitators.json"]]
    tpl = open(os.path.join(WEB, "sheet_app.html"), encoding="utf-8").read()
    assert "/*__DATA__*/null" in tpl
    js = json.dumps({"rows": rows, "meta": meta}, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    open(os.path.join(WEB, "sheet.html"), "w", encoding="utf-8").write(tpl.replace("/*__DATA__*/null", js, 1))
    os.makedirs(os.path.join(WEB, "sheet"), exist_ok=True)
    open(os.path.join(WEB, "sheet", "index.html"), "w", encoding="utf-8").write(tpl)
    with open(os.path.join(WEB, "sheet", "leads.json"), "w", encoding="utf-8") as fh:   # one record per line
        fh.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":"))
                                      for r in [meta] + rows) + "\n]\n")


def main():
    app = open(os.path.join(WEB, "app.html"), encoding="utf-8").read()
    open(os.path.join(WEB, "index.html"), "w", encoding="utf-8").write(app)
    embedded = {f: json.load(open(os.path.join(DATA, f), encoding="utf-8")) for f in FILES}
    blob = "<script>window.__DATA__=" + json.dumps(embedded, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";</script>\n"
    assert MARKER in app
    out = os.path.join(WEB, "standalone.html")
    open(out, "w", encoding="utf-8").write(app.replace(MARKER, blob + MARKER, 1))
    sheet(embedded)
    print(f"Wrote index.html and standalone.html ({os.path.getsize(out)//1024} KB).")


if __name__ == "__main__":
    main()
