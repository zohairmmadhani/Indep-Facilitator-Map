"""
Every rule the scorer uses lives here, in the open, so anyone can read or edit it.

"No black box": each point an Independent Facilitator (IF) earns traces to
(a) a field they filled in on their public directory profile, or
(b) a phrase in their own public bio that matches one of the patterns below.
The matching phrase is saved as evidence and shown in the app.

Dec 2026 rebuild: patterns now run over the FULL profile text (not a 120-char
snippet), the fit score measures overlap with The Learnability's services, and
separate signals (target community, how recently the IF was trained, profile
effort, own website / social presence) feed the Hot/Warm/Cold tiering.
"""

# ---------------------------------------------------------------------------
# Sources
# ---------------------------------------------------------------------------
SOURCES = {
    "sdp_network": {
        "label": "The SDP Network — Independent Facilitator directory (run by PPL for California DDS)",
        "url": "https://www.thecasdpnetwork.org/independent-facilitators/",
        "note": "Public, no login. Profiles are written by each facilitator.",
    },
    "zip_centroids": {
        "label": "US ZIP code centroids — `zipcodes` Python package (bundled USPS/Census data)",
        "url": "https://pypi.org/project/zipcodes/",
        "note": "Pins sit at the centre of the facilitator's listed ZIP code, not a street address.",
    },
    "regional_centers": {
        "label": "California DDS — list of the 21 Regional Centers",
        "url": "https://www.dds.ca.gov/rc/listings/",
        "note": "Pin = approximate head-office city. Used only for the map overlay and for IFs with no ZIP.",
    },
    "rubric": {
        "label": "The Learnability fit model — service overlap + target communities (supplied by the user, Dec 2026)",
        "url": "https://thelearnability.com/our-services/",
        "note": "Blended lead score: network/reach (how lucrative to land) + pain points (why they'd want us) + readiness − penalties. Weights supplied by the user, Dec 2026.",
    },
}

