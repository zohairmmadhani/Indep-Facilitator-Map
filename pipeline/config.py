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
        "note": "Lead score: network + relevance to our services + readiness − penalties. Only hand-checked signals are scored.",
    },
}

# ---------------------------------------------------------------------------
# PATTERNS — case-insensitive regexes run over the full profile text
# (bio + "Qualifications, training and certificates" + notes + rate).
# ---------------------------------------------------------------------------
PATTERNS = {
    # --- what they work on (each one is shown with the quote that matched) ---
    # "school" hits written about the facilitator's OWN child ("mom of a teen")
    # are skipped in build.py — see PERSONAL_CONTEXT.
    "school": r"\b((?<!adult )child(ren)?(?!'s services|’s services| development| care)|(?<!adult )kids?|youth|teen(ager)?s?|adolescen\w*|(?<!university )(?<!college )students?|school[- ]age\w*|pediatric\w*|minors?|transition[- ]age|K-12|elementary|middle school|high school|early start|young (children|people))\b",
    # SAT / ACT must be upper-case, so "Lanterman Act" and "sat" no longer count.
    "academics": r"\b(tutor\w*|academic (support|skills?|goals?|success|needs?|progress|coach\w*|instruction)|homework|maths?|mathematics|algebra|geometry|calculus|arithmetic|numeracy|dyscalculia|(?<!financial )literacy|phonics|study skills|grade[- ]level|test[- ]?prep\w*|(?-i:SAT|ACT) prep\w*|college prep\w*|learning (loss|support|coach\w*))\b",
    "nonverbal": r"\b(non[- ]?verbal|non[- ]?speaking|minimally verbal|pre[- ]?verbal|AAC|augmentative( and alternative)? communication|PECS|speech[- ]?generating|communication device|picture exchange|apraxia|selective\s+mut\w*)\b",
    "behavioral": r"\b(behavior\w*|behaviour\w*|(?-i:ABA)\b|applied behavior\w*|BCBA|(?-i:RBT)\b|social skills?|self[- ]?regulation|emotional regulation|co[- ]?regulation|de[- ]?escalat\w*|coping skills?|social[- ]emotional)\b",
    # Professional special-ed experience only (no longer "autism" or "parent of").
    "edu": r"\b(IEPs?|individuali[sz]ed education\w*|special(ized)? ed(ucation)?|SPED|\b504 plans?|educators?|teach(er|ers|ing)|school psycholog\w*|learning (disabilit\w*|differences?)|dyslexi\w*|ADHD|paraeducator|paraprofessional)\b",

    # --- status ---
    "virtual": r"\b(virtual(ly)?|zoom|telehealth|video (calls?|conferenc\w*|meetings?)|google meet|(meetings?|sessions?|services?|consultations?) (are |is )?(held |available )?(online|remote(ly)?)|online (meetings?|sessions?|consult\w*))\b",
    "accepting": r"\b(accepting (new )?(clients|families|participants|consumers)|taking (on )?new|now (accepting|enrolling)|currently accepting|openings? (for|available)|available to take (on )?)\b",
    # First-person only: "waitlists for other IFs" no longer counts.
    "full": r"\b(not (currently )?(accepting|taking)|(currently )?not (accepting|taking)|(has|have) a wait(ing)? ?list|join (the|our) wait(ing)? ?list|full caseload|at capacity|no (new )?openings)\b",
    "adult": r"\b(adults?|seniors?|older adults|aging|elderly)\b",
    "codes": r"\b(099|340|ongoing (independent )?facilitation|spending plans?|pre-?enrollment|transition (into|to|support)\w*)\b",

    # --- network ---
    # Programs they RUN: a hosting verb must sit right before the programme word.
    "groups": r"\b((host|hold|lead|led|run|offer|present|co-?lead|provid|conduct|deliver)(s|ed|ing|es)?\s+(\S+\s+){0,3}?(workshops?|webinars?|support groups?|grupos? de apoyo|trainings? (to|for)|seminars?|parent (groups?|classes))|presented at (\S+\s+){0,2}support groups?|support group facilitat\w*|workshop facilitator|available for (presentations?|workshops?|trainings?))",
}

