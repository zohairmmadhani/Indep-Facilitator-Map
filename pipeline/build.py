"""
Score every California Independent Facilitator and write the web data files.

  input : pipeline/data/sdp_network_extract.json   (made by fetch_sdp_network.py)
  output: web/data/facilitators.json, web/data/summary.json, web/data/leads.csv

Run:  python pipeline/build.py   then   python pipeline/build_web.py
"""
import csv, datetime, hashlib, json, math, os, re, sys

import zipcodes  # pip install zipcodes  (offline ZIP -> lat/long table)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config as C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "pipeline", "data", "sdp_network_extract.json")
OUT = os.path.join(ROOT, "web", "data")

RX = {k: re.compile(v, re.I) for k, v in C.PATTERNS.items()}
RX_COMM = {k: re.compile(v, re.I) for k, v in C.COMMUNITY_BIO.items() if v}
NEED = [k for k, _, _ in C.TRAITS]            # the five service-fit traits (kept for display)
SOCIAL_HOSTS = ("linkedin", "facebook", "fb.com", "instagram", "youtube", "youtu.be",
                "tiktok", "twitter", "x.com", "yelp", "psychologytoday", "linktr",
                "calendly", "threads.net", "nextdoor")
RX_NEEDS = [(lbl, re.compile(rx, re.I)) for lbl, rx in C.NEEDS]
SITE_CONTACTS = os.path.join(ROOT, "pipeline", "data", "site_contacts.json")   # from fetch_contacts.py (optional)
RX_PERSONAL = re.compile(C.PERSONAL_CONTEXT, re.I)
GENERIC_MAIL = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "icloud.com", "aol.com", "me.com",
                "msn.com", "live.com", "sbcglobal.net", "att.net", "comcast.net", "ymail.com", "protonmail.com",
                "proton.me", "mac.com", "verizon.net", "cox.net", "earthlink.net", "pacbell.net", "charter.net"}
JUNK_ORG = {"", "na", "none", "self", "selfemployed", "consulting", "independentfacilitator", "independent", "if"}


def ev(text, m):
    """~110-char evidence window around a regex match, trimmed to whole words."""
    a, b = max(0, m.start() - 55), min(len(text), m.end() + 55)
    s = re.sub(r"\s+", " ", text[a:b]).strip()
    if a > 0:
        s = re.sub(r"^\S+\s+", "", s, count=1)   # drop a clipped leading word
    if b < len(text):
        s = re.sub(r"\s+\S+$", "", s, count=1)   # drop a clipped trailing word
    return s.strip()


def trained_year(s):
    m = re.search(r"\d{1,2}/\d{1,2}/(\d{4})", s or "")
    return int(m.group(1)) if m else None


def is_social(url):
    return any(h in (url or "").lower() for h in SOCIAL_HOSTS)


def classify_links(links):
    site, social = "", []
    for l in links or []:
        url = l.get("url", "")
        low = url.lower()
        if any(h in low for h in SOCIAL_HOSTS):
            social.append(l)
        elif not site:
            site = url.rstrip("/")
    return site, social


def org_key(rec):
    """Same non-generic email domain, else same business name = same organisation."""
    dom = (rec.get("email") or "").lower().split("@")[-1].strip()
    if dom and dom not in GENERIC_MAIL:
        return "d:" + dom
    o = re.sub(r"[^a-z0-9]", "", (rec.get("org") or "").lower())
    me = re.sub(r"[^a-z0-9]", "", (rec.get("name") or "").lower())
    return "" if o in JUNK_ORG or o == me else "o:" + o


def client_school_match(text):
    """First 'children/teens/students' mention that is about clients, not their own family."""
    for m in RX["school"].finditer(text):
        if not RX_PERSONAL.search(text[max(0, m.start() - 90):m.start()]):
            return m
    return None


FIT_ORDER = ["school", "academics", "edu", "behavioral", "nonverbal"]


