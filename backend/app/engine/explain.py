"""Plain-language explanation built ONLY from the scoring breakdown (no AI, no invented numbers)."""


def _names(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def build_explanation(target_name: str, breakdown: dict, unconfirmed: list[str]) -> dict:
    c, score = breakdown["counts"], breakdown["score"]
    lines = {"headline": f"Your match for {target_name} is {score} out of 100."}
    if c["matched"] == 0:
        lines["coverage"] = ("You have no confirmed skills for this target yet. "
                             "Confirm the skills found in your resume first.")
    else:
        lines["coverage"] = (f"You have {c['matched']} of {c['total']} skills for this target, "
                             f"including {c['required_matched']} of {c['required_total']} required skills.")
        best = sorted((r for r in breakdown["skills"] if r["status"] == "matched"),
                      key=lambda r: (-r["points"], r["skill"].lower()))[:3]
        lines["strengths"] = f"Strongest matches: {_names([r['skill'] for r in best])}."
    gaps = breakdown["gaps"]
    if gaps:
        top = [g["skill"] for g in gaps[:3]]
        lines["gaps"] = f"Biggest gaps: {_names(top)}."
        if gaps[0]["gain_if_verified"] > 0:
            lines["next_step"] = (f"Reaching verified level in {gaps[0]['skill']} would raise your score by "
                                  f"about {gaps[0]['gain_if_verified']} points (an estimate).")
    if unconfirmed:
        lines["unconfirmed"] = (f"{len(unconfirmed)} more skills for this target were found in your resume "
                                "but are not confirmed yet. Confirm them to count them.")
    return lines