# ---------------------------------------------------------------------------
# PATTERNS — case-insensitive regexes run over the full profile text
# (bio + "Qualifications, training and certificates" + notes + rate).
# ---------------------------------------------------------------------------
PATTERNS = {
    # --- the five service-fit traits (the /5 score): needs The Learnability serves ---
    "school": r"\b((?<!adult )child(ren)?|(?<!adult )kids?|youth|teen(ager)?s?|adolescen\w*|students?|school[- ]age\w*|pediatric\w*|minors?|transition[- ]age|TAY|K-12|elementary|middle school|high school|early start|young (children|people))\b",
    "academics": r"\b(tutor\w*|academic\w*|homework|curricul\w*|maths?|mathematics|algebra|geometry|calculus|arithmetic|numeracy|dyscalculia|STEM|literacy|phonics|study skills|grade[- ]level|subjects?|test[- ]?prep\w*|\bSAT\b|\bACT\b|college prep\w*|learning (loss|support|coach\w*))\b",
    "nonverbal": r"\b(non[- ]?verbal|non[- ]?speaking|minimally verbal|pre[- ]?verbal|AAC|augmentative( and alternative)? communication|PECS|speech[- ]?generating|communication device|picture exchange|apraxia|selective\s+mut\w*)\b",
    "behavioral": r"\b(behavior\w*|behaviour\w*|\bABA\b|applied behavior\w*|BCBA|\bRBT\b|board certified behavior|social skills?|challenging behavior\w*|positive behavior\w*|self[- ]?regulation|emotional regulation|co[- ]?regulation|de[- ]?escalat\w*|replacement behavior\w*|functional behavior\w*|coping skills?|social[- ]emotional|\bSEL\b)\b",
    "edu": r"\b(IEPs?|individuali[sz]ed education\w*|special(ized)? ed(ucation)?|SPED|autis\w*|\bASD\b|\b504\b|\bIDEA\b|educators?|teach(er|ers|ing)|school psycholog\w*|learning (disabilit\w*|differences?)|dyslexi\w*|ADHD|BCBA|RBT|paraeducator|paraprofessional|(my|our) (son|daughter|child|children|kids?|grandson|granddaughter)|parent of|mother of|father of|mom of|dad of)\b",

    # --- operational / readiness signals (shown, used in tiering, not in the /5) ---
    "virtual": r"\b(virtual(ly)?|zoom|remote(ly)?|online|telehealth|video (calls?|conferenc\w*|meetings?)|hybrid|google meet)\b",
    "capacity": r"\b(accepting (new )?(clients|families|participants|consumers)|taking (on )?new|now (accepting|enrolling)|currently accepting|openings? (for|available)|(host|hold|lead|run|offer|present)\w* (free |monthly |regular )?(orientations?|trainings?|info(rmation(al)?)? sessions?)|workshops?|webinars?|support groups?|grupos? de apoyo)\b",
    "full": r"\b(wait ?list\w*|waiting list|not (currently )?(accepting|taking)|full caseload|at capacity|no (new )?openings)\b",
    "adult": r"\b(adults?|seniors?|older adults|aging|elderly)\b",
    "codes": r"\b(099|340|ongoing (independent )?facilitation|spending plans?|pre-?enrollment|transition (into|to|support)\w*)\b",

    # --- NETWORK / REACH signals (how lucrative to land — a big referral network) ---
    # Programs they RUN (a built-in audience), not trainings they merely attended.
    "groups": r"\b(workshops?|webinars?|support groups?|grupos? de apoyo|seminars?|boot\s?camps?|cohorts?|parent (nights?|caf[eé]s?|groups?)|(host|hold|lead|run|offer|present|facilitat(e|es|ed|ing)|teach|provid\w*|conduct)s?\s+(free |monthly |weekly |regular )?(trainings?|orientations?|classes|info(rmation(al)?)? sessions?))\b",
    "accepting": r"\b(accepting (new )?(clients|families|participants|consumers)|taking (on )?new|now (accepting|enrolling)|currently accepting|openings? (for|available)|available to take (on )?)\b",
    "org": r"\b(non[- ]?profit|501\s?\(?c\)?\s?\(?3\)?|organization|our (team|staff|organization|agency|practice)|we are|we're a|our mission|founder|co[- ]?founder|executive director|\bnetwork\b|coalition|association|\bagency\b|collective|\bLLC\b|\bInc\b|\.org\b|and associates|&\s?associates)\b",
    "statewide": r"\b(statewide|all (21|twenty[- ]one) regional centers?|throughout california|across california|anywhere in california|serv\w* .{0,20}\bcounties\b|every regional center)\b",

    # --- PAIN signals (why they'd want us — an angle for outreach) ---
    "navigate": r"\b(navigat\w*|overwhelm\w*|confus\w*|complex|complicated|maze|daunting|frustrat\w*|lost in|don'?t know where|where to (start|turn|begin)|red tape|fall(ing)? through the cracks|stressf\w*)\b",
    "struggle": r"\b(strugg\w*|falling behind|behind in (school|reading|math|class)|learning loss|catch(ing)? up|below grade|gaps? in (learning|skills|education)|not meeting .{0,15}(iep|academic) goals|regress\w*|academic\w* (challeng|strugg|need|gap))\b",
    "transition": r"\b(transition[- ]age|transition (to|into) adult\w*|high[- ]school|college[- ]bound|college prep\w*|post[- ]secondary|young adults?|age(s)? 14|14[- ]22|life skills|independent living)\b",
}

# Directory "Services Provided" ticks that count as actively building/updating
# spending plans (the closest public proxy for Service Codes 099 / 340).
ACTIVE_SERVICE_TICKS = {"Ongoing Independent Facilitation", "Spending Plan Development"}
PCP_TICK = "Person Centered Plan (PCP) Development"

# The five service-fit traits, one point each (max fit score = 5).
TRAITS = [
    ("school", "Serves school-age kids",
     "Bio mentions children, youth, teens, students, school age, K-12 or transition-age."),
    ("academics", "Academic / subject tutoring",
     "Bio mentions tutoring, academics, homework, math, STEM, literacy, study skills or test prep — "
     "the subjects The Learnability teaches (not just English)."),
    ("nonverbal", "Nonverbal / AAC communication",
     "Bio mentions nonverbal or nonspeaking clients, AAC, communication devices, PECS or apraxia."),
    ("behavioral", "Behavioral & social-skills support",
     "Bio mentions behavior support, ABA, BCBA/RBT, social skills, self-regulation or social-emotional work."),
    ("edu", "Special-ed / IEP background",
     "Bio mentions IEPs, special education, autism, teaching, ADHD/dyslexia, or being the parent of a child with a disability."),
]

