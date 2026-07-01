import asyncio, re
from playwright.async_api import async_playwright

def parse_card_text(text: str, job_url: str) -> dict:
    raw_parts = re.split(r'\||\n', text)
    parts = [p.strip() for p in raw_parts if p.strip()]
    title, company, salary = "", "", "N/A"

    # Skip leading age badges: "5mo", "2d", "3h", "1w", "just now" etc.
    def _is_age_badge(s: str) -> bool:
        s = s.lower().strip()
        return bool(re.match(r'^\d+\s*(?:h|d|m|w|mo|hr|min|sec|hour|day|week|month)s?$', s)) or s == 'just now'

    start = 1 if parts and _is_age_badge(parts[0]) else 0
    if start < len(parts):
        title = parts[start]
        start += 1

    for part in parts:
        if re.search(r'\$\d+k?', part, re.IGNORECASE):
            salary = part.strip()
            break

    skip = {"remote", "full time", "part time", "contract", "united states",
            "us", "job posting", "view all", "see views", "now hiring"}
    location_words = {"virginia", "texas", "california", "florida", "georgia",
                      "kentucky", "illinois", "washington", "colorado", "ohio",
                      "minnesota", "new york", "eden prairie", "austin", "louisville",
                      "boston", "seattle", "denver", "chicago", "atlanta"}

    for part in parts[start:]:
        pl = part.lower()
        if any(s in pl for s in skip): continue
        if re.match(r'^\d+\s*(?:h|d|m|w|mo|hr|min|sec|hour|day|week|month)s?$', pl): continue
        if "$" in part: continue
        if re.match(r'^\d+\+?\s*YOE', part): continue
        if any(w in pl for w in location_words): continue
        if len(part) < 3: continue
        company = re.sub(r'\s*(?:NYSE|NASDAQ|AMEX):\s*\w+:.*$', '', part).strip()
        break

    job_id = "hc_" + job_url.split("/job/")[-1].split("?")[0]
    return {
        "id":          job_id,
        "title":       title.strip(),
        "company":     company.strip(),
        "apply_url":   f"https://hiring.cafe{job_url}" if job_url.startswith("/") else job_url,
        "job_url":     f"https://hiring.cafe{job_url}" if job_url.startswith("/") else job_url,
        "salary":      salary,
        "description": text,
    }

async def fetch_jobs(hiringcafe_url: str, log_fn=None) -> list[dict]:
    def log(msg):
        print(msg)
        if log_fn: log_fn(msg)

    log("  🌐 Opening HiringCafe...")
    jobs, seen_ids = [], set()

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page    = await browser.new_page()
        await page.goto(hiringcafe_url, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(8000)

        for _ in range(5):
            await page.keyboard.press("End")
            await page.wait_for_timeout(1500)

        links = await page.query_selector_all('a[href*="/job/"]')
        log(f"  📋 Found {len(links)} job links")

        for link in links:
            try:
                href = await link.get_attribute("href")
                if not href: continue
                job_id = "hc_" + href.split("/job/")[-1].split("?")[0]
                if job_id in seen_ids: continue
                seen_ids.add(job_id)

                card_text = await page.evaluate("""
                    (el) => {
                        let p = el.parentElement;
                        for (let i = 0; i < 6; i++) {
                            if (!p) break;
                            if (p.className && p.className.includes('rounded-xl'))
                                return p.innerText;
                            p = p.parentElement;
                        }
                        p = el.parentElement?.parentElement?.parentElement;
                        return p ? p.innerText : '';
                    }
                """, link)

                if card_text:
                    job = parse_card_text(card_text, href)
                    if job["title"] and len(job["title"]) > 2:
                        jobs.append(job)
            except:
                continue

        await browser.close()

    log(f"  ✅ Extracted {len(jobs)} unique jobs")
    return jobs