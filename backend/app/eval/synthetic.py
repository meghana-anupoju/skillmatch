"""Deterministic synthetic resumes with known answers (gold labels).

IMPORTANT: this measures regressions on resumes WE generated. It is not real-world accuracy.
Real accuracy needs a set of real, anonymized resumes labeled by hand.
"""
import random
from dataclasses import dataclass, field

from app.services.taxonomy import SkillDef, get_taxonomy

NOISE = [  # hard negatives: look like skills but are not
    "Interested in R&D roles and eager to learn.", "Go ahead and contact me for references.",
    "Excel at teamwork and communication.", "Swift response to customer queries.",
    "Express interest in product teams.", "Spring semester coursework completed.",
    "Strong written and verbal communication.", "Led a team of five volunteers at the college fest.",
    "Won first prize in a debate competition.", "Hobbies: reading, cricket and travelling.",
]
VERBS = ["Built", "Developed", "Implemented", "Designed", "Deployed"]
THINGS = ["a chatbot", "a dashboard", "a web app", "a recommendation engine", "an API service",
          "a prediction model", "a data pipeline", "a mobile app"]


@dataclass
class SyntheticResume:
    text: str
    gold: dict[str, str] = field(default_factory=dict)  # canonical skill -> evidence level


def _typo(word: str, rng: random.Random) -> str:
    i = rng.randrange(2, len(word) - 2)
    return word[:i] + word[i + 1:]  # drop one interior character


def _surface(sd: SkillDef, rng: random.Random, allow_typo: bool) -> str:
    forms = list(sd.aliases) + list(sd.cs_any)
    form = rng.choice(forms) if forms else sd.name
    if form in sd.cs_any:
        return form                      # case-sensitive forms must keep their case
    if allow_typo and len(form) >= 8 and form.isalpha() and rng.random() < 0.10:
        return _typo(form, rng)
    return rng.choice([form, form, form.lower(), form.upper() if len(form) > 3 else form])


def generate(n: int = 60, seed: int = 1234) -> list[SyntheticResume]:
    rng = random.Random(seed)
    skills = get_taxonomy().skills
    free = [s for s in skills if not s.cs_skills_only]      # can appear in any section
    ctx = [s for s in skills if s.cs_skills_only]           # only detectable in a skills list
    out = []
    for i in range(n):
        gold: dict[str, str] = {}
        chosen = rng.sample(free, rng.randint(6, 12))
        chosen_ctx = rng.sample(ctx, rng.randint(0, 2))
        lines = [f"Candidate {i}", f"candidate{i}@example.com", ""]
        if rng.random() < 0.8:
            lines += ["SUMMARY", rng.choice(NOISE), rng.choice(NOISE), ""]
        # decide where each skill appears
        in_skills, in_projects, in_exp, in_course = [], [], [], []
        for sd in chosen:
            where = rng.choice(["skills", "skills", "projects", "exp", "course", "skills+projects"])
            surf = _surface(sd, rng, allow_typo=True)
            if "skills" in where:
                in_skills.append(surf)
            if "projects" in where:
                in_projects.append(surf)
            if where == "exp":
                in_exp.append(surf)
            if where == "course":
                in_course.append(surf)
            gold[sd.name] = "project_backed" if (where in ("projects", "exp", "skills+projects")) else "listed"
        for sd in chosen_ctx:
            in_skills.append(rng.choice(list(sd.cs_skills_only)))
            gold[sd.name] = "listed"
        styled = rng.random()
        if in_skills:
            if styled < 0.5:
                lines += ["TECHNICAL SKILLS", "Tools: " + ", ".join(in_skills), ""]
            elif styled < 0.8:
                lines += ["Skills: " + " | ".join(in_skills), ""]
            else:
                lines += ["Skills", *[f"- {s}" for s in in_skills], ""]
        if in_projects:
            lines += ["PROJECTS"]
            for j in range(0, len(in_projects), 2):
                grp = in_projects[j:j + 2]
                lines.append(f"- {rng.choice(VERBS)} {rng.choice(THINGS)} using " + " and ".join(grp) + ".")
            lines.append("")
        if in_exp:
            lines += ["INTERNSHIP", "Software Intern, Example Corp, 2026",
                      f"- Worked with {', '.join(in_exp)} to ship features.", ""]
        lines += ["EDUCATION", "B.Tech CSE, 2027, CGPA 7.5"]
        if in_course:
            lines.append("Coursework: " + ", ".join(in_course))
        lines += ["", "ACHIEVEMENTS", rng.choice(NOISE), rng.choice(NOISE)]
        out.append(SyntheticResume("\n".join(lines), gold))
    return out
