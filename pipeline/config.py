"""
Every rule the scorer uses lives here, in the open, so anyone can read or edit it.

"No black box": each point an Independent Facilitator (IF) earns traces to
(a) a field they filled in on their public directory profile, or
(b) a phrase in their own public bio that matches one of the patterns below.
The matching phrase is saved as evidence and shown in the app.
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
        "label": "The Learnability IF fit rubric + Hot/Warm/Cold tiers (supplied by the user, Dec 2026)",
        "url": "https://thelearnability.com/our-services/",
        "note": "Five traits, one point each.",
    },
}

# ---------------------------------------------------------------------------
# The five fit traits (one point each).  Patterns are case-insensitive regexes
# run over: bio + "Qualifications, training and certificates" + pricing notes.
# The SAME patterns are used in the browser extractor (see fetch_sdp_network.py).
# ---------------------------------------------------------------------------
PATTERNS = {
    "school": r"\b((?<!adult )child(ren)?|(?<!adult )kids?|youth|teen(ager)?s?|adolescen\w*|students?|school[- ]age\w*|pediatric\w*|minors?|transition[- ]age|TAY|K-12|elementary|middle school|high school|early start|young (children|people))\b",
    "adult": r"\b(adults?|seniors?|older adults|aging|elderly)\b",
    "codes": r"\b(099|340|ongoing (independent )?facilitation|spending plans?|pre-?enrollment|transition (into|to|support)\w*)\b",
    "edu": r"\b(IEPs?|individuali[sz]ed education\w*|special(ized)? ed(ucation)?|SPED|autis\w*|ASD|504|IDEA|educators?|teach(er|ers|ing)|school psycholog\w*|learning (disabilit\w*|differences?)|dyslexi\w*|ADHD|BCBA|RBT|paraeducator|paraprofessional|(my|our) (son|daughter|child|children|kids?|grandson|granddaughter)|parent of|mother of|father of|mom of|dad of)\b",
    "virtual": r"\b(virtual(ly)?|zoom|remote(ly)?|online|telehealth|video (calls?|conferenc\w*|meetings?)|hybrid|google meet)\b",
    "capacity": r"\b(accepting (new )?(clients|families|participants|consumers)|taking (on )?new|now (accepting|enrolling)|currently accepting|openings? (for|available)|(host|hold|lead|run|offer|present)\w* (free |monthly |regular )?(orientations?|trainings?|info(rmation(al)?)? sessions?)|workshops?|webinars?|support groups?|grupos? de apoyo)\b",
    "full": r"\b(wait ?list\w*|waiting list|not (currently )?(accepting|taking)|full caseload|at capacity|no (new )?openings)\b",
}

# Directory "Services Provided" ticks that count as actively building/updating
# spending plans (the closest public proxy for Service Codes 099 / 340 — the
# directory does not publish DDS service codes).
ACTIVE_SERVICE_TICKS = {"Ongoing Independent Facilitation", "Spending Plan Development"}
PCP_TICK = "Person Centered Plan (PCP) Development"

TRAITS = [
    ("school", "School-age client focus",
     "Bio mentions children, youth, teens, students or school age."),
    ("codes", "Active service codes (099 / 340 proxy)",
     "Ticks 'Ongoing Independent Facilitation' or 'Spending Plan Development' on the directory, "
     "or the bio mentions 099/340, spending plans or SDP transition. The directory has no service-code field, so this is a proxy."),
    ("edu", "Education / IEP background",
     "Bio mentions IEPs, special education, autism, teaching/education work, ADHD/dyslexia, "
     "or being the parent of a child with a disability."),
    ("virtual", "Virtual-service comfort",
     "Bio mentions virtual, Zoom, remote, online, hybrid or video meetings."),
    ("capacity", "Open client capacity",
     "Bio says accepting/taking new clients, or runs workshops, webinars, orientations or support groups. "
     "Cancelled if the bio mentions a waitlist or 'not accepting'."),
]

# ---------------------------------------------------------------------------
# Tier rules (profile-only — the engagement half is tracked in the app)
# ---------------------------------------------------------------------------
# Hot  : score 4-5 AND school-age AND open capacity AND active (ongoing/spending-plan) services.
# Cold : score 0-2, OR adults/seniors only, OR waitlist/full, OR a thin profile.
# Warm : everything else (score 3-4, or PCP-planning-focused = "Code 024"-style).
THIN_PROFILE_CHARS = 60   # bio + qualifications shorter than this = "outdated / thin profile"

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
