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
ORG_WORDS = re.compile(r"\b(LLC|L\.L\.C|Inc\b|Incorporated|Group|Associates|Center|Centre|Collective|"
                       r"Services|Consulting|Network|Foundation|Nonprofit|Non-profit|Agency|Partners|"
                       r"Solutions|Institute|Alliance|Coalition|Advocates|Advocacy)\b", re.I)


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


def first_name(name):
    base = re.sub(r"\s*,.*$", "", name or "").strip()          # drop ", MA, BCBA"
    base = re.sub(r"^(dr|mr|mrs|ms|mx)\.?\s+", "", base, flags=re.I)
    tok = base.split()
    return tok[0] if tok and tok[0][0].isupper() else (tok[0] if tok else "there")


# One outreach line per pain factor — the reason we'd help, in their terms.
PAIN_LINE = {
    "gap_tutoring": "you support school-age students in the SDP, and dedicated academic tutoring is one thing families still need that usually isn't part of a facilitator's role",
    "struggle": "you mention students who are falling behind academically — that's exactly where our 1-on-1 online tutoring helps",
    "overloaded": "it looks like you may be at or near capacity, so a tutoring partner lets your families get academic help without adding to your plate",
    "overwhelmed": "you help families navigate a complex system, and online tutoring is one concrete support we can add for the students you work with",
    "transition": "for the transition-age and high-school students you serve, we offer academic and skills tutoring that supports their IEP and independence goals",
    "solo": "as a solo facilitator, partnering with us lets you offer families academic support without taking on more yourself",
    "support_needs": "for students with learning or behavioral needs, our tutors provide patient, individualized online academic support",
}
PAIN_ORDER = ["gap_tutoring", "struggle", "transition", "support_needs", "overloaded", "overwhelmed", "solo"]


def pick_why_now(x):
    """Return a cited 'why now' hook relevant to this facilitator, or None."""
    hook = C.WHY_NOW["county"].get(x.get("county"))
    if hook:
        return hook
    school = x["pts"].get("school")
    for h in C.WHY_NOW["statewide"]:
        if h["when"] == "always" or (h["when"] == "school-age" and school):
            return h
    return None


