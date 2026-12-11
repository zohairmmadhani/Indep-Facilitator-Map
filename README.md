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
pinned at the centre of the ZIP code on their profile, coloured by **lead tier**.
The tier comes from one blended **lead score** that answers two questions at once:
**how lucrative is this partner to land** (the size of their referral network) and
**why would they want us** (pain points our online tutoring solves). Every weight
lives in plain text in `pipeline/config.py`.

| Tier | Rule | Next action |
|---|---|---|
| 🔴 **Hot** | Lead score **12+** — biggest network and/or strongest reason they'd want us (top ~11%) | Send 1-page vendor sheet, offer 10-min intro call or free-trial link |
| 🟠 **Warm** | Lead score **8–11** — moderate reach / pain | Monthly value check-in + a Parent Guide article |
| ⚪ **Cold** | Lead score **under 8** — small footprint, little reason/way to help, adults-only, or a near-empty profile | Deprioritise / archive |

Click any facilitator to see: their lead score, a **suggested outreach message**
built from their own factors, a **"why now"** hook, the full score breakdown **with
the exact quote behind each point**, contact details (incl. any website/social they
list), and a link back to their directory profile.

### The lead score (every weight editable in `config.py`)

All patterns run over the **full** profile text. A waitlisted facilitator scores
**up**, not down — they're stretched and need to offload academic help.

**Network / reach — how lucrative to land**

| Factor | Weight |
|---|---|
| Serves 9+ of 21 regional centers / 3–8 / 2 | +3 / +2 / +1 |
| Runs group programs (workshops, webinars, support groups) | +3 |
| Organisation / nonprofit / team | +2 |
| Own website / social / multiple listings / multilingual / "statewide" | +1 each |

**Pain — why they'd want us**

| Factor | Weight |
|---|---|
| Serves school-age kids but isn't a tutor (the gap we fill) | +3 |
| Names academic struggle / learning loss | +2 |
| Serves families navigating an overwhelming system | +2 |
| At capacity / waitlisted (stretched → we offload) | +2 |
| Solo operator / transition-age youth / behavioral-special-ed needs | +1 each |

**Engagement readiness** (down-weighted old factors): works virtually +2; freshly
active, accepting clients, detailed profile, target community (Hispanic/Korean/
Vietnamese/South Asian) +1 each.

**Penalties:** thin profile −4, adults-only −3.

### Suggested outreach message + "why now"

Each lead carries a ready-to-edit draft email assembled from its own factors — it
names the facilitator, their region and language, the specific reason we'd help, and
one **cited "why now"** hook about a recent change (e.g. the 2024 ESSER tutoring
funding cliff, rising special-ed caseloads, or SDP's fast enrolment growth). These
hooks are **market-level** (statewide or by county) because the directory has no
per-facilitator news — **verify before sending.** Copy the message with one click,
or export all of them (plus contacts and scores) via **⭳ CSV**.

### Outreach tracking (the "engagement" half of the tiers)

In each facilitator's panel you can mark what happened after you reached out
(opened, connected on LinkedIn, replied asking about pricing, no reply after two
follow-ups…). The tier updates live. **These notes are saved only in your own
browser** — nothing is sent anywhere. Use **⭳ CSV** to export your list with notes.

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
  active" (the IF-trained date) is the closest honest proxy. Network size is
  inferred from reach proxies (regional-center coverage, group programs, team,
  web/social), not from an actual follower or client count.
- **"Why now" is market-level, not personal.** The recent-change hooks are real,
  dated and cited, but they describe statewide or county trends (e.g. the 2024
  ESSER tutoring-funding cliff), not news about a specific facilitator — the
  directory carries no per-person news. **Verify a hook before sending.**
- **Draft messages are drafts.** Each suggested message is assembled from detected
  factors as a starting point. Read and edit it (and confirm the "why now") before
  you send — it is never auto-sent, and nothing leaves your browser.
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
pipeline/config.py             all rules, patterns, factor WEIGHTS, tier cut-offs, "why now" hooks, sources, RC list
pipeline/fetch_sdp_network.py  fetches the public directory -> pipeline/data/sdp_network_extract.json
pipeline/convert_browser_extract.py  (draft only) turns the browser-captured rows into the same extract file
pipeline/build.py              merges duplicates, geocodes ZIPs, scores/tiers, drafts outreach messages -> web/data/*.json + leads.csv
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
