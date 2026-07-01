import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, Set

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from agents.cv_generator import create_tailored_cv
from agents.database import (
    init_db, get_setting, set_setting,
    is_seen, mark_seen, log_application,
    get_all_applications, get_stats
)
from agents.job_monitor import fetch_jobs
from agents.manual_cv import init_manual_cv_db, save_manual_cv_entry, get_manual_cv_history
from agents.profiles import (
    delete_profile, get_profile, init_profiles_db, list_profiles,
    profile_summary, save_profile
)
from agents.applicant import apply_to_job

app = FastAPI()

# ── State ─────────────────────────────────────────────────────
bot_running   = False
bot_task      = None
active_profile = None
ws_clients: Set[WebSocket] = set()
log_buffer    = []   # last 200 log lines

# ── WebSocket broadcast ───────────────────────────────────────
async def broadcast(msg: str, level: str = "info"):
    entry = {"time": datetime.now().strftime("%H:%M:%S"), "msg": msg, "level": level}
    log_buffer.append(entry)
    if len(log_buffer) > 200:
        log_buffer.pop(0)
    dead = set()
    for ws in ws_clients:
        try:
            await ws.send_text(json.dumps(entry))
        except:
            dead.add(ws)
    ws_clients.difference_update(dead)

def log(msg: str, level: str = "info"):
    print(f"[{level.upper()}] {msg}")
    asyncio.create_task(broadcast(msg, level))