# Needs / diagnoses named on the profile (shown as tags with the quote; not scored).
# A mention can be about the facilitator's own family member — read the quote.
NEEDS = [
    ("Autism", r"\b(autis\w*|(?-i:ASD)\b|asperger\w*)"),
    ("Down syndrome", r"\bdown'?s? syndrome\b"),
    ("ADHD", r"\b(ADHD|attention deficit)\b"),
    ("Intellectual disability", r"\bintellectual(ly)? (disab\w*|delay\w*)"),
    ("Cerebral palsy", r"\bcerebral palsy\b"),
    ("Epilepsy / seizures", r"\b(epilep\w*|seizures?)\b"),
    ("Learning disability / dyslexia", r"\b(learning (disabilit\w*|differences?)|dyslexi\w*|dyscalculia|dysgraphia)\b"),
    ("Nonverbal / AAC", PATTERNS["nonverbal"]),
    ("Behavior support", r"\b(behavior\w* (support|challeng|intervention|plan|issue|need)\w*|challenging behavior\w*|(?-i:ABA)\b|applied behavior\w*|BCBA|(?-i:RBT)\b)"),
    ("Social skills", r"\b(social skills?|social[- ]emotional|self[- ]?regulation|emotional regulation)\b"),
    ("Deaf / hard of hearing", r"\b(deaf|hard of hearing|(?-i:ASL)\b|sign language)\b"),
    ("Blind / low vision", r"\b(blind|low vision|visual(ly)? impair\w*)\b"),
    ("Mental health", r"\b(mental health|anxiety|depression|trauma[- ]informed)\b"),
    ("Medically complex", r"\b(medically (fragile|complex)|complex medical|rare (disease|genetic)\w*|rett syndrome|pitt hopkins)\b"),
    ("Early childhood", r"\b(early (start|intervention|childhood)|toddlers?|infants?|preschool\w*)\b"),
    ("Teens / transition age", r"\b(transition[- ]age|teen(ager)?s?|adolescen\w*|high school|young adults?)\b"),
    ("IEP / school support", r"\b(IEPs?|individuali[sz]ed education\w*|504 plans?|special education)\b"),
]

# A "school" match is ignored when these words come just before it in the same
# sentence — it is about the facilitator's own family, not who they serve.
PERSONAL_CONTEXT = r"\b(my|our|her|his|own|mi|mis|mother|mom|father|dad|madre|padre|parents?|grandparent|grandmother|raising|sibling|sister|brother)\b[^.!?]{0,60}$"

# Directory "Services Provided" ticks that count as actively building/updating
# spending plans (the closest public proxy for Service Codes 099 / 340).
ACTIVE_SERVICE_TICKS = {"Ongoing Independent Facilitation", "Spending Plan Development"}
PCP_TICK = "Person Centered Plan (PCP) Development"