def draft_message(x):
    first = first_name(x["name"])
    county = x.get("county")
    region = f" and that you serve families in {county} County" if county else ""
    pains = [PAIN_LINE[k] for k in PAIN_ORDER if k in x["factors"]][:2]
    if not pains:
        pains = ["your families may benefit from dedicated academic support alongside the services you coordinate"]
    reason = pains[0] if len(pains) == 1 else pains[0] + "; and " + pains[1]
    groups_clause = (" I also noticed you run workshops or groups — we'd be glad to be a resource you can point those families to."
                     if x["flags"].get("groups") else "")
    hook = pick_why_now(x)
    why = f"\n\nA bit of timely context: {hook['text']}" if hook else ""
    lang_clause = ""
    non_english = [l for l in x.get("langs", []) if l != "English"]
    if non_english:
        lang_clause = f" We can also support families in {non_english[0]}."
    org_clause = f" at {x['org']}" if x.get("org") and x["org"] != x["name"] else ""
    subject = f"Online tutoring support for the families you work with, {first}?"
    body = (
        f"Hi {first},\n\n"
        f"I'm reaching out from The Learnability, a 1-on-1 online tutoring service for students in the "
        f"Self-Determination Program. I came across your work{org_clause} on The SDP Network directory{region}.\n\n"
        f"I thought of you because {reason}.{groups_clause}{lang_clause}"
        f"{why}\n\n"
        f"Would you be open to a quick 10-minute call? I'd be glad to offer a free trial for one of your "
        f"families so you can see whether it's a fit.\n\n"
        f"Thanks so much,\n[Your name] · The Learnability"
    )
    return {"subject": subject, "body": body, "why_now": hook}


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
    hit = {k: bool(match[k]) for k in RX}
    evidence = {}
    def put(key, m):
        if m:
            evidence[key] = ev(full, m)

    # --- service-fit traits (kept for display / filters) ---
    pts = {k: hit[k] for k in NEED}
    for k in NEED:
        put(k, match[k])
    pts["virtual"] = hit["virtual"]
    pts["capacity"] = hit["accepting"] and not hit["full"]

    active_ticks = sorted(svcs & C.ACTIVE_SERVICE_TICKS)
    codes = bool(active_ticks) or hit["codes"]
    evidence["codes"] = ("Directory tick: " + ", ".join(active_ticks)) if active_ticks \
        else (ev(full, match["codes"]) if hit["codes"] else "")

    adult_only = hit["adult"] and not hit["school"]
    put("adult", match["adult"])

    # --- target communities (kept, down-weighted) ---
    langset = set(langs)
    communities, comm_ev = [], {}
    for c in C.COMMUNITY_LABEL:
        lhit = langset & C.COMMUNITY_LANGS.get(c, set())
        bhit = RX_COMM[c].search(full) if c in RX_COMM else None
        if lhit or bhit:
            communities.append(c)
            comm_ev[c] = "Language: " + ", ".join(sorted(lhit)) if lhit else ev(full, bhit)
    target = any(c in C.TARGET_COMMUNITIES for c in communities)

    # --- derived signals ---
    ty = trained_year(rec.get("trained"))
    recent = ty is not None and ty >= C.RECENT_TRAINED_YEAR
    plen = rec.get("plen", 0)
    thin = plen < C.THIN_PROFILE_CHARS
    detailed = plen >= C.DETAILED_PROFILE_CHARS
    site, social = classify_links(rec.get("links", []))
    has_site = bool(site)
    n_rc = len(rcs)
    org_team = hit["org"] or bool(ORG_WORDS.search(org or ""))
    groups = hit["groups"]
    multilingual = len(langs) >= 2
    multi_listing = rec.get("listings", 1) >= 2
    gap_tutoring = hit["school"] and not hit["academics"]
    support_needs = hit["behavioral"] or hit["edu"] or hit["nonverbal"]
    solo = not org_team

    # --- blended lead score: every factor's points live in C.WEIGHTS ---
    W = C.WEIGHTS
    fp = {}  # factor key -> points earned (hits only)

    # network / reach
    rc_pts = (W["rc_statewide"] if n_rc >= C.RC_STATEWIDE else
              W["rc_regional"] if n_rc >= C.RC_REGIONAL else
              W["rc_multi"] if n_rc == 2 else 0)
    if rc_pts:
        fp["rc_reach"] = rc_pts
        evidence["rc_reach"] = f"Serves {n_rc} of 21 regional centers"
    if groups:
        fp["groups"] = W["groups"]; put("groups", match["groups"])
    if org_team:
        fp["org_team"] = W["org_team"]
        evidence["org_team"] = ev(full, match["org"]) if hit["org"] else ("Business: " + org)
    if has_site: fp["website"] = W["website"]
    if social: fp["social"] = W["social"]
    if multi_listing: fp["multi_listing"] = W["multi_listing"]
    if multilingual:
        fp["multilingual"] = W["multilingual"]; evidence["multilingual"] = "Languages: " + ", ".join(langs)
    if hit["statewide"]:
        fp["statewide"] = W["statewide"]; put("statewide", match["statewide"])

    # pain
    if gap_tutoring:
        fp["gap_tutoring"] = W["gap_tutoring"]; put("gap_tutoring", match["school"])
    if hit["navigate"]:
        fp["overwhelmed"] = W["overwhelmed"]; put("overwhelmed", match["navigate"])
    if hit["full"]:
        fp["overloaded"] = W["overloaded"]; put("overloaded", match["full"])
    if solo: fp["solo"] = W["solo"]
    if hit["transition"]:
        fp["transition"] = W["transition"]; put("transition", match["transition"])
    if support_needs:
        fp["support_needs"] = W["support_needs"]
        evidence["support_needs"] = next((evidence[k] for k in ("behavioral", "edu", "nonverbal") if k in evidence), "")
    if hit["struggle"]:
        fp["struggle"] = W["struggle"]; put("struggle", match["struggle"])

    # readiness
    if hit["virtual"]:
        fp["virtual"] = W["virtual"]; put("virtual", match["virtual"])
    if recent: fp["recent"] = W["recent"]
    if pts["capacity"]:
        fp["accepting"] = W["accepting"]; put("accepting", match["accepting"])
    if detailed: fp["detailed"] = W["detailed"]
    if target: fp["target_community"] = W["target_community"]

    # penalties
    if thin: fp["thin"] = W["thin"]
    if adult_only: fp["adult_only"] = W["adult_only"]

    total = sum(fp.values())
    tier = ("Hot" if total >= C.TIER_CUTOFFS["Hot"] else
            "Warm" if total >= C.TIER_CUTOFFS["Warm"] else "Cold")

    # top pain point (for list/table) and a plain-language "why"
    pain_order = ["gap_tutoring", "struggle", "overloaded", "overwhelmed", "transition", "solo", "support_needs"]
    FL = {k: lbl for k, _, lbl, _ in C.FACTORS}
    top_pain = next((FL[k] for k in pain_order if k in fp), "")
    net_lbls = [FL[k] for k in ("rc_reach", "groups", "org_team", "website", "social", "statewide") if k in fp][:2]
    pain_lbls = [FL[k] for k in pain_order if k in fp][:2]
    reasons = []
    reasons.append(f"Lead score {total}. " +
                   ("High-value to land" if tier == "Hot" else "Moderate value" if tier == "Warm" else "Low value"))
    if net_lbls: reasons.append("Network: " + ", ".join(l.lower() for l in net_lbls) + ".")
    if pain_lbls: reasons.append("Angle: " + ", ".join(l.lower() for l in pain_lbls) + ".")
    if thin: reasons.append("But the profile is nearly empty — may be inactive.")
    if adult_only: reasons.append("But mentions adults/seniors and never children.")

    return {
        "pts": pts, "score": total, "tier": tier, "why": reasons, "evidence": evidence,
        "factors": fp, "top_pain": top_pain, "rc_count": n_rc,
        "communities": communities, "comm_ev": comm_ev, "target": target,
        "trained_year": ty, "social": social, "site": site,
        "priority": total,
        "flags": {"adult_only": adult_only, "full": hit["full"], "thin": thin,
                  "recent": recent, "detailed": detailed, "has_site": has_site,
                  "org_team": org_team, "groups": groups, "codes": codes},
    }


