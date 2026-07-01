import os, asyncio, time
import requests as _requests
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

if load_dotenv:
    load_dotenv()

GROK_MODEL       = "openai/grok-4.3"
TWOCAPTCHA_KEY   = os.getenv("TWOCAPTCHA_API_KEY", "")
CAPTCHA_POLL_SEC = 5
CAPTCHA_TIMEOUT  = 180


# ─────────────────────────────────────────────────────────────
# 2captcha helpers
# ─────────────────────────────────────────────────────────────
def _solve_recaptcha_v2(site_key: str, page_url: str) -> Optional[str]:
    if not TWOCAPTCHA_KEY:
        print("  ⚠️  TWOCAPTCHA_API_KEY not set — skipping")
        return None
    try:
        r = _requests.post("https://2captcha.com/in.php", data={
            "key": TWOCAPTCHA_KEY, "method": "userrecaptcha",
            "googlekey": site_key, "pageurl": page_url, "json": 1,
        }, timeout=15)
        data = r.json()
        if data.get("status") != 1:
            print(f"  ⚠️  2captcha submit error: {data}")
            return None
        task_id = data["request"]
        print(f"  🔒 2captcha reCAPTCHA task: {task_id}")
        deadline = time.time() + CAPTCHA_TIMEOUT
        while time.time() < deadline:
            time.sleep(CAPTCHA_POLL_SEC)
            res = _requests.get("https://2captcha.com/res.php", params={
                "key": TWOCAPTCHA_KEY, "action": "get", "id": task_id, "json": 1,
            }, timeout=10)
            rdata = res.json()
            if rdata.get("status") == 1:
                print("  ✅ 2captcha reCAPTCHA solved!")
                return rdata["request"]
            if rdata.get("request") != "CAPCHA_NOT_READY":
                print(f"  ⚠️  2captcha error: {rdata}")
                return None
        print("  ⚠️  2captcha timed out")
        return None
    except Exception as e:
        print(f"  ⚠️  2captcha exception: {e}")
        return None


def _solve_hcaptcha(site_key: str, page_url: str) -> Optional[str]:
    if not TWOCAPTCHA_KEY:
        return None
    try:
        r = _requests.post("https://2captcha.com/in.php", data={
            "key": TWOCAPTCHA_KEY, "method": "hcaptcha",
            "sitekey": site_key, "pageurl": page_url, "json": 1,
        }, timeout=15)
        data = r.json()
        if data.get("status") != 1:
            print(f"  ⚠️  2captcha hcaptcha error: {data}")
            return None
        task_id = data["request"]
        print(f"  🔒 2captcha hCaptcha task: {task_id}")
        deadline = time.time() + CAPTCHA_TIMEOUT
        while time.time() < deadline:
            time.sleep(CAPTCHA_POLL_SEC)
            res = _requests.get("https://2captcha.com/res.php", params={
                "key": TWOCAPTCHA_KEY, "action": "get", "id": task_id, "json": 1,
            }, timeout=10)
            rdata = res.json()
            if rdata.get("status") == 1:
                print("  ✅ 2captcha hCaptcha solved!")
                return rdata["request"]
            if rdata.get("request") != "CAPCHA_NOT_READY":
                print(f"  ⚠️  2captcha hcaptcha error: {rdata}")
                return None
        return None
    except Exception as e:
        print(f"  ⚠️  2captcha hcaptcha exception: {e}")
        return None


async def _inject_captcha_token(page, token: str, captcha_type: str = "recaptcha"):
    if captcha_type == "hcaptcha":
        await page.evaluate("""(token) => {
            const r = document.querySelector('[name="h-captcha-response"]');
            if (r) r.value = token;
            const g = document.querySelector('[name="g-recaptcha-response"]');
            if (g) g.value = token;
        }""", token)
    else:
        await page.evaluate("""(token) => {
            const el = document.getElementById('g-recaptcha-response');
            if (el) { el.value = token; el.style.display = 'block'; }
            if (window.___grecaptcha_cfg) {
                const clients = window.___grecaptcha_cfg.clients || {};
                Object.values(clients).forEach(client => {
                    const cb = client?.l?.l?.callback || client?.callback;
                    if (typeof cb === 'function') try { cb(token); } catch(e) {}
                });
            }
        }""", token)
    await page.wait_for_timeout(1500)


async def handle_captcha_on_page(page) -> bool:
    """Detect and solve any CAPTCHA on current page. Returns True if solved."""
    try:
        current_url = page.url

        # reCAPTCHA v2
        recaptcha_key = await page.evaluate("""() => {
            const el = document.querySelector('[data-sitekey]');
            return el ? el.getAttribute('data-sitekey') : null;
        }""")
        if recaptcha_key:
            print(f"  🔒 reCAPTCHA v2 detected sitekey: {recaptcha_key[:20]}...")
            token = _solve_recaptcha_v2(recaptcha_key, current_url)
            if token:
                await _inject_captcha_token(page, token, "recaptcha")
                return True

        # hCaptcha
        hcaptcha_key = await page.evaluate("""() => {
            const el = document.querySelector('.h-captcha[data-sitekey], [data-hcaptcha-sitekey]');
            return el ? (el.getAttribute('data-sitekey') || el.getAttribute('data-hcaptcha-sitekey')) : null;
        }""")
        if hcaptcha_key:
            print(f"  🔒 hCaptcha detected sitekey: {hcaptcha_key[:20]}...")
            token = _solve_hcaptcha(hcaptcha_key, current_url)
            if token:
                await _inject_captcha_token(page, token, "hcaptcha")
                return True
    except Exception as e:
        print(f"  ⚠️  captcha detection error: {e}")
    return False


