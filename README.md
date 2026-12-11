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
pinned at the centre of the ZIP code on their profile, coloured by lead tier.
The tier combines **service fit** (how well their work overlaps what The
Learnability teaches) with **priority signals** (target community, how recently
they were trained, whether they work virtually):

| Tier | Rule | Next action |
|---|---|---|
| 🔴 **Hot** | Fits **2+** of our service traits **and** has a priority signal (target community, freshly active, or works virtually) **and** not waitlisted / adults-only / a thin profile | Send 1-page vendor sheet, offer 10-min intro call or free-trial link |
| 🟠 **Warm** | Some real service fit (1+ trait) but no priority signal yet, or currently waitlisted | Monthly value check-in + a Parent Guide article |
| ⚪ **Cold** | No overlap with our services, or adults/seniors only, or an almost empty profile | Deprioritise / archive |

Click any facilitator to see: their fit score, a ✓/– for each trait **with the
exact quote that earned it**, the priority signals, contact details (incl. any
website/social they list), and a link back to their directory profile.

### Service fit — one point per trait (max 5)

How well each facilitator's own words overlap with what The Learnability serves.
All patterns run over the **full** profile text.

| Trait | How it's detected |
|---|---|
| Serves school-age kids | Bio mentions children, youth, teens, students, school age, K-12, transition-age… |
| Academic / subject tutoring | Bio mentions tutoring, academics, homework, **math**, STEM, literacy, study skills or test prep — the subjects we teach (not just English) |
| Nonverbal / AAC communication | Bio mentions nonverbal/nonspeaking clients, AAC, communication devices, PECS or apraxia |
| Behavioral & social-skills support | Bio mentions behavior support, ABA, BCBA/RBT, social skills, self-regulation or social-emotional work |
| Special-ed / IEP background | Bio mentions IEPs, special ed, autism, teaching, ADHD/dyslexia, or being the parent of a child with a disability |

### Priority signals (used for tiering, not the /5)

| Signal | What it means |
|---|---|
| **Target community** | Serves a community we've historically won referrals in — **Hispanic, Korean, Vietnamese or South Asian**. From the directory's Languages field, or phrases in the bio. *South Asian is bio-only and weaker* — the directory lists no South Asian language. |
| Works virtually | Mentions virtual/Zoom/online/remote — a plus because our tutoring is online |
| Open capacity | Says they're accepting clients or run open sessions (and no waitlist phrase) |
| Freshly active | Registered as an IF in 2024 or later — likely still building a client base (from the "IF trained" date) |
| Own website / social | Links their own site or social accounts — actively marketing |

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
  evidence usually means "didn't say", not "doesn't do". This bites hardest on
  **virtual** and **open capacity**: only ~4–5% of profiles use those words, even
  though far more facilitators surely work online and want clients. Treat those
  two as weak positive signals, never as disqualifiers.
- **South Asian is a weak signal.** The directory has no South Asian language
  field (it lists Spanish, Korean, Vietnamese, Chinese, Armenian, Tagalog…), so
  South Asian is detected only from bio phrases (Hindi, Punjabi, Urdu…) and will
  undercount. Hispanic, Korean and Vietnamese come from the Languages field and
  are reliable.
- **Social = only what they listed.** We capture a facilitator's own website and
  social links **when they put them on their directory profile**. We don't crawl
  LinkedIn/Facebook/Instagram (login-walled, and against their terms).
- **No caseload data.** The directory does not publish how many cases anyone has
  handled, so nobody is ranked by experience or how busy they are. "Freshly
  active" (the IF-trained date) is the closest honest proxy.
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

The fetcher now keeps the **full** profile text (so patterns match everything the
person wrote, not just the first sentence) plus every external link on the
profile — their website and any social accounts — minus the directory operator's
own footer links.