# ---------------------------------------------------------------------------
# Target communities — The Learnability has historically won referrals here, so
# a match is a strong prioritisation signal.  Detected from the directory's
# "Languages Supported" field first, then from phrases in the bio.
# South Asian has NO directory language field, so it is bio-only and weaker.
# ---------------------------------------------------------------------------
TARGET_COMMUNITIES = {"hispanic", "korean", "vietnamese", "south_asian"}

COMMUNITY_LANGS = {
    "hispanic":   {"Spanish", "Spanish Creole"},
    "korean":     {"Korean"},
    "vietnamese": {"Vietnamese"},
    "south_asian": set(),  # the directory lists no South Asian language
}

COMMUNITY_BIO = {
    "hispanic":   r"\b(latin[ao@x]?\w*|hispanic|spanish[- ]speaking|español|espanol|habla español|bilingual (english[ /]+)?spanish)\b",
    "korean":     r"\b(korean|한국|한인)\b",
    "vietnamese": r"\b(vietnam\w*|tiếng việt|nguoi viet)\b",
    "south_asian": r"\b(south asian|desi|hindi|punjabi|urdu|gujarati|gujrati|tamil|telugu|bengali|marathi|malayalam|kannada|pakistani|bangladeshi|sri lankan|nepali)\b",
}

COMMUNITY_LABEL = {
    "hispanic": "Hispanic / Spanish-speaking",
    "korean": "Korean",
    "vietnamese": "Vietnamese",
    "south_asian": "South Asian",
}

# ---------------------------------------------------------------------------
# LEAD SCORE — one editable weight per factor, grouped.  The tier blends
# "how lucrative to land" (network/reach) with "why they'd want us" (pain),
# plus a little engagement-readiness, minus penalties.  Every weight is here
# in plain text so it can be tuned; nothing is hidden in the scorer.
# ---------------------------------------------------------------------------
THIN_PROFILE_CHARS = 60       # bio + qualifications shorter than this = thin / outdated
DETAILED_PROFILE_CHARS = 600  # longer than this = a serious, marketing-minded profile
RECENT_TRAINED_YEAR = 2024    # trained/registered this year or later = freshly active
RC_STATEWIDE = 9              # serving this many of the 21 regional centers = near-statewide reach
RC_REGIONAL = 3               # this many = regional reach

WEIGHTS = {
    # --- Network / reach: how lucrative the partner is to land ---
    "rc_statewide":   3,   # serves RC_STATEWIDE+ regional centers
    "rc_regional":    2,   # serves RC_REGIONAL..RC_STATEWIDE-1
    "rc_multi":       1,   # serves 2
    "groups":         3,   # runs workshops / webinars / support groups (one-to-many audience)
    "org_team":       2,   # organisation / nonprofit / team / network, not a lone name
    "website":        1,
    "social":         1,
    "multi_listing":  1,   # listed 2+ times in the directory (actively marketing)
    "multilingual":   1,   # supports 2+ languages (broader reach)
    "statewide":      1,   # bio claims statewide / all-RC coverage
    # --- Pain: why they'd want The Learnability ---
    "gap_tutoring":   3,   # serves school-age kids but doesn't tutor -> we fill the academic gap
    "overwhelmed":    2,   # serves families navigating an overwhelming/confusing system
    "overloaded":     2,   # waitlisted / at capacity -> stretched, we take academic load off
    "solo":           1,   # lone operator, limited bandwidth
    "transition":     1,   # transition-age / high-school youth (academic + independence need)
    "support_needs":  1,   # behavioral / special-ed / nonverbal needs we can support learning around
    "struggle":       2,   # explicitly names academic struggle / learning loss
    # --- Engagement readiness (old factors, down-weighted) ---
    "virtual":          2, # works online — matches our delivery
    "recent":           1, # freshly active (trained 2024+)
    "accepting":        1, # explicitly accepting new clients
    "detailed":         1, # serious, marketing-minded profile
    "target_community": 1, # kept, but no longer dominating (was +8)
    # --- Penalties ---
    "thin":          -4,   # near-empty / outdated profile
    "adult_only":    -3,   # adults/seniors only — few school-age families to refer
}