# The five service-fit traits, one point each (max fit score = 5).
TRAITS = [
    ("school", "Serves school-age kids",
     "Bio says they work with children, youth, teens or students (their own child doesn't count)."),
    ("academics", "Academic / subject tutoring",
     "Bio mentions tutoring, academics, homework, math, STEM, literacy, study skills or test prep — "
     "the subjects The Learnability teaches (not just English)."),
    ("nonverbal", "Nonverbal / AAC communication",
     "Bio mentions nonverbal or nonspeaking clients, AAC, communication devices, PECS or apraxia."),
    ("behavioral", "Behavioral & social-skills support",
     "Bio mentions behavior support, ABA, BCBA/RBT, social skills, self-regulation or social-emotional work."),
    ("edu", "Special-ed / IEP background",
     "Bio mentions IEPs, special education, teaching, ADHD or dyslexia (professional experience, not being a parent)."),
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
# LEAD SCORE — one editable weight per factor.
# Dec 2026 thinning: only signals that are either a directory FIELD or a
# phrase that held up when sampled by hand are scored.  Removed as unreliable:
# "organisation/team" guessed from LLC/Inc, "solo operator", "overwhelmed
# families" (the word "navigate"), "names academic struggle", "statewide
# claim", "detailed profile", "multilingual", "behavioral/special-ed needs"
# catch-all, and "needs an academic partner" (an inference from silence).
# ---------------------------------------------------------------------------
THIN_PROFILE_CHARS = 60       # bio + qualifications shorter than this = thin / outdated
RECENT_TRAINED_YEAR = 2024    # trained/registered this year or later = freshly active
RC_STATEWIDE = 9              # ticked this many of the 21 regional centers
RC_REGIONAL = 3
ORG_LARGE = 5                 # this many facilitators listed under one organisation

WEIGHTS = {
    # --- Network: how many families one relationship can reach ---
    "org_large":      3,   # 5+ facilitators listed under the same organisation
    "org_small":      2,   # 2-4
    "groups":         3,   # runs workshops / support groups (quote shown)
    "rc_statewide":   2,   # ticked 9+ regional centers (self-declared)
    "rc_regional":    1,   # ticked 3-8
    "website":        1,
    "social":         1,
    "multi_listing":  1,   # listed 2+ times in the directory
    # --- Relevance: overlap with what The Learnability does ---
    "school":         3,   # says they serve children / teens / students
    "academics":      2,   # mentions tutoring, math, literacy, academics
    "edu":            1,   # special-ed / IEP / teaching experience
    "behavioral":     1,   # behaviour support, ABA, social skills
    "nonverbal":      1,   # nonspeaking clients, AAC
    # --- Readiness ---
    "virtual":          1,
    "recent":           1,
    "accepting":        1,
    "target_community": 1, # from the directory's language field
    # --- Penalties ---
    "thin":          -4,
    "adult_only":    -3,
}

FACTORS = [
    # key, group, label, explanation
    ("org_size",      "network", "Multi-facilitator organisation", "Several facilitators in this directory share this organisation (same email domain or business name) — one relationship reaches all of them."),
    ("groups",        "network", "Runs group programs",           "Says they host workshops, trainings or support groups — a built-in audience of families."),
    ("rc_reach",      "network", "Regional centers ticked",       "How many of the 21 Regional Centers they ticked on their profile. Self-declared, so it counts for less."),
    ("website",       "network", "Own website",                   "Links their own website."),
    ("social",        "network", "Social accounts",               "Links their own social accounts."),
    ("multi_listing", "network", "Multiple directory listings",   "Listed themselves 2+ times."),
    ("school",        "fit",     "Serves school-age kids",        "Says they work with children, teens or students (mentions of their own child are ignored)."),
    ("academics",     "fit",     "Mentions academics / tutoring", "Mentions tutoring, math, literacy, study skills or test prep."),
    ("edu",           "fit",     "Special-ed / IEP experience",   "Mentions IEPs, special education, teaching, ADHD or dyslexia."),
    ("behavioral",    "fit",     "Behavior & social skills",      "Mentions behavior support, ABA, BCBA/RBT, social skills or self-regulation."),
    ("nonverbal",     "fit",     "Nonverbal / AAC",               "Mentions nonspeaking clients, AAC, PECS or communication devices."),
    ("virtual",       "ready",   "Works virtually",               "Says they meet by video / online."),
    ("recent",        "ready",   "Recently trained",              "Directory training date is 2024 or later."),
    ("accepting",     "ready",   "Accepting new clients",         "Says they're taking new clients."),
    ("target_community", "ready", "Target-community language",    "Lists a language for a community we've won referrals in."),
    ("thin",          "penalty", "Thin / outdated profile",       "Almost no bio — little to go on."),
    ("adult_only",    "penalty", "Adults/seniors only",           "Mentions adults/seniors and never children."),
]
GROUP_LABEL = {"network": "Network (how many families one relationship reaches)",
               "fit": "Relevance to our services",
               "ready": "Readiness",
               "penalty": "Penalties"}

TIER_CUTOFFS = {"Hot": 8, "Warm": 5}   # Hot >= 8 (top ~8%), Warm 5-7, Cold < 5

SHEET_TIERS = ("Hot", "Warm")   # which tiers go into the Google Sheets export

NEXT_ACTION = {
    "Hot": "Reach out first. Use the talking points on this page; lead with the network fact.",
    "Warm": "Second wave, once the Hot list has been worked.",
    "Cold": "Deprioritise; revisit only if their profile changes.",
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


# A quote that may be about the facilitator's own family rather than their clients. The chat
# on the lead sheet is told to keep these out of outreach. It errs towards flagging.
_REL = r"(sons?|daughters?|child|children|kids?|boys?|girls?|brothers?|sisters?|siblings?|famil(y|ies)|grandsons?|granddaughters?|grandchild(ren)?|nephews?|nieces?|uncles?|aunts?|husband|wife|mother|father|mom|dad|loved ones?)"
OWN_FAMILY = (
    r"\b(my|our|her|his|mi|mis|nuestr[oa]s?)\s+(\w+\s+){0,3}?" + _REL + r"\b"
    r"|\b(have|has|had|having|raising|raised)\s+(\w+\s+){0,4}?(sons?|daughters?|brothers?|sisters?|siblings?|uncles?|aunts?|grandsons?|granddaughters?|child|children)\b"
    r"|\b(parent|mother|father|mom|dad|grandmother|grandfather|grandparent|sibling|sister|brother|mam[aá]|pap[aá]|madre|padre)\s+(of|to|de|who has)\b"
    r"|\b(as|am|is|i'm|i’m)\s+(an?\s+|the\s+)?(\w+\s+){0,3}?(parent|mother|father|mom|dad)\b"
    r"|\ba (mom|mother|dad|father) who\b|\bfamily members?\b|\bown (autistic |adult )?(child|children|son|daughter|family|kids)\b"
    r"|\b\d+\s+siblings?\b|\ban? (\w+ )?(sibling|sister|brother|son|daughter) (with|who)\b"
)
