import os, asyncio
from pathlib import Path
from typing import Optional
try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

if load_dotenv:
    load_dotenv()

GROK_MODEL = "openai/grok-4.3"


def _experience_phrase(profile: dict) -> str:
    name = profile.get("full_name", "").lower()
    years = str(profile.get("years_experience", "")).strip()
    if "shelton" in name:
        return "almost 10 years"
    if "james" in name:
        return "about 4-5 years"
    if years:
        return f"about {years} years" if "-" not in years else f"about {years} years"
    return "several years"


def _work_history_text(base_cv: dict) -> str:
    lines = []
    for index, exp in enumerate(base_cv.get("experience", [])[:3], start=1):
        lines.append(
            "    "
            f"Job {index}: {exp.get('title', '')} @ {exp.get('company', '')} | "
            f"{exp.get('location', 'Remote')} | {exp.get('duration', '')}"
        )
    return "\n".join(lines) or "    Use the attached resume for work history."


def _education_text(base_cv: dict) -> str:
    edu = base_cv.get("education", {})
    degree = edu.get("degree", "")
    degree_text = degree or "Bachelor's Degree"
    discipline = "Computer Science"
    if " in " in degree:
        discipline = degree.rsplit(" in ", 1)[-1]
    return "\n".join([
        f"    School: {edu.get('university', '')}",
        f"    Degree: {degree_text}",
        f"    Discipline: {edu.get('discipline', discipline)}",
        f"    Graduated: {edu.get('graduation', '')}",
    ])


async def apply_to_job(job: dict, profile: dict, cv_path: str, api_key: str, base_cv: Optional[dict] = None) -> tuple[bool, str]:
    from browser_use import Agent
    from browser_use.llm.litellm.chat import ChatLiteLLM

    p = profile
    apply_url = job.get("apply_url") or job.get("job_url", "")
    if not apply_url:
        return False, "No apply URL"

    abs_cv_path = str(Path(cv_path).resolve())
    if not Path(abs_cv_path).exists():
        return False, f"CV file not found: {abs_cv_path}"

    base_cv = base_cv or {}
    work_history = _work_history_text(base_cv)
    education = _education_text(base_cv)
    school = base_cv.get("education", {}).get("university", "")
    degree = base_cv.get("education", {}).get("degree", "Bachelor's Degree")
    discipline = base_cv.get("education", {}).get("discipline", "Computer Science")

    task = f"""
    Apply for this job on behalf of the candidate.

    JOB: {job['title']} at {job['company']}
    APPLY URL: {apply_url}

    PERSONAL INFO:
    Full Name: {p['full_name']} | Email: {p['email']} | Phone: {p['phone']}
    Address: {p['address']}, {p['city']}, {p['state']} {p['zip']}, {p['country']}
    LinkedIn: {p['linkedin']}
    Experience: {_experience_phrase(p)} | Salary: {p['expected_salary']}
    Work Auth: {p['work_authorization']} | Sponsorship: {p['requires_sponsorship']}
    Availability: {p['availability']}

    WORK HISTORY:
{work_history}

    EDUCATION:
{education}

    RESUME FILE: {abs_cv_path}
    (This file exists on disk — use it when the form asks to upload a resume/CV)

    STANDARD ANSWERS:
    Authorized US: Yes | Sponsorship: No | 18+: Yes | Felony: No
    Relocate: No | How heard: Online job board
    Gender/Ethnicity/Race/Veteran: Decline To Self Identify / I don't wish to answer / Not a veteran
    Disability: No, I do not have a disability
    Previously employed here: No | Security clearance: None
    Consent/CCPA/Data: Yes
    Bachelor's degree: Yes | All skill/experience YES/NO questions: answer YES

    ══ AUTOCOMPLETE / COMBOBOX FIELDS (Greenhouse, Lever, Workday) ══
    These dropdowns have a SEARCH INPUT — NEVER scroll through the list.
    Instead: clear the field completely, TYPE the value, wait 1-2 seconds for
    filtered suggestions to appear, then click the matching option.
    Apply this rule to ALL education fields:
      • School    → clear field → type "{school}" → click first match
      • Degree    → clear field → type "{degree}" → click the closest matching degree
      • Discipline → clear field → type "{discipline}" → click first match
    If the field does not filter (no suggestions appear), close the dropdown,
    try clicking the combobox input directly, then type again.

    ══ CUSTOM RADIO BUTTONS (div/span role=radio, SVG radios) ══
    When a YES/NO question uses div or span elements with role=radio instead of
    native <input type=radio>:
      1. First try: scroll the element into view, then click it normally.
      2. If the click does not register after 2 attempts: use execute_script to
         click it via JavaScript: element.click()
      3. Always verify selection registered before moving to the next question.
      4. Do NOT click Submit until ALL required radio questions show a selection.

    ══ STRICT RULES ══
    1. Go to APPLY URL
    2. If 404 → STOP: "Application failed: job page 404"
    3. If BOTH "Apply Manually" AND "Create Account" → choose "Apply Manually"
    4. If ONLY Sign In/Create Account with NO manual path → STOP: "SKIP: requires login to apply"
    5. If email/phone verification code is required to submit → STOP: "SKIP: requires email verification"
    6. Do NOT navigate away to search for other jobs
    7. Fill all form fields using the info above
    8. When a resume/CV upload field appears, upload: {abs_cv_path}
    9. Click Next/Continue/Save on every page until Submit
    10. On success say exactly: "Applied successfully to {job['company']}"
        On failure say exactly: "Application failed: [reason]"
    """

    print(f"  🤖 Applying to: {job['title']} @ {job['company']}")
    print(f"  📎 CV path: {abs_cv_path}")

    try:
        llm = ChatLiteLLM(
            model=GROK_MODEL,
            api_key=api_key,
            api_base="https://api.x.ai/v1",
            max_tokens=4000,
            temperature=0.0,
        )
        agent = Agent(
            task=task,
            llm=llm,
            available_file_paths=[abs_cv_path],
            headless=True,
        )
        result = await agent.run(max_steps=60)

        # Extract final answer from AgentHistoryList
        final   = (result.final_result() or "").strip()
        success = result.is_successful()
        output  = final.lower()

        if not final:
            output = " ".join(result.extracted_content()).lower()

        print(f"  📝 Agent final: {final[:120] if final else '(empty)'}")
        print(f"  ✅ is_successful: {success}")

        if "skip: requires login" in output:
            return False, "requires_login"
        elif "skip: requires email verification" in output:
            return False, "requires_email_verification"
        elif success is True or "applied successfully" in output:
            return True, "success"
        elif "404" in output and ("page" in output or "job" in output):
            return False, "job page 404"
        elif success is False:
            return False, final[:150] if final else "Agent reported failure"
        else:
            steps   = result.number_of_steps()
            errors  = result.errors()
            err_str = str(errors[-1])[:100] if errors else "no errors"
            return False, f"incomplete after {steps} steps — {err_str}"

    except Exception as e:
        return False, str(e)[:150]