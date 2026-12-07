"""All extraction thresholds live here and are versioned (brief Section 20.4)."""
EXTRACTOR_VERSION = "1.0.0"

CONF_EXACT_SKILLS_SECTION = 0.95
CONF_EXACT_OTHER = 0.92
CONF_ALIAS = 0.90
CONF_FUZZY = 0.60
CONF_REPEAT_BONUS = 0.03   # added when a skill is mentioned 2+ times
CONF_CAP = 0.99

FUZZY_MIN_LEN = 6
FUZZY_SCORE_LEN6 = 90      # stricter for short words
FUZZY_SCORE_LONGER = 86
FUZZY_MAX_LEN_DIFF = 1
FUZZY_STOPWORDS = {"working", "network", "testing", "design", "testing", "marketing", "analyst",
                   "context", "contact", "content", "project", "projects"}
