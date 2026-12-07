from app.services.jd_parser import parse_job_description
from app.services.roles_data import get_role_templates
from app.services.taxonomy import get_taxonomy


def jd(text):
    return {t.name: t.importance for t in parse_job_description(text)}


def test_role_templates_are_valid():
    roles = get_role_templates()
    assert 5 <= len(roles) <= 8
    tx = get_taxonomy()
    for r in roles:
        assert len(r.required) >= 5 and len(r.preferred) >= 4
        assert not set(r.required) & set(r.preferred), r.name
        assert len(set(r.required + r.preferred)) == len(r.required + r.preferred), r.name
        assert all(s.lower() in tx.by_name for s in r.required + r.preferred)


def test_headings_set_importance_and_about_sections_are_ignored():
    text = ("About Us\nWe use Kubernetes and Terraform.\n\nRequirements:\n- Python\n- SQL\n\n"
            "Nice to have:\n- Docker\n\nBenefits\nAzure credits.\n")
    assert jd(text) == {"Python": "required", "SQL": "required", "Docker": "preferred"}


def test_inline_cues():
    got = jd("Python (required)\nKubernetes is a plus\nGood to have: Terraform, Grafana\nMust have Git")
    assert got == {"Python": "required", "Kubernetes": "preferred", "Terraform": "preferred",
                   "Grafana": "preferred", "Git": "required"}


def test_required_beats_preferred_for_the_same_skill():
    assert jd("Nice to have: Docker\nRequirements:\n- Docker\n")["Docker"] == "required"


def test_ambiguous_words_need_a_skills_context():
    assert jd("Go ahead and apply. Excel at teamwork. We express interest quickly.") == {}
    assert jd("Skills: R, Go, Excel") == {"R": "required", "Go": "required", "Excel": "required"}
    assert jd("Requirements:\n- Excel and SQL\n") == {"Excel": "required", "SQL": "required"}


def test_unrecognised_text_gives_no_skills():
    assert jd("We are looking for a motivated person with great energy.") == {}