# ─────────────────────────────────────────────────────────────
# Profile helpers
# ─────────────────────────────────────────────────────────────
def _experience_phrase(profile: dict) -> str:
    name  = profile.get("full_name", "").lower()
    years = str(profile.get("years_experience", "")).strip()
    if "shelton" in name:
        return "almost 10 years"
    if "james" in name:
        return "about 4-5 years"
    return f"about {years} years" if years else "several years"


def _work_history_text(base_cv: dict) -> str:
    lines = []
    for i, exp in enumerate(base_cv.get("experience", [])[:3], start=1):
        lines.append(
            f"    Job {i}: {exp.get('title','')} @ {exp.get('company','')} | "
            f"{exp.get('location','Remote')} | {exp.get('duration','')}"
        )
    return "\n".join(lines) or "    Use the attached resume for work history."


def _education_text(base_cv: dict) -> str:
    edu        = base_cv.get("education", {})
    degree     = edu.get("degree", "Bachelor's Degree")
    discipline = edu.get("discipline", "Computer Science")
    if " in " in degree and not edu.get("discipline"):
        discipline = degree.rsplit(" in ", 1)[-1]
    return "\n".join([
        f"    School:     {edu.get('university', '')}",
        f"    Degree:     {degree}",
        f"    Discipline: {discipline}",
        f"    Graduated:  {edu.get('graduation', '')}",
    ])


# ─────────────────────────────────────────────────────────────
# Main apply function
# ─────────────────────────────────────────────────────────────
async def apply_to_job(
    job: dict,
    profile: dict,
    cv_path: str,
    api_key: str,
    base_cv: Optional[dict] = None,
) -> tuple[bool, str]:
    from browser_use import Agent, BrowserSession
    from browser_use.llm.litellm.chat import ChatLiteLLM

    p         = profile
    apply_url = job.get("apply_url") or job.get("job_url", "")
    if not apply_url:
        return False, "No apply URL"

    abs_cv_path = str(Path(cv_path).resolve())
    if not Path(abs_cv_path).exists():
        return False, f"CV file not found: {abs_cv_path}"

    base_cv      = base_cv or {}
    work_history = _work_history_text(base_cv)
    education    = _education_text(base_cv)
    edu          = base_cv.get("education", {})
    school       = edu.get("university", "")
    degree       = edu.get("degree", "Bachelor's Degree")
    discipline   = edu.get("discipline", "Computer Science")
    if " in " in degree and not edu.get("discipline"):
        discipline = degree.rsplit(" in ", 1)[-1]

    task = f"""
    Apply for this job on behalf of the candidate.

    JOB: {job['title']} at {job['company']}
    APPLY URL: {apply_url}

    PERSONAL INFO:
    Full Name: {p['full_name']} | Email: {p['email']} | Phone: {p['phone']}
    Address: {p['address']}, {p['city']}, {p['state']} {p['zip']}, {p['country']}
    LinkedIn: {p.get('linkedin', '')}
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

    ══ CAPTCHA HANDLING ══
    If you see a CAPTCHA (reCAPTCHA, hCaptcha, Cloudflare challenge):
    - Wait up to 60 seconds for it to resolve automatically before giving up.
    - Only report "Application failed: CAPTCHA blocking submission" if still blocked after 60s.

    ══ AUTOCOMPLETE / COMBOBOX FIELDS ══
    NEVER scroll through dropdown lists. Always:
    Clear field → TYPE value → wait 1-2s for suggestions → click match.
      • School     → type "{school}" → click first match
      • Degree     → type "Bachelor" → click "Bachelor's Degree"
      • Discipline → type "{discipline}" → click first match
    If no suggestions appear: close dropdown, click input directly, type again.

    ══ CUSTOM RADIO BUTTONS (div/span role=radio, SVG radios) ══
    1. Scroll element into view, then click normally.
    2. If click doesn't register after 2 attempts: use JavaScript element.click()
    3. Verify selection before moving to next question.
    4. Do NOT click Submit until ALL required fields are filled.

    ══ COUNTRY / LOCATION FIELDS ══
    Type "United States" and select from suggestions, or type directly if free-text.

    ══ STRICT RULES ══
    1. Go to APPLY URL
    2. If 404 → STOP: "Application failed: job page 404"
    3. If BOTH "Apply Manually" AND "Create Account" → choose "Apply Manually"
    4. If ONLY Sign In/Create Account with NO manual path → STOP: "SKIP: requires login to apply"
    5. If email/phone verification code required → STOP: "SKIP: requires email verification"
    6. Do NOT navigate away to other jobs
    7. Fill all fields using info above
    8. Upload resume when asked: {abs_cv_path}
    9. Click Next/Continue/Save on every page until Submit
    10. On success: "Applied successfully to {job['company']}"
        On failure: "Application failed: [reason]"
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

        browser_session = BrowserSession(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
                "--window-size=1920,1080",
            ],
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            wait_between_actions=0.5,        # faster — down from 1.0
            minimum_wait_page_load_time=0.5, # faster — down from 1.0
        )

        # Correct callback signature for browser-use 0.13.1:
        # receives (browser_state_summary, model_output, n_steps)
        async def on_step(browser_state_summary, model_output, n_steps):
            try:
                page = await browser_session.get_current_page()
                if page:
                    solved = await handle_captcha_on_page(page)
                    if solved:
                        print(f"  ✅ CAPTCHA auto-solved at step {n_steps}")
            except Exception:
                pass

        agent = Agent(
            task=task,
            llm=llm,
            browser_session=browser_session,
            available_file_paths=[abs_cv_path],
            max_failures=5,
            flash_mode=True,          # faster: skips redundant screenshots
            max_actions_per_step=5,   # do more per LLM call
            register_new_step_callback=on_step,
        )

        result = await agent.run(max_steps=40)  # was 60 — most forms need <25 steps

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