def norm_name(n):
    n = re.sub(r",.*$", "", n.lower())            # drop ", MA", ", PhD, BCBA" etc.
    return re.sub(r"[^a-z]", "", n)


def dedupe(recs):
    """Many people list themselves 2-4 times. Merge listings with the same name, or the same
    email where the surnames match. Keep the fullest profile; union RC / services / languages / links."""
    groups, by_name, by_email = [], {}, {}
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


def main():
    raw = json.load(open(SRC, encoding="utf-8"))
    recs, meta = dedupe(raw["records"]), raw["meta"]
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
            "web": s["site"] or r.get("web", ""), "trained": r.get("trained", ""), "bio": r.get("bio", ""),
            "profile": C.SOURCES["sdp_network"]["url"] + "?id=" + r["id"],
            "listings": r.get("listings", 1),
            **s,
        })
    for x in out:
        msg = draft_message(x)
        x["message"] = msg["body"]
        x["subject"] = msg["subject"]
        x["why_now"] = msg["why_now"]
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
                     "wlabel": (f"+{C.WEIGHTS['rc_multi']} to +{C.WEIGHTS['rc_statewide']}" if k == "rc_reach"
                                else (f"+{C.WEIGHTS.get(k,0)}" if C.WEIGHTS.get(k,0) >= 0 else str(C.WEIGHTS.get(k,0))))}
                    for k, g, l, d in C.FACTORS],
        "group_label": C.GROUP_LABEL,
        "max_score": max(score_vals), "min_score": min(score_vals),
        "located": {k: sum(1 for x in out if x["loc"] == k) for k in ("zip", "rc_guess", "out_of_state", "none")},
        "by_rc": by_rc,
        "regional_centers": {k: {"name": v[0], "city": v[1], "lat": v[2], "lon": v[3]} for k, v in C.REGIONAL_CENTERS.items()},
        "traits": [{"k": k, "label": l, "rule": d} for k, l, d in C.TRAITS],
        "next_action": C.NEXT_ACTION, "sources": C.SOURCES,
        "recent_year": C.RECENT_TRAINED_YEAR, "why_now_statewide": C.WHY_NOW["statewide"],
    }
    json.dump(summary, open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    cols = (["tier", "lead_score", "top_pain", "name", "org", "city", "county", "zip", "rcs", "rc_count",
             "runs_groups", "org_team", "langs", "target_communities", "trained_year"] + NEED +
            ["virtual", "open_capacity", "cost", "phone", "email", "web", "social", "profile",
             "why", "why_now", "draft_subject", "draft_message"])
    with open(os.path.join(OUT, "leads.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(cols)
        for x in out:
            w.writerow([x["tier"], x["score"], x["top_pain"], x["name"], x["org"], x["city"], x["county"], x["zip"],
                        "; ".join(x["rcs"]), x["rc_count"], int(x["flags"]["groups"]), int(x["flags"]["org_team"]),
                        "; ".join(x["langs"]), "; ".join(C.COMMUNITY_LABEL[c] for c in x["communities"]),
                        x["trained_year"] or ""]
                       + [int(x["pts"].get(k, False)) for k in NEED]
                       + [int(x["pts"].get("virtual", False)), int(x["pts"].get("capacity", False)),
                          x["cost"], x["phone"], x["email"], x["web"],
                          "; ".join(l["url"] for l in x["social"]), x["profile"], " ".join(x["why"]),
                          (x["why_now"] or {}).get("text", ""), x["subject"], x["message"]])
    print(f"{len(out)} facilitators · tiers {tiers}")
    print("factor hit counts:", factor_counts)
    print("score range:", summary["min_score"], "..", summary["max_score"])
    print("located:", summary["located"])


if __name__ == "__main__":
    main()
