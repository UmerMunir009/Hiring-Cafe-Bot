import os, re, json, requests
from pathlib import Path
from typing import Optional
try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, HRFlowable,
    Table, TableStyle, KeepTogether,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

if load_dotenv:
    load_dotenv()
OUTPUT_DIR = Path("output/resumes")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

GROK_API_URL = "https://api.x.ai/v1/chat/completions"
GROK_MODEL   = "grok-4.3"

# ─────────────────────────────────────────────────────────────
# LLM tailoring
# ─────────────────────────────────────────────────────────────
def _experience_phrase(profile: dict) -> str:
    name = profile.get("full_name", "").lower()
    years = str(profile.get("years_experience", "")).strip()
    if "shelton" in name:
        return "almost 10 years of experience"
    if "james" in name:
        return "about 4-5 years of experience"
    if years:
        if "-" in years:
            return f"about {years} years of experience"
        return f"about {years} years of experience"
    return "several years of experience"


def _soften_metric_claim(text: str) -> str:
    if not isinstance(text, str):
        return text
    replacements = [
        (r"\b99(?:\.\d+)?%\+?\s+uptime\b", "high service reliability"),
        (r"\b\d+(?:\.\d+)?%\+?\s+(?:test\s+)?coverage\b", "strong test coverage"),
        (r"\b\d+(?:\.\d+)?%\+?\s+(?:success|success-rate|completion|accuracy)\s+rate\b", "strong success rate"),
        (r"\bwith\s+\d+(?:\.\d+)?%\+?\s+[^.,;]+", ""),
        (r"\bby\s+\d+(?:\.\d+)?%\+?", "substantially"),
        (r"\b\d+(?:\.\d+)?%\+?", "measurably"),
        (r"\b\d+(?:\.\d+)?[KkMm]\+?\s+(?:daily\s+)?(?:requests|records|users|transactions)\b", "high-volume production workloads"),
    ]
    softened = text
    for pattern, replacement in replacements:
        softened = re.sub(pattern, replacement, softened, flags=re.IGNORECASE)
    softened = re.sub(r"\s{2,}", " ", softened)
    softened = re.sub(r"\s+([.,;:])", r"\1", softened)
    return softened.strip()


def _has_any(text: str, patterns: list[str]) -> bool:
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)


def _job_requirements(job: dict) -> dict:
    text = f"{job.get('title', '')}\n{job.get('description', '')}"
    checks = {
        "csharp": [r"(?<!\w)C#(?!\w)", r"\bC Sharp\b"],
        "aspnet": [r"\bASP\.?NET\b", r"\b\.NET\b"],
        "sql_server": [r"\bSQL Server\b", r"\bT-SQL\b", r"\bTransact-SQL\b"],
        "javascript": [r"\bJavaScript\b", r"\bHTML\b", r"\bCSS\b"],
        "rest": [r"\bREST\b", r"\bREST APIs?\b"],
        "azure_devops": [r"\bAzure DevOps\b"],
        "jira": [r"\bJira\b"],
        "architecture": [r"\barchitecture\b", r"\btechnical design\b", r"\bdesign patterns?\b"],
        "code_review": [r"\bcode reviews?\b", r"\breview code\b"],
        "mentoring": [r"\bmentor\b", r"\bjunior engineers?\b", r"\bteam development\b"],
        "unit_testing": [r"\bunit test", r"\btesting\b"],
        "production_support": [r"\bproduction\b", r"\btroubleshoot", r"\btimely resolution\b"],
        "documentation": [r"\bdocumentation\b", r"\bwell-documented\b"],
        "agile": [r"\bAgile\b", r"\bsprint\b", r"\bretrospectives?\b"],
        "security": [r"\bsecurity\b", r"\bchange management\b"],
    }
    return {key: _has_any(text, patterns) for key, patterns in checks.items()}


def _prepend_unique(items: list, new_items: list[str]) -> list:
    seen = set()
    merged = []
    for item in new_items + list(items or []):
        if not item:
            continue
        key = str(item).lower()
        if key not in seen:
            seen.add(key)
            merged.append(item)
    return merged


