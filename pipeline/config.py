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
        "note": "Five service-fit traits (one point each) plus targeting signals.",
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
# Tiering + signal thresholds (profile-only; the engagement half is in the app)
# ---------------------------------------------------------------------------
# Fit score = how many of the five service-fit traits are present (0-5).
# Hot  : fit >= 2 AND at least one prioritisation signal (target community, or
#        trained recently, or states virtual/online) AND not waitlisted,
#        adult-only or a thin profile.
# Warm : any real fit (>= 1) that doesn't clear the Hot bar, incl. waitlisted.
# Cold : no relevant fit, or adults/seniors only, or a thin/empty profile.
HOT_MIN_FIT = 2
WARM_MIN_FIT = 1
THIN_PROFILE_CHARS = 60      # bio + qualifications shorter than this = thin / outdated
DETAILED_PROFILE_CHARS = 600  # longer than this = a serious, marketing-minded profile
RECENT_TRAINED_YEAR = 2024   # trained/registered this year or later = freshly active

NEXT_ACTION = {
    "Hot": "Send the 1-page vendor sheet now and offer a 10-minute intro call or a free-trial link for one of their families.",
    "Warm": "Add to a monthly value check-in; share a Learnability Parent Guide article they can pass on to parents.",
    "Cold": "Deprioritise or archive; revisit only if their profile changes.",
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