def talking_points(x):
    """Fact-only bullets for a call or email. Each is a directory field or a direct quote."""
    f, e, pts = x["factors"], x["evidence"], []
    def add(label, quote=""):
        pts.append({"t": label, "q": quote})
    if x["org_size"] >= 2:
        names = ", ".join(x["org_peers"][:4]) + (" and others" if len(x["org_peers"]) > 4 else "")
        add(f"One account, {x['org_size']} facilitators: {x['org'] or 'same organisation'} also lists {names}.")
    if "groups" in f: add("Runs group programs", e.get("groups", ""))
    if x["rc_count"]:
        add(f"Ticked {x['rc_count']} of 21 regional centers" +
            (": " + ", ".join(x["rcs"]) if x["rc_count"] <= 4 else " (self-declared)"))
    FL = {k: lbl for k, _, lbl, _ in C.FACTORS}
    for k in FIT_ORDER:
        if k in f: add(FL[k], e.get(k, ""))
    other = [l for l in x["langs"] if l != "English" and l != "Regional Centers" and l not in C.REGIONAL_CENTERS]
    if other: add("Works in " + ", ".join(other) + " (directory field)")
    if "virtual" in f: add("Works virtually", e.get("virtual", ""))
    if "accepting" in f: add("Says they're accepting new clients", e.get("accepting", ""))
    if x["flags"]["full"]: add("Says they're NOT taking new clients", e.get("full", ""))
    if x["trained_year"]: add(f"IF training date on the directory: {x['trained_year']}")
    if x["flags"]["adult_only"]: add("Caution: mentions adults/seniors and never children", e.get("adult", ""))
    if x["flags"]["thin"]: add("Caution: profile is nearly empty")
    if not x["email"]: add("Caution: no email listed" + (" — phone only" if x["phone"] else ""))
    return pts


def jitter(key, lat, lon, metres=900):
    """Deterministic small offset so IFs sharing a ZIP don't sit on one dot."""
    h = hashlib.md5(key.encode()).digest()
    ang = h[0] / 255 * 2 * math.pi
    r = (0.35 + 0.65 * h[1] / 255) * metres
    return (lat + r * math.cos(ang) / 111_000,
            lon + r * math.sin(ang) / (111_000 * math.cos(math.radians(lat))))


def locate(rec):
    z = re.sub(r"\D", "", rec.get("zip") or "")[:5]
    if len(z) == 5:
        try:
            m = zipcodes.matching(z)
        except Exception:
            m = []
        if m and m[0].get("state") == "CA":
            lat, lon = float(m[0]["lat"]), float(m[0]["long"])
            return (*jitter(rec["id"], lat, lon), "zip", m[0]["city"], m[0]["county"].replace(" County", ""))
        if m:  # real ZIP but outside California
            return (None, None, "out_of_state", m[0]["city"] + ", " + m[0]["state"], "")
    for rc in rec.get("rcs", []):
        if rc in C.REGIONAL_CENTERS:
            _, city, lat, lon = C.REGIONAL_CENTERS[rc]
            return (*jitter(rec["id"], lat, lon, 4000), "rc_guess", city, "")
    return (None, None, "none", "", "")


