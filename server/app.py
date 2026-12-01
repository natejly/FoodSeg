"""Laptop server: phone uploads a scan zip, a worker sends it to the cluster (runner), results land in SQLite."""
from __future__ import annotations

import json
import queue
import shutil
import tempfile
import threading
import uuid
import zipfile
from pathlib import Path, PurePosixPath

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from PIL import Image
from pydantic import BaseModel

from . import PIPELINE  # noqa: F401  (puts pipeline/ on sys.path)
from .db import DB
from .runner import ClusterUnavailable

CLUSTER_MSG = "Can't reach the cluster. Run `ssh bouchet` in a terminal (finish the Duo login), then tap Retry."
JOB_FAILED_MSG = "The cluster job failed. Tap Retry; if it fails again, check the Slurm log on Bouchet."
MAX_UNZIPPED_BYTES = 2 * 1024**3
FAILED_STATUSES = ("failed", "naming_failed")


class Edit(BaseModel):
    renames: dict[str, str] = {}
    deletes: list[int] = []


def _bad(msg):
    return HTTPException(400, msg)


def _validate_and_extract(zpath: Path, dest: Path) -> None:
    try:
        _extract(zpath, dest)
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError) as e:
        raise _bad(f"Upload is corrupt or incomplete ({e}). Try the upload again.")


def _extract(zpath: Path, dest: Path) -> None:
    """The phone zips the scan folder, so members sit under one top-level folder; accept that or a flat zip."""
    if not zipfile.is_zipfile(zpath):
        raise _bad("Upload is not a zip file.")
    with zipfile.ZipFile(zpath) as z:
        names = [n for n in z.namelist() if not n.startswith("__MACOSX/")
                 and not (b := PurePosixPath(n).name).startswith("._") and b != ".DS_Store"]
        for n in names:
            p = PurePosixPath(n)
            if p.is_absolute() or ".." in p.parts or "\\" in n:
                raise _bad(f"Zip contains an unsafe path ({n}).")
        metas = [n for n in names if PurePosixPath(n).name == "meta.json" and len(PurePosixPath(n).parts) <= 2]
        if not metas:
            raise _bad("Zip has no meta.json.")
        root = PurePosixPath(metas[0]).parent
        try:
            saved = json.loads(z.read(metas[0]))["savedFrames"]
        except (ValueError, KeyError, TypeError):
            raise _bad("meta.json is unreadable or has no savedFrames.")
        if sum(i.file_size for i in z.infolist()) > MAX_UNZIPPED_BYTES:
            raise _bad(f"Zip is too large when unpacked (limit {MAX_UNZIPPED_BYTES // 1024**3} GB).")
        files = [n for n in names if not n.endswith("/")]
        rgb = [n for n in files if PurePosixPath(n).parent == root / "rgb"]
        if len(rgb) != saved:
            raise _bad(f"Zip has {len(rgb)} rgb frames but meta.json says {saved}; the upload is incomplete.")
        for n in files:
            rel = PurePosixPath(n).relative_to(root) if root != PurePosixPath(".") else PurePosixPath(n)
            if root != PurePosixPath(".") and root not in PurePosixPath(n).parents:
                continue
            out = dest / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            with z.open(n) as src, open(out, "wb") as dst:
                shutil.copyfileobj(src, dst)


