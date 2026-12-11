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
    # no usable ZIP: fall back to the first regional center they serve (marked as a guess)
    for rc in rec.get("rcs", []):
        if rc in C.REGIONAL_CENTERS:
            _, city, lat, lon = C.REGIONAL_CENTERS[rc]
            return (*jitter(rec["id"], lat, lon, 4000), "rc_guess", city, "")
    return (None, None, "none", "", "")


def score(rec):
    snip = rec.get("snip", {})
    hit = {k: bool(snip.get(k) and RX[k].search(snip[k])) for k in RX}
    svcs = set(rec.get("services", []))
    evidence = {}

    pts = {}
    pts["school"] = hit["school"]
    if hit["school"]:
        evidence["school"] = snip["school"]

    active_ticks = sorted(svcs & C.ACTIVE_SERVICE_TICKS)
    pts["codes"] = bool(active_ticks) or hit["codes"]
    if active_ticks:
        evidence["codes"] = "Directory tick: " + ", ".join(active_ticks)
    elif hit["codes"]:
        evidence["codes"] = snip["codes"]

    pts["edu"] = hit["edu"]
    if hit["edu"]:
        evidence["edu"] = snip["edu"]

    pts["virtual"] = hit["virtual"]
    if hit["virtual"]:
        evidence["virtual"] = snip["virtual"]

    pts["capacity"] = hit["capacity"] and not hit["full"]
    if pts["capacity"]:
        evidence["capacity"] = snip["capacity"]
    if hit["full"]:
        evidence["full"] = snip["full"]

    total = sum(pts.values())
    adult_only = hit["adult"] and not hit["school"]
    if adult_only:
        evidence["adult"] = snip["adult"]
    thin = rec.get("plen", 0) < C.THIN_PROFILE_CHARS
    pcp_focus = C.PCP_TICK in svcs and not active_ticks
    ongoing = bool(active_ticks)

    reasons = []
    if total >= 4 and pts["school"] and pts["capacity"] and ongoing:
        tier = "Hot"
        reasons.append(f"Scores {total}/5, serves school-age kids, shows open capacity and manages ongoing SDP budgets.")
    elif total <= 2 or adult_only or hit["full"] or thin:
        tier = "Cold"
        if total <= 2: reasons.append(f"Scores only {total}/5 on fit.")
        if adult_only: reasons.append("Bio mentions adults/seniors and never children.")
        if hit["full"]: reasons.append("Bio mentions a waitlist or not accepting clients.")
        if thin: reasons.append("Very thin profile (little or no bio) — may be outdated.")
    else:
        tier = "Warm"
        reasons.append(f"Scores {total}/5 on fit.")
        if total >= 4:
            missing = [lbl for k, lbl in (("school", "school-age focus"), ("capacity", "open capacity"))
                       if not pts[k]]
            if not ongoing: missing.append("ongoing budget management")
            reasons.append("Not Hot yet: no public sign of " + " or ".join(missing) + ".")
    if pcp_focus:
        reasons.append("Planning-focused (person-centred plans) rather than ongoing facilitation.")

    return {"pts": pts, "score": total, "tier": tier, "why": reasons, "evidence": evidence,
            "flags": {"adult_only": adult_only, "full": hit["full"], "thin": thin, "pcp_focus": pcp_focus}}


def norm_name(n):
    n = re.sub(r",.*$", "", n.lower())            # drop ", MA", ", PhD, BCBA" etc.
    return re.sub(r"[^a-z]", "", n)


def dedupe(recs):
    """Many people list themselves 2-4 times. Merge listings with the same name, or the same
    email where the surnames match (e.g. 'Stella Ramirez' / 'Vilma Stella Ramirez').
    Keep the fullest profile, union regional centers / services / languages / snippets."""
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
        snip = {}
        for r in sorted(grp, key=lambda r: -r.get("plen", 0)):
            for k, v in r.get("snip", {}).items():
                snip.setdefault(k, v)
        m["snip"] = snip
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
            "web": r.get("web", ""), "trained": r.get("trained", ""), "bio": r.get("bio", ""),
            "profile": C.SOURCES["sdp_network"]["url"] + "?id=" + r["id"],
            "listings": r.get("listings", 1),
            **s,
        })
    out.sort(key=lambda x: (-{"Hot": 2, "Warm": 1, "Cold": 0}[x["tier"]], -x["score"], x["name"].lower()))

    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, "facilitators.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))

    tiers = {t: sum(1 for x in out if x["tier"] == t) for t in ("Hot", "Warm", "Cold")}
    trait_counts = {k: sum(1 for x in out if x["pts"][k]) for k, _, _ in C.TRAITS}
    by_rc = {}
    for x in out:
        for rc in x["rcs"]:
            d = by_rc.setdefault(rc, {"total": 0, "Hot": 0, "Warm": 0, "Cold": 0})
            d["total"] += 1; d[x["tier"]] += 1
    cut = sorted((x["score"] for x in out), reverse=True)[max(0, len(out) // 5 - 1)]
    summary = {
        "built": datetime.date.today().isoformat(),
        "fetched": meta.get("fetched"), "directory_total": meta.get("total"),
        "count": len(out), "raw_listings": len(raw["records"]), "tiers": tiers, "trait_counts": trait_counts,
        "top20_cutoff_score": cut,
        "located": {k: sum(1 for x in out if x["loc"] == k) for k in ("zip", "rc_guess", "out_of_state", "none")},
        "by_rc": by_rc,
        "regional_centers": {k: {"name": v[0], "city": v[1], "lat": v[2], "lon": v[3]} for k, v in C.REGIONAL_CENTERS.items()},
        "traits": [{"k": k, "label": l, "rule": d} for k, l, d in C.TRAITS],
        "next_action": C.NEXT_ACTION, "sources": C.SOURCES,
    }
    json.dump(summary, open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    cols = ["tier", "score", "name", "org", "city", "zip", "rcs", "services", "langs", "cost", "phone", "email",
            "web", "profile", "school", "codes", "edu", "virtual", "capacity", "why"]
    with open(os.path.join(OUT, "leads.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(cols)
        for x in out:
            w.writerow([x["tier"], x["score"], x["name"], x["org"], x["city"], x["zip"], "; ".join(x["rcs"]),
                        "; ".join(x["services"]), "; ".join(x["langs"]), x["cost"], x["phone"], x["email"],
                        x["web"], x["profile"], *[int(x["pts"][k]) for k, _, _ in C.TRAITS], " ".join(x["why"])])
    print(f"{len(out)} facilitators · tiers {tiers} · traits {trait_counts} · top-20% cutoff score {cut}")
    print("located:", summary["located"])


if __name__ == "__main__":
    main()
