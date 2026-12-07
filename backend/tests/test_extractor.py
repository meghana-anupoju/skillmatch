import random

from app.services.skill_extractor import extract_skills
from app.services.taxonomy import get_taxonomy


def names(text):
    return {e.name for e in extract_skills(text)}


def by_name(text):
    return {e.name: e for e in extract_skills(text)}


def test_taxonomy_is_large_and_consistent():
    tx = get_taxonomy()
    assert len(tx.skills) >= 150
    assert len({s.name.lower() for s in tx.skills}) == len(tx.skills)


def test_java_is_not_javascript():
    assert names("Skills: Java") == {"Java"}
    assert names("Skills: JavaScript") == {"JavaScript"}
    assert names("Skills: Java, JavaScript") == {"Java", "JavaScript"}


def test_symbol_skills():
    got = names("Skills: C++, C#, Node.js, ASP.NET, CI/CD")
    assert {"C++", "C#", "Node.js", "ASP.NET", "CI/CD"} <= got
    assert "C" not in got and "Java" not in got


def test_ambiguous_words_only_count_in_skills_section():
    text = ("SUMMARY\nInterested in R&D. Go ahead and contact me. Excel at teamwork. "
            "Swift response to queries. Express interest in roles. Spring semester done.\n")
    assert names(text) == set()
    skills = names("Skills: R, Go, C, Excel, Swift, Express, Spring")
    assert {"R", "Go", "C", "Excel", "Swift", "Express.js", "Spring Boot"} <= skills


def test_aliases_resolve_to_one_skill():
    for alias in ["Postgres", "postgres", "PostgreSQL", "postgresql"]:
        assert names(f"Skills: {alias}") == {"PostgreSQL"}
    assert names("Skills: sklearn, scikit-learn, scikit learn") == {"scikit-learn"}
    assert "Machine Learning" in names("Experience: AI/ML intern")


def test_evidence_levels():
    text = "SKILLS\nPython, SQL\nPROJECTS\n- Built an app using Python and Docker.\n"
    e = by_name(text)
    assert e["Python"].evidence_level == "project_backed"   # listed AND used in a project
    assert e["SQL"].evidence_level == "listed"
    assert e["Docker"].evidence_level == "project_backed"


def test_inline_section_headings():
    e = by_name("Skills: Python\nProjects: Built a bot with FastAPI\nCoursework: Algorithms")
    assert e["Python"].evidence_level == "listed"
    assert e["FastAPI"].evidence_level == "project_backed"
    assert e["Algorithms"].evidence_level == "listed"


def test_fuzzy_typo_is_flagged_low_confidence():
    e = by_name("PROJECTS\n- Trained a model in Tensorflw and deployed on Kubernets.")
    assert e["TensorFlow"].match_type == "fuzzy" and e["TensorFlow"].confidence == 0.6
    assert "Kubernetes" in e


def test_ordinary_words_are_not_fuzzy_matched():
    text = ("Express interest in roles. Expressed gratitude. Spring semester. Working in teams. "
            "Network of friends. Design thinking. Testing and marketing. Contact me for projects.")
    assert names(text) == set()


def test_gen_ai_does_not_double_count_ai():
    assert names("Skills: Gen AI") == {"Generative AI"}


def test_skill_followed_by_full_stop():
    assert "Dart" in names("PROJECTS\n- Built a mobile app using Dart.")


def test_output_is_deterministic_and_order_independent():
    text = "Skills: Python, Java, SQL, Docker, Git\nPROJECTS\n- Built an API with FastAPI and Redis."
    first = [(e.name, e.confidence, e.evidence_level) for e in extract_skills(text)]
    for _ in range(20):
        assert [(e.name, e.confidence, e.evidence_level) for e in extract_skills(text)] == first
    items = ["Python", "Java", "SQL", "Docker", "Git"]
    reference = names("Skills: " + ", ".join(items))
    for seed in range(10):
        random.Random(seed).shuffle(items)
        assert names("Skills: " + ", ".join(items)) == reference


def test_resolve_and_search():
    tx = get_taxonomy()
    assert tx.resolve("postgres").name == "PostgreSQL"
    assert tx.resolve("  JS ").name == "JavaScript"
    assert tx.resolve("not a skill") is None
    assert tx.search("pyt")[0].name == "Python"


# ---- KNOWN LIMITATIONS (documented so nobody is surprised) ----
def test_known_limit_short_word_typos_not_matched():
    assert "Python" not in names("PROJECTS\n- Wrote scripts in Pyhton.")


def test_known_limit_ambiguous_skills_outside_skills_section_are_missed():
    assert "Excel" not in names("PROJECTS\n- Built a dashboard in Excel.")


def test_known_limit_skills_never_described_by_name_are_missed():
    assert "REST API" not in names("PROJECTS\n- Built backend services that mobile apps call over HTTP.")


def test_js_and_ts_abbreviations_in_uppercase():
    assert names("Skills: JS, TS") == {"JavaScript", "TypeScript"}
    assert names("PROJECTS\n- Built a UI with JS and TS.") == {"JavaScript", "TypeScript"}


def test_everyday_words_are_protected_from_fuzzy_matching():
    """Defence in depth: these words must never be treated as typos of a skill."""
    protected = get_taxonomy().never_fuzzy
    assert {"express", "spring", "excel", "swift", "go", "r", "c"} <= protected
