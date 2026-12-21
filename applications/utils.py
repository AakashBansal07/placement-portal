from decimal import Decimal


def compute_match_score(student, job) -> int:
    if not student or not job:
        return 0

    req_skills = set(job.required_skills.values_list('name', flat=True))
    have_skills = set(student.skills.values_list('name', flat=True))

    if not req_skills:
        skill_score = 100.0
    else:
        matched = req_skills.intersection(have_skills)
        skill_score = (len(matched) / len(req_skills)) * 100.0

    min_cgpa = float(job.min_cgpa or 0)
    stud_cgpa = float(student.cgpa or 0)
    if min_cgpa >= 10.0:
        cgpa_bonus = 100.0 if stud_cgpa >= 10.0 else 0.0
    else:
        raw_cgpa = max(0.0, (stud_cgpa - min_cgpa) / (10.0 - min_cgpa))
        cgpa_bonus = min(raw_cgpa, 1.0) * 100.0

    project_bonus = 0.0
    if req_skills and student.projects:
        project_blob = " ".join(
            f"{p.get('title', '')} {p.get('tech', '')} {p.get('description', '')}".lower()
            for p in student.projects
            if isinstance(p, dict)
        )
        if any(skill in project_blob for skill in req_skills):
            project_bonus = 100.0

    total = round(0.7 * skill_score + 0.2 * cgpa_bonus + 0.1 * project_bonus)
    return max(0, min(100, int(total)))