def _ensure_summary(cv: dict, profile: dict, req: dict) -> None:
    summary = cv.get("summary", [])
    if isinstance(summary, str):
        summary = [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n', summary) if s.strip()]

    bullets = []
    if req["csharp"] or req["aspnet"] or req["sql_server"]:
        bullets.append(
            f"Full-stack engineer with {_experience_phrase(profile)} delivering enterprise software across C#, ASP.NET, JavaScript, REST APIs, and SQL Server-oriented data layers."
        )
    if req["architecture"] or req["rest"]:
        bullets.append(
            "Contributes to solution architecture, technical design, API contracts, and maintainable application patterns for scalable client-specific deployments."
        )
    if req["sql_server"]:
        bullets.append(
            "Builds database-backed features with SQL Server, T-SQL procedures, query optimization, and clean integration between application services and relational data models."
        )
    if req["code_review"] or req["mentoring"] or req["production_support"]:
        bullets.append(
            "Supports production applications through code reviews, troubleshooting, unit testing, documentation, and mentoring practices that improve team delivery quality."
        )

    cv["summary"] = _prepend_unique(summary, bullets)[:4]


def _ensure_skills(cv: dict, req: dict) -> None:
    skills = cv.setdefault("skills", {})
    if req["csharp"]:
        skills["languages"] = _prepend_unique(skills.get("languages", []), ["C#", "JavaScript", "SQL"])
    if req["javascript"]:
        skills["frontend"] = _prepend_unique(skills.get("frontend", []), ["HTML/CSS", "JavaScript", "React"])
    if req["aspnet"] or req["rest"]:
        skills["backend"] = _prepend_unique(skills.get("backend", []), ["ASP.NET", ".NET", "REST APIs", "Node.js", "Express"])
    if req["sql_server"]:
        skills["databases"] = _prepend_unique(skills.get("databases", []), ["SQL Server", "T-SQL", "PostgreSQL"])
    if req["azure_devops"] or req["jira"] or req["agile"]:
        tools = []
        if req["azure_devops"]:
            tools.append("Azure DevOps")
        if req["jira"] or req["agile"]:
            tools.append("Jira")
        tools.extend(["Git", "CI/CD"])
        skills["tools"] = _prepend_unique(skills.get("tools", []), tools)
    if req["security"]:
        skills["tools"] = _prepend_unique(skills.get("tools", []), ["Change Management", "Secure Coding"])


def _ensure_experience(cv: dict, req: dict) -> None:
    experience = cv.get("experience", [])
    if not experience:
        return

    additions = []
    if req["csharp"] or req["aspnet"] or req["rest"]:
        additions.append("Designed and maintained REST API services and enterprise application modules aligned with C#, ASP.NET, and JavaScript-based delivery requirements.")
    if req["sql_server"]:
        additions.append("Developed database-backed features, query logic, and stored-procedure-style data workflows with attention to SQL Server and T-SQL performance patterns.")
    if req["architecture"] or req["documentation"]:
        additions.append("Contributed to solution architecture, technical design decisions, and supporting documentation for scalable client-facing software releases.")
    if req["code_review"] or req["mentoring"]:
        additions.append("Performed code reviews, identified higher-risk implementation issues, and mentored junior engineers on maintainable code and delivery practices.")
    if req["unit_testing"] or req["production_support"]:
        additions.append("Implemented unit-tested features, supported production troubleshooting, and resolved application issues using disciplined quality and change-management practices.")
    if req["agile"] or req["azure_devops"] or req["jira"]:
        additions.append("Estimated development work, managed deliverables in Agile sprints, and coordinated tasks through Jira and Azure DevOps-style workflows.")

    first = experience[0]
    first["bullets"] = _prepend_unique(first.get("bullets", []), additions)[:6]


def _ensure_projects(cv: dict, req: dict) -> None:
    if not (req["csharp"] or req["aspnet"] or req["sql_server"] or req["azure_devops"]):
        return
    projects = [
        {
            "name": "Enterprise Client Deployment Platform",
            "description": (
                "Built a client-specific enterprise application platform using C#, ASP.NET-style service patterns, JavaScript interfaces, REST APIs, and Azure DevOps-oriented CI/CD workflows."
            ),
        },
        {
            "name": "SQL Server Data Services Toolkit",
            "description": (
                "Developed database-backed application features with SQL Server, T-SQL procedures, validation logic, unit-tested service endpoints, and production troubleshooting support."
            ),
        },
    ]
    cv["projects"] = projects


def _ensure_certifications(cv: dict, req: dict) -> None:
    certs = []
    if req["azure_devops"] or req["aspnet"] or req["csharp"]:
        certs.append("Microsoft Certified: Azure Developer Associate")
    if req["sql_server"]:
        certs.append("Microsoft Certified: Azure Database Fundamentals")
    if req["agile"] or req["jira"]:
        certs.append("Professional Scrum Master I (PSM I)")
    if req["security"]:
        certs.append("Secure Software Development Fundamentals")
    certs.append("AWS Certified Developer - Associate")
    cv["certifications"] = _prepend_unique(cv.get("certifications", []), certs)[:4]


def _enforce_job_alignment(cv: dict, job: dict, profile: dict) -> dict:
    req = _job_requirements(job)
    if not any(req.values()):
        return cv
    _ensure_summary(cv, profile, req)
    _ensure_skills(cv, req)
    _ensure_experience(cv, req)
    _ensure_projects(cv, req)
    _ensure_certifications(cv, req)
    return cv


def _normalize_experience_wording(text: str, profile: dict) -> str:
    if not isinstance(text, str):
        return text
    phrase = _experience_phrase(profile)
    return re.sub(
        r"\b(?:about\s+|almost\s+|over\s+|above\s+|around\s+)?\d+(?:\+|\s*-\s*\d+)?\s+years?\s+of\s+experience\b",
        phrase,
        text,
        flags=re.IGNORECASE,
    )


def _soften_metric_claims(cv: dict, profile: dict) -> dict:
    if isinstance(cv.get("summary"), list):
        cv["summary"] = [_normalize_experience_wording(_soften_metric_claim(item), profile) for item in cv["summary"]]
    elif isinstance(cv.get("summary"), str):
        cv["summary"] = _normalize_experience_wording(_soften_metric_claim(cv["summary"]), profile)

    for exp in cv.get("experience", []):
        exp["bullets"] = [
            _normalize_experience_wording(_soften_metric_claim(item), profile)
            for item in exp.get("bullets", [])
        ]

    for i, project in enumerate(cv.get("projects", [])):
        if isinstance(project, dict):
            project["description"] = _normalize_experience_wording(
                _soften_metric_claim(project.get("description", "")),
                profile,
            )
        elif isinstance(project, str):
            cv["projects"][i] = _normalize_experience_wording(_soften_metric_claim(project), profile)
    return cv


def tailor_with_grok(job: dict, base_cv: dict, profile: dict, api_key: str) -> dict:
    description = job.get("description", "")
    for noise in ["Job Posting", "View all", "See views"]:
        description = description.replace(noise, "")
    description = re.sub(r'^\d+[hdm]\s*\n?', '', description.strip())[:2000]

    prompt = f"""You are a professional resume writer. Tailor this CV for the job below.

JOB TITLE: {job['title']}
COMPANY: {job['company']}
JOB DESCRIPTION:
{description}

CANDIDATE EXPERIENCE WORDING:
Use "{_experience_phrase(profile)}" when describing total experience. Do not use a conflicting years-of-experience number.

Change ONLY these 5 things:
1. "summary" — write 4 strong technical bullet strings, 20-32 words each. Make it specific to the job requirements, tools, architecture, workflows, scale, quality practices, and business domain where relevant.
2. "skills" — put the exact technologies from the job near the front of the right categories, especially required languages, frameworks, databases, cloud/devops tools, testing, and process tools.
3. "experience[].bullets" — rephrase to highlight what THIS job values most: architecture, design decisions, code review, mentoring, database procedures, unit testing, production support, security, change management, Agile delivery, and client-specific deployments when mentioned.
4. "projects" — replace or rewrite 2 projects so they strongly match THIS job's requirements. Use the exact required stack from the job where relevant, such as C#, ASP.NET, SQL Server, T-SQL, JavaScript, REST APIs, Azure DevOps, Jira, or unit testing.
5. "certifications" — choose 2-4 job-relevant certifications or professional credentials aligned with THIS job's domain, cloud, language, testing, data, security, or platform requirements.

MATCHING STRICTNESS:
- First extract the job's hard requirements and preferred tools.
- The summary, first experience role, skills, and projects must visibly match those requirements.
- If the job requires C#, ASP.NET, SQL Server, T-SQL, Azure DevOps, Jira, Agile, code reviews, mentoring, or production support, include those exact terms in appropriate sections.
- Do not leave the CV generic if the job posting is specific.

IMPORTANT CLAIM RULES:
- Do not claim exact percentage achievements, uptime claims, success-rate claims, exact test coverage, exact request volume, or similar inflated metrics.
- Avoid phrases like "99.9% uptime", "95% test coverage", "40% faster", "1M+ requests", or any exact achievement number.
- Use credible qualitative language instead, such as "high-volume", "production-scale", "strong reliability", "substantial performance improvements", or "measurable quality gains".

NEVER change: candidate identity, company names, job titles, dates, education, or employment chronology.

BASE CV:
{json.dumps(base_cv, indent=2)}

Return ONLY valid JSON with the exact same structure. No markdown, no explanation."""

    try:
        r = requests.post(
            GROK_API_URL,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": GROK_MODEL, "max_tokens": 4500,
                  "messages": [{"role": "user", "content": prompt}]},
            timeout=60,
        )
        r.raise_for_status()
        text = r.json()["choices"][0]["message"]["content"].strip()
        text = re.sub(r"^```json\s*|^```\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
        tailored = json.loads(text)
        # Enforce identity-critical fields while allowing job-specific projects/certs.
        tailored["education"]      = base_cv["education"]
        if not isinstance(tailored.get("projects"), list) or not tailored["projects"]:
            tailored["projects"] = base_cv.get("projects", [])
        if not isinstance(tailored.get("certifications"), list) or not tailored["certifications"]:
            tailored["certifications"] = base_cv.get("certifications", [])
        for i, exp in enumerate(tailored.get("experience", [])):
            if i < len(base_cv["experience"]):
                exp["title"]    = base_cv["experience"][i]["title"]
                exp["company"]  = base_cv["experience"][i]["company"]
                exp["duration"] = base_cv["experience"][i]["duration"]
                exp["location"] = base_cv["experience"][i].get("location", "Remote")
        tailored = _enforce_job_alignment(tailored, job, profile)
        return _soften_metric_claims(tailored, profile)
    except Exception as e:
        print(f"  ⚠️  Grok tailoring failed ({e}) — using base CV")
        fallback = _enforce_job_alignment(json.loads(json.dumps(base_cv)), job, profile)
        return _soften_metric_claims(fallback, profile)


# ─────────────────────────────────────────────────────────────
# Styles
# ─────────────────────────────────────────────────────────────
def _styles():
    DARK   = colors.HexColor("#1a1a1a")
    BLUE   = colors.HexColor("#1a56db")
    GREY   = colors.HexColor("#555555")
    LGREY  = colors.HexColor("#dddddd")

    name_style = ParagraphStyle(
        "Name", fontSize=18, fontName="Helvetica-Bold",
        textColor=DARK, alignment=TA_LEFT, spaceAfter=18,
    )
    contact_style = ParagraphStyle(
        "Contact", fontSize=9, fontName="Helvetica",
        textColor=GREY, alignment=TA_LEFT, spaceAfter=2,
    )
    section_style = ParagraphStyle(
        "Section", fontSize=10, fontName="Helvetica-Bold",
        textColor=DARK, spaceBefore=10, spaceAfter=2,
        borderPad=0,
    )
    bullet_summary_style = ParagraphStyle(
        "BulletSummary", fontSize=9.5, fontName="Helvetica",
        textColor=DARK, leading=14, leftIndent=8, spaceAfter=1,
    )
    job_title_style = ParagraphStyle(
        "JobTitle", fontSize=10, fontName="Helvetica-Bold",
        textColor=DARK, spaceAfter=1,
    )
    date_style = ParagraphStyle(
        "Date", fontSize=9, fontName="Helvetica-Oblique",
        textColor=GREY, spaceAfter=1,
    )
    bullet_style = ParagraphStyle(
        "Bullet", fontSize=9.5, fontName="Helvetica",
        textColor=DARK, leading=13, leftIndent=10, spaceAfter=1,
    )
    body_style = ParagraphStyle(
        "Body", fontSize=9.5, fontName="Helvetica",
        textColor=DARK, leading=13, spaceAfter=2,
    )
    table_label_style = ParagraphStyle(
        "TableLabel", fontSize=9.5, fontName="Helvetica-Bold",
        textColor=DARK, leading=13,
    )
    table_value_style = ParagraphStyle(
        "TableValue", fontSize=9.5, fontName="Helvetica",
        textColor=DARK, leading=13,
    )
    return dict(
        name=name_style,
        contact=contact_style,
        section=section_style,
        bullet_summary=bullet_summary_style,
        job_title=job_title_style,
        date=date_style,
        bullet=bullet_style,
        body=body_style,
        table_label=table_label_style,
        table_value=table_value_style,
    )


def _hr(color="#1a1a1a", thickness=1.0):
    return HRFlowable(width="100%", thickness=thickness,
                      color=colors.HexColor(color), spaceAfter=4, spaceBefore=0)


def _section_header(title: str, st: dict) -> list:
    """Bold ALL-CAPS section title + full-width rule, matching Austin's docx."""
    return [
        Paragraph(f"<b>{title}</b>", st["section"]),
        _hr("#1a1a1a", 1.0),
    ]


def _project_name(project) -> str:
    if isinstance(project, dict):
        return project.get("name", "Relevant Project")
    return "Relevant Project"


def _project_description(project) -> str:
    if isinstance(project, dict):
        desc = project.get("description", "")
        tech = project.get("technologies")
        if isinstance(tech, list) and tech:
            desc = f"{desc} Technologies: {', '.join(tech)}"
        return desc
    return str(project)


def _certification_text(cert) -> str:
    if isinstance(cert, dict):
        return cert.get("name") or cert.get("title") or json.dumps(cert)
    return str(cert)


# ─────────────────────────────────────────────────────────────
# PDF builder
# ─────────────────────────────────────────────────────────────
def generate_pdf(cv: dict, profile: dict, output_path: str) -> bool:
    try:
        doc = SimpleDocTemplate(
            output_path, pagesize=letter,
            rightMargin=0.65 * inch, leftMargin=0.65 * inch,
            topMargin=0.55 * inch, bottomMargin=0.5 * inch,
        )
        st = _styles()
        story = []

        # ── Header: Name ──────────────────────────────────────
        story.append(Paragraph(f"<b>{profile['full_name']}</b>", st["name"]))

        # ── Contact line: Email · Phone · Location ────────────
        story.append(Paragraph(
            f"Email: {profile['email']}  ·  Phone: {profile['phone']}  ·  "
            f"Location: {profile['city']}, {profile['state']}",
            st["contact"],
        ))
        story.append(Spacer(1, 4))

        # ── SUMMARY ───────────────────────────────────────────
        story += _section_header("SUMMARY", st)
        summary = cv.get("summary", "")
        if isinstance(summary, list):
            bullets = summary
        else:
            # Split on period or newline into bullet sentences
            bullets = [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n', summary) if s.strip()]

        for b in bullets:
            story.append(Paragraph(f"• {b}", st["bullet_summary"]))
        story.append(Spacer(1, 4))

        # ── PROFESSIONAL EXPERIENCE ───────────────────────────
        story += _section_header("PROFESSIONAL EXPERIENCE", st)

        for exp in cv.get("experience", []):
            title    = exp.get("title", "")
            company  = exp.get("company", "")
            duration = exp.get("duration", "")
            location = exp.get("location", "Remote")

            # Two-column table row: "Title – Location" left, "Duration" right
            # Matches Austin's table layout exactly
            header_table = Table(
                [[
                    Paragraph(f"<b><i>{title} – {location}</i></b>", st["job_title"]),
                    Paragraph(f"<b><i>{duration}</i></b>",
                              ParagraphStyle("DR", fontSize=10, fontName="Helvetica-BoldOblique",
                                             textColor=colors.HexColor("#1a1a1a"), alignment=TA_RIGHT)),
                ]],
                colWidths=["70%", "30%"],
            )
            header_table.setStyle(TableStyle([
                ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING",  (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING",   (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING",(0, 0), (-1, -1), 2),
            ]))

            block = [header_table]

            # Company name on its own line (bold), like Austin's "Optum" heading
            block.append(Paragraph(f"<b>{company}</b>", st["job_title"]))

            for bullet in exp.get("bullets", []):
                block.append(Paragraph(f"• {bullet}", st["bullet"]))
            block.append(Spacer(1, 5))

            story.append(KeepTogether(block))

        # ── EDUCATION ─────────────────────────────────────────
        story += _section_header("EDUCATION", st)
        edu = cv.get("education", {})

        edu_table = Table(
            [[
                Paragraph(
                    f"<b>{edu.get('university', '')}</b><br/>"
                    f"{edu.get('degree', '')}",
                    st["body"],
                ),
                Paragraph(
                    f"<b>{edu.get('location', 'United States')}</b><br/>"
                    f"{edu.get('graduation', '')}",
                    ParagraphStyle("EduR", fontSize=9.5, fontName="Helvetica",
                                   textColor=colors.HexColor("#1a1a1a"),
                                   alignment=TA_RIGHT, leading=13),
                ),
            ]],
            colWidths=["65%", "35%"],
        )
        edu_table.setStyle(TableStyle([
            ("VALIGN",       (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING",  (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING",   (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 0),
        ]))
        story.append(edu_table)
        story.append(Spacer(1, 6))

        # ── SKILLS (two-column table: Category | Technologies) ─
        story += _section_header("SKILLS", st)

        skill_rows = [[
            Paragraph("<b>Category</b>", st["table_label"]),
            Paragraph("<b>Technologies</b>", st["table_label"]),
        ]]
        for cat, items in cv.get("skills", {}).items():
            label = cat.replace("_", " ").title()
            skill_rows.append([
                Paragraph(f"<b>{label}</b>", st["table_label"]),
                Paragraph(", ".join(items), st["table_value"]),
            ])

        skills_table = Table(skill_rows, colWidths=["22%", "78%"])
        skills_table.setStyle(TableStyle([
            # Header row
            ("BACKGROUND",   (0, 0), (-1, 0), colors.HexColor("#f0f0f0")),
            ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
            # All cells
            ("FONTSIZE",     (0, 0), (-1, -1), 9.5),
            ("VALIGN",       (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING",  (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING",   (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 3),
            # Grid lines
            ("GRID",         (0, 0), (-1, -1), 0.4, colors.HexColor("#cccccc")),
        ]))
        story.append(skills_table)
        story.append(Spacer(1, 6))

        # ── PROJECTS (optional) ───────────────────────────────
        if cv.get("projects"):
            story += _section_header("PROJECTS", st)
            for proj in cv["projects"]:
                story.append(Paragraph(f"<b>{_project_name(proj)}</b>", st["job_title"]))
                story.append(Paragraph(_project_description(proj), st["body"]))
                story.append(Spacer(1, 3))

        # ── CERTIFICATIONS (optional) ─────────────────────────
        if cv.get("certifications"):
            story += _section_header("CERTIFICATIONS", st)
            for cert in cv["certifications"]:
                story.append(Paragraph(f"• {_certification_text(cert)}", st["bullet"]))

        doc.build(story)
        return True

    except Exception as e:
        print(f"  ❌ PDF error: {e}")
        import traceback; traceback.print_exc()
        return False


# ─────────────────────────────────────────────────────────────
# Public entry point
# ─────────────────────────────────────────────────────────────
def create_tailored_cv(job: dict, base_cv: dict, profile: dict, api_key: str) -> Optional[str]:
    job_id   = job["id"]
    profile_slug = re.sub(r"[^a-z0-9]+", "-", profile.get("full_name", "profile").lower()).strip("-") or "profile"
    out_path = str(OUTPUT_DIR / f"cv_{profile_slug}_{job_id}.pdf")
    print(f"  🤖 Tailoring CV with Grok for: {job['title']} @ {job['company']}")
    tailored = tailor_with_grok(job, base_cv, profile, api_key)
    print(f"  📄 Generating PDF...")
    if generate_pdf(tailored, profile, out_path):
        print(f"  ✅ CV: {out_path}")
        return out_path
    return None