def create_app(data_dir, runner, poll_interval: float = 15.0, gpt_assist_allowed: bool = False) -> FastAPI:
    data = Path(data_dir)
    (data / "scans").mkdir(parents=True, exist_ok=True)
    (data / "results").mkdir(exist_ok=True)
    db = DB(data / "foodscan.db")
    jobs: queue.Queue = queue.Queue()
    stopped = threading.Event()
    edit_lock = threading.Lock()

    def fail(mid, msg):
        db.update(mid, stage="failed", error=msg)

    def process(mid):
        row = db.get(mid)
        if row is None:
            return
        finished = False                     # the cluster reported the job done
        try:
            job = row["job_id"]
            if not job:                      # a resumed meal keeps its job; never resubmit
                db.update(mid, stage="sending", error=None)
                job = runner.submit(mid, data / "scans" / mid)
                db.update(mid, stage="queued", job_id=job)
            while True:
                st = runner.poll(job)
                if st == "failed":
                    db.update(mid, job_id=None)      # the job itself died: a retry must resubmit
                    tail = getattr(runner, "failure", {}).get(job, "").strip()
                    return fail(mid, JOB_FAILED_MSG + (f"\nLog tail:\n{tail}" if tail else ""))
                if st == "done":
                    finished = True
                    break
                db.update(mid, stage=st)
                if stopped.wait(poll_interval):
                    return
            db.update(mid, stage="fetching")
            dest = data / "results" / mid
            runner.fetch(mid, dest)
            result = json.loads((dest / "result.json").read_text())
            db.set_result(mid, result)
            with Image.open(dest / "overlay.png") as im:
                im.convert("RGB").resize((160, int(160 * im.height / im.width))).save(dest / "thumb.jpg")
            if result["status"] in FAILED_STATUSES:
                db.update(mid, job_id=None)      # pipeline failed on a finished job: a retry must resubmit
                fail(mid, "; ".join(result.get("warnings") or []) or "The pipeline could not analyze this scan.")
            else:
                db.update(mid, stage="done", error=None)
        except ClusterUnavailable:
            fail(mid, CLUSTER_MSG)
        except Exception as e:  # noqa: BLE001  (the user must see a readable error, not a hung meal)
            tail = ""
            if finished:                     # done but unusable (no result.json, bad JSON): rerunning the job is the only fix
                db.update(mid, job_id=None)
                try:
                    tail = (runner.log_tail(job) or "").strip()
                except Exception:  # noqa: BLE001
                    pass
            fail(mid, f"Processing failed ({type(e).__name__}: {e}). Tap Retry." + (f"\nLog tail:\n{tail}" if tail else ""))

    def worker():
        while not stopped.is_set():
            try:
                mid = jobs.get(timeout=0.1)
            except queue.Empty:
                continue
            process(mid)

    # resume anything left mid-flight (a stored job_id is polled, not resubmitted)
    for r in db.q("select id from meals where stage in ('uploaded','sending','queued','running','fetching') order by created"):
        jobs.put(r["id"])
    thread = threading.Thread(target=worker, daemon=True)
    thread.start()

    app = FastAPI()
    app.state.stop = lambda: (stopped.set(), thread.join(timeout=5))

    def meal_or_404(mid):
        r = db.get(mid)
        if r is None:
            raise HTTPException(404, "No such meal.")
        return r

    def summary(r):
        return {"id": r["id"], "created": r["created"], "stage": r["stage"], "error": r["error"], "job_id": r["job_id"],
                "totals": {k: r[k] for k in ("kcal", "protein_g", "carb_g", "fat_g", "mass_g")},
                "thumb_url": f"/meals/{r['id']}/thumb.jpg"}

    @app.put("/meals")
    async def upload(request: Request, gpt_assist: bool = False, consent_gpt: bool = False):
        # GPT calorie-density assist: off unless the server allows it AND this request explicitly asks for it AND consents to sending item crops to OpenAI.
        if gpt_assist and not gpt_assist_allowed:
            raise _bad("GPT assist is not enabled on this server.")
        if gpt_assist and not consent_gpt:
            raise _bad("GPT assist needs explicit consent: item photos are sent to OpenAI. Resend with consent_gpt=true, or without gpt_assist.")
        mid = uuid.uuid4().hex[:12]
        with tempfile.NamedTemporaryFile(dir=data, suffix=".zip") as tmp:
            async for chunk in request.stream():
                tmp.write(chunk)
            tmp.flush()
            dest = data / "scans" / mid
            try:
                await run_in_threadpool(_validate_and_extract, Path(tmp.name), dest)
            except Exception:
                shutil.rmtree(dest, ignore_errors=True)
                raise
        if gpt_assist:                       # travels with the scan to the job (foodscan.main reads meta.json)
            mp = dest / "meta.json"
            mp.write_text(json.dumps({**json.loads(mp.read_text()), "gptAssist": True, "consentGpt": True}))
        db.add_meal(mid)
        jobs.put(mid)
        return {"meal_id": mid}

    @app.get("/meals")
    def list_meals():
        return [summary(r) for r in db.q("select * from meals order by created desc")]

    @app.get("/meals/{mid}")
    def get_meal(mid: str):
        r = meal_or_404(mid)
        out = summary(r)
        out["result"] = json.loads(r["result_json"]) if r["result_json"] else None
        out["original_result"] = json.loads(r["original_json"]) if r["original_json"] else None
        return out

    def _file(mid, name, mt):
        meal_or_404(mid)
        p = data / "results" / mid / name
        if not p.exists():
            raise HTTPException(404, "Not ready yet.")
        return FileResponse(p, media_type=mt)

    @app.get("/meals/{mid}/overlay.png")
    def overlay(mid: str):
        return _file(mid, "overlay.png", "image/png")

    @app.get("/meals/{mid}/thumb.jpg")
    def thumb(mid: str):
        return _file(mid, "thumb.jpg", "image/jpeg")

    @app.patch("/meals/{mid}/items")
    def patch_items(mid: str, edit: Edit):
        with edit_lock:
            return _patch_items(mid, edit)

    def _patch_items(mid, edit):
        from foodscan.main import recompute
        r = meal_or_404(mid)
        if r["stage"] != "done":
            raise HTTPException(409, "Only a finished meal can be edited.")
        try:
            renames = {int(k): v.strip() for k, v in edit.renames.items()}
        except ValueError:
            raise _bad("Item ids must be integers.")
        if any(not v for v in renames.values()):
            raise _bad("A name cannot be empty.")
        new = recompute(json.loads(r["result_json"]), renames, set(edit.deletes))
        if r["original_json"] is None:
            db.update(mid, original_json=r["result_json"])
        db.set_result(mid, new)
        return {"ok": True}

    @app.delete("/meals/{mid}")
    def delete_meal(mid: str):
        meal_or_404(mid)
        db.q("delete from items where meal_id=?", mid, write=True)
        db.q("delete from meals where id=?", mid, write=True)
        for sub in ("scans", "results"):
            shutil.rmtree(data / sub / mid, ignore_errors=True)
        return {"ok": True}

    @app.post("/meals/{mid}/retry")
    def retry(mid: str):
        r = meal_or_404(mid)
        if r["stage"] != "failed":
            raise HTTPException(409, "Only a failed meal can be retried.")
        db.update(mid, stage="uploaded", error=None)   # keep job_id: retry resumes the same cluster job
        jobs.put(mid)
        return {"ok": True}

    @app.get("/dashboard")
    def dashboard(days: int = 7):
        return db.dashboard(max(1, days))

    @app.get("/health")
    def health():
        try:
            alive, detail = runner.alive()
        except Exception as e:  # noqa: BLE001
            alive, detail = False, f"{e}. Run `ssh bouchet` in a terminal."
        return {"ok": True, "bouchet": bool(alive), "detail": detail}

    return app
