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
NEED = [k for k, _, _ in C.TRAITS]            # the five fit traits (the /5)
SOCIAL_HOSTS = ("linkedin", "facebook", "fb.com", "instagram", "youtube", "youtu.be",
                "tiktok", "twitter", "x.com", "yelp", "psychologytoday", "linktr",
                "calendly", "threads.net", "nextdoor")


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
    match = {k: RX[k].search(full) for k in RX}
    hit = {k: bool(match[k]) for k in RX}
    evidence = {}

    # --- five service-fit traits (the /5) ---
    pts = {k: hit[k] for k in NEED}
    for k in NEED:
        if hit[k]:
            evidence[k] = ev(full, match[k])

    # --- operational signals ---
    active_ticks = sorted(svcs & C.ACTIVE_SERVICE_TICKS)
    codes = bool(active_ticks) or hit["codes"]
    evidence["codes"] = ("Directory tick: " + ", ".join(active_ticks)) if active_ticks \
        else (ev(full, match["codes"]) if hit["codes"] else "")
    pts["virtual"] = hit["virtual"]
    if hit["virtual"]:
        evidence["virtual"] = ev(full, match["virtual"])
    capacity = hit["capacity"] and not hit["full"]
    pts["capacity"] = capacity
    if capacity:
        evidence["capacity"] = ev(full, match["capacity"])
    if hit["full"]:
        evidence["full"] = ev(full, match["full"])
    adult_only = hit["adult"] and not hit["school"]
    if adult_only:
        evidence["adult"] = ev(full, match["adult"])

    fit = sum(pts[k] for k in NEED)

    # --- target communities (language field first, then bio) ---
    langset = set(rec.get("langs", []))
    communities, comm_ev = [], {}
    for c in C.COMMUNITY_LABEL:
        lhit = langset & C.COMMUNITY_LANGS.get(c, set())
        bhit = RX_COMM[c].search(full) if c in RX_COMM else None
        if lhit or bhit:
            communities.append(c)
            comm_ev[c] = "Language: " + ", ".join(sorted(lhit)) if lhit else ev(full, bhit)
    target = any(c in C.TARGET_COMMUNITIES for c in communities)

    # --- other signals ---
    ty = trained_year(rec.get("trained"))
    recent = ty is not None and ty >= C.RECENT_TRAINED_YEAR
    plen = rec.get("plen", 0)
    thin = plen < C.THIN_PROFILE_CHARS
    detailed = plen >= C.DETAILED_PROFILE_CHARS
    site, social = classify_links(rec.get("links", []))
    has_site = bool(site)
    pcp_focus = C.PCP_TICK in svcs and not active_ticks

    # --- tier ---
    reasons = []
    fitlbls = [lbl for k, lbl, _ in C.TRAITS if pts[k]]
    if fit == 0 or adult_only or thin:
        tier = "Cold"
        if adult_only: reasons.append("Bio mentions adults/seniors and never children.")
        elif thin: reasons.append("Very thin profile (little or no bio) — may be outdated.")
        else: reasons.append("No overlap with The Learnability's services in the public profile.")
    elif fit >= C.HOT_MIN_FIT and (target or recent or hit["virtual"]) and not hit["full"]:
        tier = "Hot"
        why = f"Fit {fit}/5 ({', '.join(fitlbls).lower()})."
        drivers = []
        if target: drivers.append(", ".join(C.COMMUNITY_LABEL[c] for c in communities if c in C.TARGET_COMMUNITIES) + " community (we've won referrals here)")
        if recent: drivers.append(f"freshly active (trained {ty})")
        if hit["virtual"]: drivers.append("works virtually")
        reasons.append(why + " Prioritised: " + "; ".join(drivers) + ".")
    else:
        tier = "Warm"
        reasons.append(f"Fit {fit}/5 ({', '.join(fitlbls).lower()}).")
        if hit["full"]:
            reasons.append("Waitlisted / not accepting right now — recheck later.")
        elif fit >= C.HOT_MIN_FIT:
            reasons.append("No prioritisation signal yet (not a target-community match, not recently trained, no mention of virtual).")
    if pcp_focus:
        reasons.append("Planning-focused (person-centred plans) rather than ongoing facilitation.")

    priority = (fit * 10 + (8 if target else 0) + (3 if recent else 0)
                + (2 if hit["virtual"] else 0) + (2 if capacity else 0)
                + (1 if has_site else 0) + (1 if detailed else 0) - (4 if hit["full"] else 0))

    return {
        "pts": pts, "score": fit, "tier": tier, "why": reasons, "evidence": evidence,
        "communities": communities, "comm_ev": comm_ev, "target": target,
        "trained_year": ty, "social": social, "site": site,
        "priority": priority,
        "flags": {"adult_only": adult_only, "full": hit["full"], "thin": thin,
                  "pcp_focus": pcp_focus, "recent": recent, "detailed": detailed,
                  "has_site": has_site, "codes": codes},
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
    out.sort(key=lambda x: (-{"Hot": 2, "Warm": 1, "Cold": 0}[x["tier"]], -x["priority"], -x["score"], x["name"].lower()))

    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, "facilitators.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))

    tiers = {t: sum(1 for x in out if x["tier"] == t) for t in ("Hot", "Warm", "Cold")}
    trait_counts = {k: sum(1 for x in out if x["pts"].get(k)) for k in NEED}
    signal_counts = {
        "virtual": sum(1 for x in out if x["pts"].get("virtual")),
        "capacity": sum(1 for x in out if x["pts"].get("capacity")),
        "target_community": sum(1 for x in out if x["target"]),
        "recent": sum(1 for x in out if x["flags"]["recent"]),
        "has_site": sum(1 for x in out if x["flags"]["has_site"]),
        "has_social": sum(1 for x in out if x["social"]),
    }
    community_counts = {c: sum(1 for x in out if c in x["communities"]) for c in C.COMMUNITY_LABEL}
    by_rc = {}
    for x in out:
        for rc in x["rcs"]:
            d = by_rc.setdefault(rc, {"total": 0, "Hot": 0, "Warm": 0, "Cold": 0})
            d["total"] += 1; d[x["tier"]] += 1
    summary = {
        "built": datetime.date.today().isoformat(),
        "fetched": meta.get("fetched"), "directory_total": meta.get("total"),
        "count": len(out), "raw_listings": len(raw["records"]), "tiers": tiers, "trait_counts": trait_counts,
        "signal_counts": signal_counts, "community_counts": community_counts,
        "community_label": C.COMMUNITY_LABEL, "target_communities": sorted(C.TARGET_COMMUNITIES),
        "located": {k: sum(1 for x in out if x["loc"] == k) for k in ("zip", "rc_guess", "out_of_state", "none")},
        "by_rc": by_rc,
        "regional_centers": {k: {"name": v[0], "city": v[1], "lat": v[2], "lon": v[3]} for k, v in C.REGIONAL_CENTERS.items()},
        "traits": [{"k": k, "label": l, "rule": d} for k, l, d in C.TRAITS],
        "next_action": C.NEXT_ACTION, "sources": C.SOURCES,
        "recent_year": C.RECENT_TRAINED_YEAR,
    }
    json.dump(summary, open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    cols = (["tier", "fit_score", "name", "org", "city", "zip", "rcs", "services", "langs",
             "target_communities", "trained_year"] + NEED +
            ["virtual", "open_capacity", "cost", "phone", "email", "web", "social", "profile", "why"])
    with open(os.path.join(OUT, "leads.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(cols)
        for x in out:
            w.writerow([x["tier"], x["score"], x["name"], x["org"], x["city"], x["zip"], "; ".join(x["rcs"]),
                        "; ".join(x["services"]), "; ".join(x["langs"]),
                        "; ".join(C.COMMUNITY_LABEL[c] for c in x["communities"]), x["trained_year"] or ""]
                       + [int(x["pts"].get(k, False)) for k in NEED]
                       + [int(x["pts"].get("virtual", False)), int(x["pts"].get("capacity", False)),
                          x["cost"], x["phone"], x["email"], x["web"],
                          "; ".join(l["url"] for l in x["social"]), x["profile"], " ".join(x["why"])])
    print(f"{len(out)} facilitators · tiers {tiers}")
    print("fit traits:", trait_counts)
    print("signals:", signal_counts)
    print("communities:", community_counts)
    print("located:", summary["located"])


if __name__ == "__main__":
    main()
