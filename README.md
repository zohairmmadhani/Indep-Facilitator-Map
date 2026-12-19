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
The tier comes from one **lead score**: network + relevance + readiness − penalties.
Every weight lives in plain text in `pipeline/config.py`.

| Tier | Rule | Next action |
|---|---|---|
| 🔴 **Hot** | Lead score **8+** (top ~8%) | Reach out first |
| 🟠 **Warm** | Lead score **5–7** | Second wave |
| ⚪ **Cold** | Lead score **under 5** | Deprioritise |

Click any facilitator to see their score, **talking points**, the score breakdown
**with the exact quote behind each point**, contact details and a link back to
their directory profile.

### The lead score (every weight editable in `config.py`)

Only signals that are a directory field, or a phrase that held up when sampled by
hand, are scored.

| Group | Factor | Weight |
|---|---|---|
| Network | 5+ / 2–4 facilitators listed under the same organisation | +3 / +2 |
| Network | Runs group programs (hosting verb + workshop/support group) | +3 |
| Network | Ticked 9+ / 3–8 of 21 regional centers (self-declared) | +2 / +1 |
| Network | Own website / social accounts / multiple listings | +1 each |
| Relevance | Serves school-age kids (their own child doesn't count) | +3 |
| Relevance | Mentions academics / tutoring / math | +2 |
| Relevance | Special-ed/IEP experience / behavior & social skills / nonverbal-AAC | +1 each |
| Readiness | Works virtually / trained 2024+ / accepting clients / target-community language | +1 each |
| Penalty | Thin profile / adults-only | −4 / −3 |

Removed as unreliable: "organisation/team" guessed from LLC/Inc, "solo operator",
"overwhelmed families", "names academic struggle", "statewide claim", "detailed
profile", "multilingual", and "needs an academic partner" (an inference from silence).

### Talking points (no script)

Each lead carries a short list of facts for a call or email: organisation size,
regional centers, and each relevant thing they say, with the quote. Nothing is
inferred and no claims are made on The Learnability's behalf. The earlier drafted
email and "why now" hooks were removed: three of the four cited claims could not
be confirmed from their sources.

### Google Sheets export

`web/data/leads_sheet.csv` is a lean list for Google Sheets: Hot and Warm leads only,
with contact details, talking points, and empty **Status / Last contact / Notes**
columns for you. To refresh without losing your notes: download the sheet as CSV,
save it as `pipeline/data/sheet_notes.csv`, and re-run `pipeline/build.py` — your
three columns are carried over by the **ID** column.

`web/data/leads_sheet.xlsx` is the same list with three **editable variables** at the
top (clients per facilitator, share referred and signed up, revenue per family) and
an **Est. revenue / yr** column: facilitators in the organisation who serve kids ×
those three variables. The default variables are placeholders, not measured.

### Lead sheet (spreadsheet-style page)

`web/sheet.html` is a self-contained grid of every lead: sort, filter by tier or
status, edit the three revenue variables at the top, and type a status, date and
notes per lead. Click a name for the talking points. `web/sheet/` holds the same
page plus `leads.json` for hosting. Source: `web/sheet_app.html`. Columns can be
dragged to reorder and resized. It also shows **needs mentioned** on each profile
(autism, ADHD, behavior support…, with the quote) and any **other email/phone**
found on the facilitator's own website by `pipeline/fetch_contacts.py`.

### Ask the data (chat)

The map has a chat panel on the right (**✦ Ask the data**). Ask in plain English:
"who should I contact first in Orange County?", "which organisations list several
facilitators?", "make me a spreadsheet of Hot leads with an email".

- **Grounded facts, then advice.** The AI model picks from a short menu of lookups
  that run in the page: search, count, one facilitator, organisations, regional
  centers, overview, two file builders, a revenue calculator, an outreach-route model
  (organisations first / top scores first / school-age first), a whole-dataset digest
  for "what patterns do you see" questions, and an exact calculator. Every name and
  number comes from a lookup. On top of that it reasons like an adviser (what to do
  first, what the numbers mean) and says plainly when something is its judgment or an
  assumption rather than a fact in the data.
- **Knows what is on screen.** Each question carries a one-line note of the filters,
  the map view and the open facilitator, so "these", "here" and "this one" work.
- **Names link.** A facilitator's name opens them on the map; a regional center or a
  multi-facilitator organisation opens a summary card with its members.
- **New here?** The welcome screen has three instant answers (what the tool is, how to
  use it, where the data comes from) that need no AI, plus five starter questions.
- **Voice.** A microphone button dictates a question where the browser supports it
  (Chrome, Edge, Safari). It is hidden elsewhere.
- **No setup, no key in this repo.** Questions go through the shared relay
  (`br-demand-mapper-chat…workers.dev`, label `if-lead-map`), which holds the API key
  and records each question and answer. The page says so on the welcome screen.
- **Works on the published site only.** The relay ignores other addresses, so
  `standalone.html` opened from a folder shows a note instead of an answer.
- **Not sent to the chat:** your outreach status and notes. They stay in your browser,
  so the chat always uses the profile tier.
- Chats are saved in the browser (up to 40). Answers can be copied, tables downloaded,
  long lists exported as CSV. Open a facilitator to get ready-made questions about them.

The chat code is the last part of the script in `web/app.html` (search for
`Chat window ("Ask the data")`); the Anthropic SDK is `web/vendor/anthropic-sdk.js`.

**On the lead sheet too.** `web/sheet.html` (and `web/sheet/`) has the same chat as a
floating window: a **✦ Ask the data** button bottom-right opens it; drag the title bar
to move it and the left or top edge to resize it. The sheet itself is unchanged. It
uses the sheet's own rows, including the revenue estimate from the three yellow
numbers, and is labelled `if-lead-sheet` in the relay's logs. A name in an answer jumps
to that row, and a regional center or organisation name filters the sheet to its
rows. It has the same lookups, welcome screen and microphone as the map's chat. The
button only appears on the published site. The code sits in
`web/sheet_app.html` under the same `Chat window ("Ask the data")` heading.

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
  inferred from organisation size, group programs and regional centers ticked,
  not from an actual client count.
- **Keyword matching still errs.** The matchers were tightened and hand-sampled,
  but a few wrong hits remain (e.g. "CPR training for infants, children and adults"
  counts as serving kids). Read the quote before relying on a point.
- **Weights are judgement, not measured.** Nothing has been checked against which
  facilitators actually referred families.
- **Locations are ZIP-level.** Pins sit at the ZIP centre (slightly nudged so
  neighbours don't overlap). IFs with no ZIP are pinned at their first Regional
  Center's office and marked as a guess.
- **Duplicates merged.** The directory has 534 listings but many people list
  themselves 2–4 times. Listings with the same name (or same email + surname)
  are merged, leaving 427 distinct facilitators. A merge can occasionally be wrong.
- **Service codes are a proxy.** The directory doesn't publish DDS service codes.

---

## How it's built

```
pipeline/config.py             all rules, patterns, factor WEIGHTS, tier cut-offs, sources, RC list
pipeline/fetch_sdp_network.py  fetches the public directory -> pipeline/data/sdp_network_extract.json
pipeline/convert_browser_extract.py  (draft only) turns the browser-captured rows into the same extract file
pipeline/build.py              merges duplicates, geocodes ZIPs, rolls up organisations, scores/tiers, writes talking points -> web/data/*.json + leads.csv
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
