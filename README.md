# IF Lead Map — California Independent Facilitators for The Learnability

**Draft.** A map-based lead finder that helps [The Learnability](https://thelearnability.com/our-services/)
(1-on-1 online tutoring) find the California **Independent Facilitators (IFs)** most
likely to recommend it to families in the **Self-Determination Program (SDP)**.

**▶ Live map:** https://zohairmmadhani.github.io/Indep-Facilitator-Map/
(or double-click `web/standalone.html` — it works offline with the data built in).

Same architecture and rule as the BioRender Demand Mapper, Toronto market mapper
and Corner Health tools:

> **No black box.** Every point on screen traces to a field on a facilitator's
> public directory profile, or a phrase quoted from their own public bio.
> Every rule is written in plain text in `pipeline/config.py` and can be edited.

---

## What's on the map

Every IF listed on **The SDP Network** directory (run by PPL for California DDS),
pinned at the centre of the ZIP code on their profile, coloured by lead tier:

| Tier | Profile rule (from the rubric) | Next action |
|---|---|---|
| 🔴 **Hot** | Fit 4–5 **and** serves school-age kids **and** shows open capacity **and** ticks ongoing facilitation / spending plans | Send 1-page vendor sheet, offer 10-min intro call or free-trial link |
| 🟠 **Warm** | Everything in between (fit 3–4, or planning-focused) | Monthly value check-in + a Parent Guide article |
| ⚪ **Cold** | Fit 0–2, or adults/seniors only, or a waitlist, or an almost empty profile | Deprioritise / archive |

Click any facilitator to see: their score, a ✓/– for each trait **with the exact
quote that earned it**, the best next action, contact details, and a link back to
their directory profile.

### Fit score — one point per trait

| Trait | How it's detected |
|---|---|
| School-age client focus | Bio mentions children, youth, teens, students, school age… |
| Active service codes (099 / 340) | Ticks "Ongoing Independent Facilitation" or "Spending Plan Development" on the directory (the directory has no service-code field, so this is a **proxy**), or bio mentions 099/340/spending plans/transition |
| Education / IEP background | Bio mentions IEPs, special ed, autism, teaching, ADHD/dyslexia, or being the parent of a child with a disability |
| Virtual-service comfort | Bio mentions virtual, Zoom, remote, online, hybrid… |
| Open client capacity | Bio says accepting/taking new clients, or runs workshops/webinars/orientations/support groups. Cancelled by "waitlist"/"not accepting" |

### Outreach tracking (the "engagement" half of the tiers)

In each facilitator's panel you can mark what happened after you reached out
(opened, connected on LinkedIn, replied asking about pricing, no reply after two
follow-ups…). The tier updates live, following the Hot/Warm/Cold engagement
column of the rubric. **These notes are saved only in your own browser** — nothing
is sent anywhere. Use **⭳ CSV** to export your list with your notes.

---

## Honest limits of this draft

- **One directory so far.** The SDP Network is the main public statewide IF
  directory. I could not find a public site called "Independent Facilitator Hub".
  Regional-center IF lists (e.g. Lanterman's LA County list) are mostly PDFs and
  are a good next source to merge in.
- **Missing ≠ no.** Scores only see what each IF chose to write. A trait with no
  evidence usually means "didn't say", not "doesn't do".
- **Locations are ZIP-level.** Pins sit at the ZIP centre (slightly nudged so
  neighbours don't overlap). IFs with no ZIP are pinned at their first Regional
  Center's office and marked as a guess.
- **Duplicates merged.** The directory has 534 listings but many people list
  themselves 2–4 times. Listings with the same name (or same email + surname)
  are merged, leaving 429 distinct facilitators. A merge can occasionally be wrong.
- **Service codes are a proxy.** The directory doesn't publish DDS service codes.

---

## How it's built

```
pipeline/config.py             all rules, patterns, tiers, sources, Regional Center list
pipeline/fetch_sdp_network.py  fetches the public directory -> pipeline/data/sdp_network_extract.json
pipeline/convert_browser_extract.py  (draft only) turns the browser-captured rows into the same extract file
pipeline/build.py              merges duplicates, geocodes ZIPs, scores, tiers -> web/data/*.json + leads.csv
pipeline/build_web.py          web/app.html -> web/index.html + web/standalone.html
web/                           the site GitHub Pages serves
```

Refresh the data:

```bash
pip install requests beautifulsoup4 zipcodes
python pipeline/fetch_sdp_network.py   # polite: one request a second, ~10 minutes
python pipeline/build.py
python pipeline/build_web.py
```

The fetcher keeps only what scoring needs: profile fields, a short bio opening,
and ~100-character evidence snippets around each rubric match.