# ── Bot loop ──────────────────────────────────────────────────
async def bot_loop(profile_id: int):
    global bot_running
    global active_profile
    profile_row = get_profile(profile_id)
    if not profile_row:
        bot_running = False
        await broadcast("❌ Selected profile was not found", "error")
        return

    active_profile = profile_summary(profile_row)
    profile = profile_row["profile"]
    base_cv = profile_row["base_cv"]
    await broadcast(f"🚀 Bot started for {active_profile['label']}", "success")

    while bot_running:
        try:
            url       = get_setting("hiringcafe_url")
            api_key   = get_setting("grok_api_key")
            delay     = int(get_setting("delay_between_jobs") or 30)
            interval  = int(get_setting("check_interval") or 900)

            if not api_key:
                await broadcast("❌ No Grok API key set — go to Settings", "error")
                await asyncio.sleep(10)
                continue

            await broadcast(f"🔍 Scanning HiringCafe — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

            all_jobs = await fetch_jobs(url, log_fn=lambda m: asyncio.create_task(broadcast(m)))

            new_jobs = [j for j in all_jobs if j.get("id") and not is_seen(j["id"], profile_id)]
            await broadcast(f"📊 {len(all_jobs)} fetched | {len(new_jobs)} new")

            if not new_jobs:
                await broadcast("💤 No new jobs found")
            else:
                await broadcast(f"📬 {len(new_jobs)} new job(s) found!")
                for i, job in enumerate(new_jobs):
                    if not bot_running:
                        break

                    await broadcast(f"─── {job['title']} @ {job['company']} | {job.get('salary','N/A')}")
                    mark_seen(job["id"], profile_id)

                    # Generate CV
                    cv_path = create_tailored_cv(job, base_cv, profile, api_key)
                    if not cv_path:
                        await broadcast(f"⚠️  CV generation failed for {job['title']}", "warn")
                        log_application(
                            job, status="failed", fail_reason="CV generation failed",
                            profile_id=profile_id, profile_label=active_profile["label"]
                        )
                        continue

                    await broadcast(f"📄 CV generated: {os.path.basename(cv_path)}", "success")
                    await asyncio.sleep(10)

                    # Apply
                    success, reason = await apply_to_job(job, profile, cv_path, api_key, base_cv)

                    if success:
                        log_application(
                            job, status="applied", cv_path=cv_path,
                            profile_id=profile_id, profile_label=active_profile["label"]
                        )
                        await broadcast(f"✅ Applied: {job['title']} @ {job['company']}", "success")
                    elif reason in ("requires_login", "requires_email_verification"):
                        log_application(
                            job, status="skipped_login", fail_reason=reason,
                            profile_id=profile_id, profile_label=active_profile["label"]
                        )
                        await broadcast(f"⏭️  Skipped ({reason}): {job['company']}", "warn")
                    else:
                        log_application(
                            job, status="failed", cv_path=cv_path, fail_reason=reason,
                            profile_id=profile_id, profile_label=active_profile["label"]
                        )
                        await broadcast(f"❌ Failed: {job['title']} — {reason[:80]}", "error")

                    if i < len(new_jobs) - 1:
                        await broadcast(f"⏳ Waiting {delay}s before next job...")
                        await asyncio.sleep(delay)

            await broadcast(f"⏳ Next scan in {interval // 60} minutes...")
            for _ in range(interval):
                if not bot_running:
                    break
                await asyncio.sleep(1)

        except asyncio.CancelledError:
            break
        except Exception as e:
            await broadcast(f"💥 Bot error: {e}", "error")
            await asyncio.sleep(30)

    await broadcast("⏹ Bot stopped", "warn")
    active_profile = None

# ── REST API ──────────────────────────────────────────────────
class SettingsPayload(BaseModel):
    hiringcafe_url:       str = ""
    grok_api_key:         str = ""
    delay_between_jobs:   str = "30"
    check_interval:       str = "900"

class StartPayload(BaseModel):
    profile_id: int

class ProfilePayload(BaseModel):
    label: str = ""
    profile: dict
    base_cv: dict

class ManualCvPayload(BaseModel):
    job_description: str
    profile_id: int | None = None

@app.on_event("startup")
def startup():
    init_db()
    init_profiles_db()
    init_manual_cv_db()
    print("✅ Databases ready")

@app.get("/api/status")
def get_status():
    return {
        "running": bot_running,
        "active_profile": active_profile,
        "stats":   get_stats(),
    }

@app.post("/api/start")
async def start_bot(payload: StartPayload):
    global bot_running, bot_task
    if bot_running:
        return {"ok": False, "msg": "Bot already running"}
    if not get_profile(payload.profile_id):
        return {"ok": False, "msg": "Selected profile not found"}
    bot_running = True
    bot_task    = asyncio.create_task(bot_loop(payload.profile_id))
    return {"ok": True, "msg": "Bot started"}

@app.post("/api/stop")
async def stop_bot():
    global bot_running, bot_task, active_profile
    bot_running = False
    active_profile = None
    if bot_task:
        bot_task.cancel()
        bot_task = None
    return {"ok": True, "msg": "Bot stopped"}

@app.get("/api/settings")
def read_settings():
    return {
        "hiringcafe_url":     get_setting("hiringcafe_url"),
        "grok_api_key":       get_setting("grok_api_key"),
        "delay_between_jobs": get_setting("delay_between_jobs"),
        "check_interval":     get_setting("check_interval"),
    }

@app.post("/api/settings")
def save_settings(payload: SettingsPayload):
    if payload.hiringcafe_url:
        set_setting("hiringcafe_url", payload.hiringcafe_url)
    if payload.grok_api_key:
        set_setting("grok_api_key", payload.grok_api_key)
    if payload.delay_between_jobs:
        set_setting("delay_between_jobs", payload.delay_between_jobs)
    if payload.check_interval:
        set_setting("check_interval", payload.check_interval)
    return {"ok": True}

@app.get("/api/applications")
def get_applications(profile_id: Optional[int] = None):
    return get_all_applications(profile_id)

@app.get("/api/stats")
def read_stats(profile_id: Optional[int] = None):
    return get_stats(profile_id)

@app.get("/api/profiles")
def read_profiles():
    return list_profiles()

@app.get("/api/profiles/{profile_id}")
def read_profile(profile_id: int):
    profile = get_profile(profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile

@app.post("/api/profiles")
def create_profile(payload: ProfilePayload):
    return save_profile(payload.dict())

@app.put("/api/profiles/{profile_id}")
def update_profile(profile_id: int, payload: ProfilePayload):
    saved = save_profile(payload.dict(), profile_id)
    if not saved:
        raise HTTPException(status_code=404, detail="Profile not found")
    return saved

@app.delete("/api/profiles/{profile_id}")
def remove_profile(profile_id: int):
    if not delete_profile(profile_id):
        raise HTTPException(status_code=400, detail="Cannot delete profile")
    return {"ok": True}

@app.get("/api/cv/{filename}")
def download_cv(filename: str):
    path = Path("output/resumes") / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="CV not found")
    return FileResponse(str(path), media_type="application/pdf", filename=filename)

@app.post("/api/manual-cv/generate")
def generate_manual_cv(payload: ManualCvPayload):
    api_key = get_setting("grok_api_key")
    if not api_key:
        raise HTTPException(status_code=400, detail="No Grok API key set")
    if not payload.job_description.strip():
        raise HTTPException(status_code=400, detail="Job description is required")

    from agents.manual_cv import parse_job_description
    extracted = parse_job_description(payload.job_description, api_key)
    job_title = extracted.get("title", "") or "Manual Application"
    company   = extracted.get("company", "") or "Manual"

    profiles_to_process = []
    if payload.profile_id:
        row = get_profile(payload.profile_id)
        if not row:
            raise HTTPException(status_code=404, detail="Profile not found")
        profiles_to_process.append(row)
    else:
        profiles_to_process = [get_profile(p["id"]) for p in list_profiles()]
        profiles_to_process = [p for p in profiles_to_process if p]

    job = {
        "id": f"manual-{int(datetime.now().timestamp())}",
        "title": job_title,
        "company": company,
        "description": payload.job_description,
        "apply_url": "",
        "job_url": "",
        "salary": "N/A",
    }

    results = []
    for row in profiles_to_process:
        profile = row["profile"]
        base_cv = row["base_cv"]
        label = profile_summary(row)["label"]
        try:
            cv_path = create_tailored_cv(job, base_cv, profile, api_key)
            if cv_path:
                save_manual_cv_entry(
                    profile_id=row["id"],
                    profile_label=label,
                    job_title=job_title,
                    company=company,
                    job_requirements=payload.job_description,
                    job_site=extracted.get("job_site", ""),
                    cv_filename=os.path.basename(cv_path),
                    cv_path=cv_path,
                )
                results.append({
                    "profile_id": row["id"],
                    "profile_label": label,
                    "cv_filename": os.path.basename(cv_path),
                    "status": "success",
                })
            else:
                results.append({
                    "profile_id": row["id"],
                    "profile_label": label,
                    "status": "failed",
                    "error": "PDF generation failed",
                })
        except Exception as e:
            results.append({
                "profile_id": row["id"],
                "profile_label": label,
                "status": "failed",
                "error": str(e),
            })

    return {"results": results, "extracted": extracted}

@app.get("/api/manual-cv/history")
def read_manual_cv_history(profile_id: int | None = None):
    return get_manual_cv_history(profile_id)

@app.get("/api/manual-cv/download/{filename}")
def download_manual_cv(filename: str):
    path = Path("output/resumes") / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="CV not found")
    return FileResponse(str(path), media_type="application/pdf", filename=filename)

@app.websocket("/ws/logs")
async def ws_logs(websocket: WebSocket):
    await websocket.accept()
    ws_clients.add(websocket)
    # Send recent history
    for entry in log_buffer[-50:]:
        await websocket.send_text(json.dumps(entry))
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_clients.discard(websocket)

# ── Serve frontend ────────────────────────────────────────────
@app.get("/")
def serve_frontend():
    return FileResponse("static/index.html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=False)