def score(rec):
    full = rec.get("full") or rec.get("bio") or ""
    svcs = set(rec.get("services", []))
    langs = rec.get("langs", [])
    rcs = rec.get("rcs", [])
    org = rec.get("org", "")
    match = {k: RX[k].search(full) for k in RX}
    match["school"] = client_school_match(full)
    hit = {k: bool(match[k]) for k in RX}
    evidence = {}
    def put(key, m):
        if m:
            evidence[key] = ev(full, m)

    pts = {k: hit[k] for k in NEED}
    for k in NEED:
        put(k, match[k])
    pts["virtual"] = hit["virtual"]
    pts["capacity"] = hit["accepting"] and not hit["full"]
    put("full", match["full"])

    active_ticks = sorted(svcs & C.ACTIVE_SERVICE_TICKS)
    codes = bool(active_ticks) or hit["codes"]
    evidence["codes"] = ("Directory tick: " + ", ".join(active_ticks)) if active_ticks \
        else (ev(full, match["codes"]) if hit["codes"] else "")

    adult_only = hit["adult"] and not hit["school"]
    put("adult", match["adult"])

    # target communities: directory language field first, bio phrase second
    langset = set(langs)
    communities, comm_ev = [], {}
    for c in C.COMMUNITY_LABEL:
        lhit = langset & C.COMMUNITY_LANGS.get(c, set())
        bhit = RX_COMM[c].search(full) if c in RX_COMM else None
        if lhit or bhit:
            communities.append(c)
            comm_ev[c] = "Language: " + ", ".join(sorted(lhit)) if lhit else ev(full, bhit)
    target = any(c in C.TARGET_COMMUNITIES for c in communities)

    ty = trained_year(rec.get("trained"))
    recent = ty is not None and ty >= C.RECENT_TRAINED_YEAR
    thin = rec.get("plen", 0) < C.THIN_PROFILE_CHARS
    site, social = classify_links(rec.get("links", []))
    n_rc = len(rcs)
    n_org = rec.get("org_size", 1)
    multi_listing = rec.get("listings", 1) >= 2

    W = C.WEIGHTS
    fp = {}  # factor key -> points earned (hits only)

    # network
    if n_org >= 2:
        fp["org_size"] = W["org_large"] if n_org >= C.ORG_LARGE else W["org_small"]
        evidence["org_size"] = f"{n_org} facilitators listed under the same organisation"
    if hit["groups"]:
        fp["groups"] = W["groups"]; put("groups", match["groups"])
    rc_pts = (W["rc_statewide"] if n_rc >= C.RC_STATEWIDE else
              W["rc_regional"] if n_rc >= C.RC_REGIONAL else 0)
    if rc_pts:
        fp["rc_reach"] = rc_pts
        evidence["rc_reach"] = f"Ticked {n_rc} of 21 regional centers"
    if site: fp["website"] = W["website"]; evidence["website"] = site
    if social: fp["social"] = W["social"]
    if multi_listing:
        fp["multi_listing"] = W["multi_listing"]; evidence["multi_listing"] = f"{rec.get('listings')} listings"

    # relevance to our services
    for k in NEED:
        if hit[k]: fp[k] = W[k]

    # readiness
    if hit["virtual"]:
        fp["virtual"] = W["virtual"]; put("virtual", match["virtual"])
    if recent: fp["recent"] = W["recent"]; evidence["recent"] = f"Trained {ty}"
    if pts["capacity"]:
        fp["accepting"] = W["accepting"]; put("accepting", match["accepting"])
    if target:
        fp["target_community"] = W["target_community"]
        evidence["target_community"] = "; ".join(comm_ev[c] for c in communities if c in C.TARGET_COMMUNITIES)

    # penalties
    if thin: fp["thin"] = W["thin"]
    if adult_only: fp["adult_only"] = W["adult_only"]

    total = sum(fp.values())
    tier = ("Hot" if total >= C.TIER_CUTOFFS["Hot"] else
            "Warm" if total >= C.TIER_CUTOFFS["Warm"] else "Cold")

    FL = {k: lbl for k, _, lbl, _ in C.FACTORS}
    top_pain = next((FL[k] for k in FIT_ORDER if k in fp), "")   # strongest fit, for list/table
    net_lbls = [FL[k] for k in ("org_size", "groups", "rc_reach", "website") if k in fp][:2]
    fit_lbls = [FL[k] for k in FIT_ORDER if k in fp][:2]
    reasons = [f"Lead score {total}."]
    if net_lbls: reasons.append("Network: " + ", ".join(l.lower() for l in net_lbls) + ".")
    if fit_lbls: reasons.append("Fit: " + ", ".join(l.lower() for l in fit_lbls) + ".")
    if thin: reasons.append("But the profile is nearly empty.")
    if adult_only: reasons.append("But mentions adults/seniors and never children.")

    needs = []
    for lbl, rx in RX_NEEDS:
        m = rx.search(full)
        if m:
            needs.append({"t": lbl, "q": ev(full, m)})

    return {
        "needs": needs,
        "pts": pts, "score": total, "tier": tier, "why": reasons, "evidence": evidence,
        "factors": fp, "top_pain": top_pain, "rc_count": n_rc,
        "communities": communities, "comm_ev": comm_ev, "target": target,
        "trained_year": ty, "social": social, "site": site,
        "priority": total,
        "org_size": n_org,
        "flags": {"adult_only": adult_only, "full": hit["full"], "thin": thin,
                  "recent": recent, "has_site": bool(site),
                  "groups": hit["groups"], "codes": codes},
    }