# Factor metadata for the app: group, label, and a one-line explanation.
FACTORS = [
    # key, group, label, explanation
    ("rc_reach",      "network", "Regional-center reach",         "How many of California's 21 Regional Centers they serve — their geographic footprint."),
    ("groups",        "network", "Runs group programs",           "Hosts workshops, webinars or support groups — a built-in audience of families."),
    ("org_team",      "network", "Organisation / team",           "Presents as an org, nonprofit or team, not a lone facilitator."),
    ("website",       "network", "Own website",                   "Links their own website — actively marketing."),
    ("social",        "network", "Social presence",               "Links their own social accounts."),
    ("multi_listing", "network", "Multiple directory listings",   "Listed themselves 2+ times — actively promoting."),
    ("multilingual",  "network", "Multilingual",                  "Supports 2+ languages — reaches broader communities."),
    ("statewide",     "network", "Claims statewide coverage",     "Bio says they work across California / all regional centers."),
    ("gap_tutoring",  "pain",    "Needs an academic partner",     "Serves school-age kids but isn't a tutor — their families need the help we provide."),
    ("overwhelmed",   "pain",    "Families navigating an overwhelming system", "Describes helping families through a confusing/overwhelming system — a concrete thing we offload."),
    ("overloaded",    "pain",    "Stretched / waitlisted",        "At capacity or waitlisted — partnering lets them offer families more without more of their time."),
    ("solo",          "pain",    "Solo operator",                 "Works alone — limited bandwidth to support every family's academics."),
    ("transition",    "pain",    "Transition-age / high-school youth", "Serves older youth who need academic and independence support."),
    ("support_needs", "pain",    "Behavioral / special-ed needs", "Serves clients with behavioral or learning needs we can tutor around."),
    ("struggle",      "pain",    "Names academic struggle",       "Explicitly mentions learning loss, falling behind or unmet academic goals."),
    ("virtual",       "ready",   "Works virtually",               "Mentions virtual/online — matches our online delivery."),
    ("recent",        "ready",   "Freshly active",                "Registered as an IF in 2024+ — likely still building a client base."),
    ("accepting",     "ready",   "Accepting new clients",         "Says they're taking new clients right now."),
    ("detailed",      "ready",   "Detailed profile",              "A long, marketing-minded profile — a serious operator."),
    ("target_community", "ready", "Target community",             "Serves a community we've historically won referrals in (kept as a minor plus)."),
    ("thin",          "penalty", "Thin / outdated profile",       "Almost no bio — little to go on; likely inactive."),
    ("adult_only",    "penalty", "Adults/seniors only",           "Mentions adults/seniors and never children — few school-age families to refer."),
]
GROUP_LABEL = {"network": "Network & reach (how lucrative to land)",
               "pain": "Pain points (why they'd want us)",
               "ready": "Engagement readiness",
               "penalty": "Penalties"}

# Tier cut-offs on the blended lead score (tuned to the current directory:
# Hot ~ top 16%, a workable shortlist). Scores currently run about -6..21.
TIER_CUTOFFS = {"Hot": 12, "Warm": 8}   # Hot >= 12, Warm 8-11, Cold < 8

NEXT_ACTION = {
    "Hot": "Send the 1-page vendor sheet now and offer a 10-minute intro call or a free-trial link for one of their families.",
    "Warm": "Add to a monthly value check-in; share a Learnability Parent Guide article they can pass on to parents.",
    "Cold": "Deprioritise or archive; revisit only if their profile changes.",
}