def norm_name(n):
    n = re.sub(r",.*$", "", n.lower())            # drop ", MA", ", PhD, BCBA" etc.
    return re.sub(r"[^a-z]", "", n)


def name_tokens(n):
    return [w for w in re.sub(r"[^a-z ]", "", re.sub(r",.*$", "", n.lower())).split() if len(w) > 1]


def org_norm(s):
    """Business name without punctuation or a trailing Inc / LLC, for comparing."""
    return re.sub(r"(inc|llc|corp)$", "", re.sub(r"[^a-z0-9]", "", (s or "").lower()))


def dedupe(recs):
    """Many people list themselves 2-4 times. Merge listings with the same name, or the same
    email where the surnames match. Keep the fullest profile; union RC / services / languages / links."""
    groups, by_name, by_email, by_mail_only = [], {}, {}, {}
    for r in recs:
        nk = norm_name(r["name"])
        ek = (r.get("email") or "").lower()
        last = nk and re.sub(r"[^a-z]", "", r["name"].lower().split(",")[0].split()[-1]) if r["name"].split() else ""
        g = by_name.get(nk)
        if g is None and ek and (ek, last) in by_email:
            g = by_email[(ek, last)]
        if g is None:
            g = len(groups); groups.append([])
        groups[g].append(r)
        by_name.setdefault(nk, g)
        if ek:
            by_email.setdefault((ek, last), g)
            if g not in by_mail_only.setdefault(ek, []): by_mail_only[ek].append(g)
    # Same email, same first name and one more name in common: one person who wrote their name
    # two ways ("Cristian Coria" / "Cristian Alejandra Coria Albarran"). Done after the first
    # pass so the order of the listings does not matter.
    for gs in by_mail_only.values():
        for i in range(len(gs)):
            for j in range(i + 1, len(gs)):
                a, b = groups[gs[i]], groups[gs[j]]
                if a and b and any(ta and tb and ta[0] == tb[0] and len(set(ta) & set(tb)) >= 2
                                   for ta in map(name_tokens, (x["name"] for x in a))
                                   for tb in map(name_tokens, (x["name"] for x in b))):
                    a.extend(b); b.clear()
    groups = [g for g in groups if g]
    merged = []
    for grp in groups:
        best = max(grp, key=lambda r: r.get("plen", 0))
        m = dict(best)
        m["rcs"] = sorted({x for r in grp for x in r.get("rcs", [])})
        m["services"] = [s for s in dict.fromkeys(x for r in grp for x in r.get("services", []))]
        m["langs"] = list(dict.fromkeys(x for r in grp for x in r.get("langs", [])))
        m["full"] = max((r.get("full", "") for r in grp), key=len)  # fullest text wins
        seen, links = set(), []
        for r in grp:
            for l in r.get("links", []):
                if l["url"] not in seen:
                    seen.add(l["url"]); links.append(l)
        m["links"] = links
        for f in ("zip", "phone", "email", "web", "cost", "org", "trained"):
            if not m.get(f):
                m[f] = next((r[f] for r in grp if r.get(f)), "")
        m["listings"] = len(grp)
        m["other_ids"] = [r["id"] for r in grp if r["id"] != m["id"]]
        merged.append(m)
    return merged


SHEET_NOTES = os.path.join(ROOT, "pipeline", "data", "sheet_notes.csv")
SHEET_MINE = ["Status", "Last contact", "Notes"]     # columns you fill in; kept across rebuilds


# Revenue variables shown at the top of the sheet — one value each.
# PLACEHOLDERS: edit them in the sheet; every estimate recalculates.
SHEET_ASSUME = [
    ("Clients per facilitator", 20, "0"),
    ("Share of those clients who are referred and sign up", 0.02, "0.0%"),
    ("Revenue per family per year ($)", 3000, "$#,##0"),
]
SHEET_HEAD_ROW = len(SHEET_ASSUME) + 4