# ---------------------------------------------------------------------------
# "Why now" — recent, real, CITED developments that make the pitch timely.
# These are market-level (statewide, or by county); the directory has no
# per-facilitator news. Each is a starting point to verify before sending,
# not a claim about a specific person. Dates/figures as of the source.
# ---------------------------------------------------------------------------
WHY_NOW = {
    "statewide": [
        {"id": "esser",
         "when": "school-age",
         "text": "Federal pandemic relief (ESSER) that paid for a lot of school tutoring had to be committed by Sept 30, 2024, and many California districts have cut tutoring since — so families are looking for academic support elsewhere.",
         "source": "https://www.edweek.org/policy-politics/esser-is-ending-which-investments-accomplished-the-most/2024/09", "date": "2024"},
        {"id": "sped",
         "when": "always",
         "text": "California's special-education caseloads keep climbing (15% of students in 2024-25, up from 13% in 2018-19) while districts face budget gaps and special-ed staffing shortages — students are getting less 1:1 academic help at school.",
         "source": "https://edsource.org/2026/california-special-education-funding-crisis/764597", "date": "2026"},
        {"id": "sdp",
         "when": "always",
         "text": "SDP enrollment is growing fast (7,459 statewide as of July 2025, up from ~6,100 in January 2025) and a March 2026 DDS directive is pushing to enroll more — a growing pool of families with budgets that can fund tutoring.",
         "source": "https://www.dds.ca.gov/services/self-determination-program/", "date": "2025-2026"},
    ],
    "county": {
        "Fresno": {
            "text": "Fresno Unified opened the 2026 school year with a $23M budget gap and layoff notices hitting student-support roles — widening the gap families need to fill privately.",
            "source": "https://edsource.org/2026/fresno-unified-starts-the-school-year-with-a-23-million-budget-gap/764136", "date": "2026"},
    },
}

# ---------------------------------------------------------------------------
# California's 21 Regional Centers, keyed by the short name the directory uses.
# lat/lon = approximate head-office city (assumption, for the overlay only).
# ---------------------------------------------------------------------------
REGIONAL_CENTERS = {
    "Alta California":   ("Alta California Regional Center", "Sacramento", 38.5816, -121.4944),
    "Central Valley":    ("Central Valley Regional Center", "Fresno", 36.7378, -119.7871),
    "East Bay":          ("Regional Center of the East Bay", "San Leandro", 37.7249, -122.1561),
    "Eastern LA":        ("Eastern Los Angeles Regional Center", "Alhambra", 34.0953, -118.1270),
    "Far Northern":      ("Far Northern Regional Center", "Redding", 40.5865, -122.3917),
    "Frank Lanterman":   ("Frank D. Lanterman Regional Center", "Los Angeles", 34.0617, -118.3000),
    "Golden Gate":       ("Golden Gate Regional Center", "San Francisco", 37.7900, -122.4000),
    "Harbor":            ("Harbor Regional Center", "Torrance", 33.8358, -118.3406),
    "Inland":            ("Inland Regional Center", "San Bernardino", 34.1083, -117.2898),
    "Kern":              ("Kern Regional Center", "Bakersfield", 35.3733, -119.0187),
    "North Bay":         ("North Bay Regional Center", "Napa", 38.2975, -122.2869),
    "North LA County":   ("North Los Angeles County Regional Center", "Chatsworth", 34.2572, -118.6012),
    "Orange County":     ("Regional Center of Orange County", "Santa Ana", 33.7455, -117.8677),
    "Redwood Coast":     ("Redwood Coast Regional Center", "Eureka", 40.8021, -124.1637),
    "San Andreas":       ("San Andreas Regional Center", "Campbell / San Jose", 37.2872, -121.9500),
    "San Diego":         ("San Diego Regional Center", "San Diego", 32.8200, -117.1400),
    "San Gabriel/Pomona": ("San Gabriel/Pomona Regional Center", "Pomona", 34.0551, -117.7500),
    "South Central LA":  ("South Central Los Angeles Regional Center", "Los Angeles", 33.9900, -118.2800),
    "Tri Counties":      ("Tri-Counties Regional Center", "Santa Barbara", 34.4208, -119.6982),
    "Valley Mountain":   ("Valley Mountain Regional Center", "Stockton", 37.9577, -121.2908),
    "Westside":          ("Westside Regional Center", "Culver City", 33.9900, -118.3900),
}