def read_my_notes():
    """Status / Last contact / Notes from a CSV downloaded from the sheet, keyed by ID."""
    mine = {}
    if not os.path.exists(SHEET_NOTES):
        return mine
    head = None
    for row in csv.reader(open(SHEET_NOTES, encoding="utf-8-sig")):
        if head is None:
            if "ID" in row and "Status" in row:
                head = row
            continue
        d = dict(zip(head, row))
        if d.get("ID"):
            mine[d["ID"]] = [d.get(c, "") for c in SHEET_MINE]
    return mine


def export_sheet(out):
    """Lean list for Google Sheets (Hot + Warm): leads_sheet.csv (plain) and
    leads_sheet.xlsx (assumptions on top + revenue-estimate formulas).
    To keep your notes after a rebuild: download the sheet as CSV, save it as
    pipeline/data/sheet_notes.csv, rebuild."""
    mine = read_my_notes()
    cols = (["Tier", "Score", "Name", "Organisation", "Email", "Phone"] + SHEET_MINE +
            ["Est. revenue / yr", "Facilitators in org", "Of those, serve kids", "Runs groups",
             "Talking points", "City", "Languages", "Regional centers", "Website", "Profile", "ID"])
    rows = [x for x in out if x["tier"] in C.SHEET_TIERS]
    def base(x):
        pts = "\n".join("• " + p["t"] + (f' — "{p["q"]}"' if p["q"] else "")
                        for p in x["points"] if not p["t"].startswith("Ticked"))
        return ([x["tier"], x["score"], x["name"], x["org"], x["email"], x["phone"]] + mine.get(x["id"], ["", "", ""]),
                [x["org_size"], x["org_kids"], "Y" if x["flags"]["groups"] else "",
                 pts, x["city"], ", ".join(x["langs"]), x["rc_count"], x["web"], x["profile"], x["id"]])
    with open(os.path.join(OUT, "leads_sheet.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow([c for c in cols if c != "Est. revenue / yr"])
        for x in rows:
            l, r = base(x); w.writerow(l + r)
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter as L
    except ImportError:
        print("openpyxl not installed — skipped leads_sheet.xlsx"); return len(rows)
    wb = Workbook(); ws = wb.active; ws.title = "Leads"
    bold, edit = Font(bold=True), PatternFill("solid", fgColor="FFF2CC")
    ws["A1"] = "VARIABLES — edit the yellow cells. Placeholders, not measured."
    ws["A1"].font = bold
    for i, (label, v, fmt) in enumerate(SHEET_ASSUME):
        ws.cell(2 + i, 1, label)
        c = ws.cell(2 + i, 5, v); c.fill = edit; c.number_format = fmt
    ws.cell(2 + len(SHEET_ASSUME), 1, "Est. revenue / yr = facilitators in the organisation who serve kids x the three variables. "
            "People in the same organisation show the same account total — don't add them up.")
    H = SHEET_HEAD_ROW
    ci = {c: i + 1 for i, c in enumerate(cols)}
    for c, j in ci.items():
        ws.cell(H, j, c).font = bold
    kids = L(ci["Of those, serve kids"])
    for n, x in enumerate(rows):
        r = H + 1 + n
        l, rgt = base(x)
        for j, v in enumerate(l): ws.cell(r, 1 + j, v)
        for j, v in enumerate(rgt): ws.cell(r, ci["Facilitators in org"] + j, v)
        ws.cell(r, ci["Est. revenue / yr"], f"=ROUND({kids}{r}*$E$2*$E$3*$E$4,0)").number_format = "$#,##0"
        ws.cell(r, ci["Talking points"]).alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = ws.cell(H + 1, 4)
    for c, wd in {"Name": 24, "Organisation": 24, "Email": 26, "Notes": 30, "Est. revenue / yr": 16,
                  "Talking points": 70, "Profile": 20}.items():
        ws.column_dimensions[L(ci[c])].width = wd
    wb.save(os.path.join(OUT, "leads_sheet.xlsx"))
    return len(rows)


def main():
    raw = json.load(open(SRC, encoding="utf-8"))
    recs, meta = dedupe(raw["records"]), raw["meta"]
    orgs, org_names = {}, {}
    for r in recs:
        r["org_key"] = org_key(r)
        if r["org_key"]:
            orgs.setdefault(r["org_key"], []).append(r["name"])
            org_names.setdefault(r["org_key"], []).append(r.get("org") or "")
    # A listing whose "name" is the organisation's own name (Padres Con Poder Inc listed beside
    # its staff) is the organisation, not another facilitator: leave it out of the head count.
    by_key = {}
    for r in recs:
        if r["org_key"]: by_key.setdefault(r["org_key"], []).append(r)
    for k, grp in by_key.items():
        names = {org_norm(x.get("org")) for x in grp} - {""}
        for x in grp:
            x["org_listing"] = len(grp) > 1 and org_norm(x["name"]) in names
        if all(x["org_listing"] for x in grp):          # nobody else left: treat them all as people
            for x in grp: x["org_listing"] = False
        orgs[k] = [x["name"] for x in grp if not x["org_listing"]]
    for r in recs:
        peers = orgs.get(r["org_key"], [])
        r["org_size"] = max(1, len(peers))
        r["org_peers"] = [n for n in peers if n != r["name"]]
    out = []
    for r in recs:
        lat, lon, how, city, county = locate(r)
        s = score(r)
        out.append({
            "id": r["id"], "name": r["name"], "org": r.get("org", ""),
            "zip": r.get("zip", ""), "city": city, "county": county,
            "lat": round(lat, 5) if lat else None, "lon": round(lon, 5) if lon else None, "loc": how,
            "rcs": r.get("rcs", []), "services": r.get("services", []), "langs": r.get("langs", []),
            "cost": r.get("cost", ""), "phone": r.get("phone", ""), "email": r.get("email", ""),
            "web": s["site"] or ("" if is_social(r.get("web", "")) else r.get("web", "")), "trained": r.get("trained", ""), "bio": r.get("bio", ""),
            "profile": C.SOURCES["sdp_network"]["url"] + "?id=" + r["id"],
            "listings": r.get("listings", 1), "org_peers": r["org_peers"], "org_key": r["org_key"],
            "account": (max(sorted(set(org_names[r["org_key"]])), key=org_names[r["org_key"]].count) or r["org_key"][2:]) if r["org_size"] > 1 else "",
            "org_listing": bool(r.get("org_listing")),
            **s,
        })
    sites = json.load(open(SITE_CONTACTS, encoding="utf-8")) if os.path.exists(SITE_CONTACTS) else {}
    for x in out:
        sc = sites.get((x["web"] or "").rstrip("/"), {})
        have_p = re.sub(r"\D", "", x["phone"])[-10:]
        x["more_emails"] = [e for e in sc.get("emails", []) if e != x["email"].lower()]
        x["more_phones"] = [p for p in sc.get("phones", []) if p != have_p]
    for x, r in zip(out, recs):                       # a social page given as the "website" joins the social links
        w = r.get("web", "")
        if is_social(w) and w.rstrip("/") not in {l["url"].rstrip("/") for l in x["social"]}:
            x["social"] = x["social"] + [{"url": w, "label": "Social page"}]
    kid_n = {}
    for x in out:
        k = x["org_key"] or x["id"]
        kid_n[k] = kid_n.get(k, 0) + (1 if "school" in x["factors"] and not x["org_listing"] else 0)
    for x in out:
        x["org_kids"] = kid_n[x["org_key"] or x["id"]]
        x["points"] = talking_points(x)
    out.sort(key=lambda x: (-{"Hot": 2, "Warm": 1, "Cold": 0}[x["tier"]], -x["priority"], -x["score"], x["name"].lower()))

    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, "facilitators.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))

    tiers = {t: sum(1 for x in out if x["tier"] == t) for t in ("Hot", "Warm", "Cold")}
    trait_counts = {k: sum(1 for x in out if x["pts"].get(k)) for k in NEED}
    factor_counts = {k: sum(1 for x in out if k in x["factors"]) for k, _, _, _ in C.FACTORS}
    community_counts = {c: sum(1 for x in out if c in x["communities"]) for c in C.COMMUNITY_LABEL}
    score_vals = sorted((x["score"] for x in out), reverse=True)
    by_rc = {}
    for x in out:
        for rc in x["rcs"]:
            d = by_rc.setdefault(rc, {"total": 0, "Hot": 0, "Warm": 0, "Cold": 0})
            d["total"] += 1; d[x["tier"]] += 1
    summary = {
        "built": datetime.date.today().isoformat(),
        "fetched": meta.get("fetched"), "directory_total": meta.get("total"),
        "count": len(out), "raw_listings": len(raw["records"]), "tiers": tiers,
        "trait_counts": trait_counts, "factor_counts": factor_counts, "community_counts": community_counts,
        "community_label": C.COMMUNITY_LABEL, "target_communities": sorted(C.TARGET_COMMUNITIES),
        "weights": C.WEIGHTS, "tier_cutoffs": C.TIER_CUTOFFS,
        "factors": [{"k": k, "group": g, "label": l, "rule": d, "w": C.WEIGHTS.get(k, 0),
                     "wlabel": (f"+{C.WEIGHTS['rc_regional']} or +{C.WEIGHTS['rc_statewide']}" if k == "rc_reach"
                                else f"+{C.WEIGHTS['org_small']} or +{C.WEIGHTS['org_large']}" if k == "org_size"
                                else (f"+{C.WEIGHTS.get(k,0)}" if C.WEIGHTS.get(k,0) >= 0 else str(C.WEIGHTS.get(k,0))))}
                    for k, g, l, d in C.FACTORS],
        "group_label": C.GROUP_LABEL,
        "max_score": max(score_vals), "min_score": min(score_vals),
        "located": {k: sum(1 for x in out if x["loc"] == k) for k in ("zip", "rc_guess", "out_of_state", "none")},
        "by_rc": by_rc,
        "regional_centers": {k: {"name": v[0], "city": v[1], "lat": v[2], "lon": v[3]} for k, v in C.REGIONAL_CENTERS.items()},
        "traits": [{"k": k, "label": l, "rule": d} for k, l, d in C.TRAITS],
        "next_action": C.NEXT_ACTION, "sources": C.SOURCES,
        "recent_year": C.RECENT_TRAINED_YEAR,
    }
    json.dump(summary, open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    cols = (["tier", "lead_score", "top_pain", "name", "org", "city", "county", "zip", "rcs", "rc_count",
             "runs_groups", "org_size", "langs", "target_communities", "trained_year"] + NEED +
            ["virtual", "open_capacity", "cost", "phone", "email", "web", "social", "profile",
             "why", "talking_points"])
    with open(os.path.join(OUT, "leads.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(cols)
        for x in out:
            w.writerow([x["tier"], x["score"], x["top_pain"], x["name"], x["org"], x["city"], x["county"], x["zip"],
                        "; ".join(x["rcs"]), x["rc_count"], int(x["flags"]["groups"]), x["org_size"],
                        "; ".join(x["langs"]), "; ".join(C.COMMUNITY_LABEL[c] for c in x["communities"]),
                        x["trained_year"] or ""]
                       + [int(x["pts"].get(k, False)) for k in NEED]
                       + [int(x["pts"].get("virtual", False)), int(x["pts"].get("capacity", False)),
                          x["cost"], x["phone"], x["email"], x["web"],
                          "; ".join(l["url"] for l in x["social"]), x["profile"], " ".join(x["why"]),
                          " | ".join(p["t"] + (f' — "{p["q"]}"' if p["q"] else "") for p in x["points"])])
    n_sheet = export_sheet(out)
    print(f"{len(out)} facilitators · tiers {tiers} · {n_sheet} rows in leads_sheet.csv")
    print("factor hit counts:", factor_counts)
    print("score range:", summary["min_score"], "..", summary["max_score"])
    print("located:", summary["located"])


if __name__ == "__main__":
    main()
