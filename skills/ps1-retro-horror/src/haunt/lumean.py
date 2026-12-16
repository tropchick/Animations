"""Optional, isolated Lumean v4 order client. The renderer NEVER imports this module.
A line is one continuous unit, under a preconfigured account template and an explicit quote gate.
"""

import json, os, re, uuid
from pathlib import Path
from urllib.request import build_opener, Request, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from .voice import validate_line, decode, edges, resolve
from .render import json_key, atomic

API = "https://api.lumean.app/api/public"
MODEL = "eleven_v4"


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _read(req, limit):
    try:
        with build_opener(_NoRedirect).open(req, timeout=45) as src:
            buf = src.read(limit + 1)
    except HTTPError as exc:
        # Never put signed URLs, full text or raw provider response into error traces.
        raise RuntimeError(f"Lumean HTTP {exc.code}. No automatic retry or top-up.") from None
    except (TimeoutError, URLError, OSError):
        raise RuntimeError(
            "Lumean transport error. Reconcile any pending receipt before retrying."
        ) from None
    if len(buf) > limit:
        raise RuntimeError("Response too large")
    return buf


def api(path, payload=None):
    if not path.startswith("/") or ".." in path:
        raise ValueError("Bad request path")
    key = os.environ.get("LUMEAN_API_KEY", "").strip()
    if not key or not re.fullmatch("[!-~]+", key):
        raise ValueError("Set LUMEAN_API_KEY privately in this process only")
    data = json.dumps(payload, ensure_ascii=False).encode() if payload is not None else None
    req = Request(
        API + path,
        data=data,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-API-KEY": key,
        },
    )
    response = json.loads(_read(req, 4 * 1024 * 1024))
    if response.get("success") is not True or not isinstance(response.get("data"), dict):
        raise RuntimeError("Unexpected Lumean response; no retry")
    return response["data"]


def signed_audio(url):
    u = urlsplit(url)
    if (
        u.scheme != "https"
        or u.username
        or u.password
        or u.port not in (443, None)
        or not (u.hostname or "").endswith(".lumean.app")
    ):
        raise ValueError(
            "Unknown storage host. Check the service manually. Never forward the API key."
        )
    data = _read(Request(url), 64 * 1024 * 1024)
    if not (
        data.startswith((b"ID3", b"RIFF", b"fLaC", b"OggS"))
        or data[4:8] == b"ftyp"
        or (len(data) > 1 and data[0] == 255 and data[1] & 224 == 224)
    ):
        raise ValueError("Not a recognized audio file")
    return data


def payload(cue):
    text = validate_line(cue)
    suffix = cue["actor"].upper().replace("-", "_")
    template = os.environ.get("LUMEAN_TEMPLATE_" + suffix, "")
    voice = os.environ.get("LUMEAN_VOICE_" + suffix, "")
    if not template or not voice:
        raise ValueError(f"Set LUMEAN_TEMPLATE_{suffix} and LUMEAN_VOICE_{suffix}")
    template = str(uuid.UUID(template))
    if not re.fullmatch(r"[A-Za-z0-9_\-]{3,100}", voice):
        raise ValueError("Unexpected voice ID")
    cfg = {
        "model_id": MODEL,
        "voice_id": voice,
        "mode": "mode_v1",
        "language_code": cue.get("lang", "en").split("-")[0],
    }
    return {
        "template_id": template,
        "input_text": text,
        "config_override": {"generation_mode": "default", "tts_settings": cfg},
    }


def check_template(template, body, ordered=False):
    cfg = (template or {}).get("config") or {}
    tts = cfg.get("tts_settings", {})
    expect = body["config_override"]["tts_settings"]
    if template.get("service_key") != "elevenlabs" or tts.get("model_id") != MODEL:
        raise ValueError("Use a v4 ElevenLabs template. No service/model substitution.")
    if cfg.get("generation_mode", "default") != "default":
        raise ValueError("Refusing non-default generation mode")
    if ordered and any(tts.get(k) != expect[k] for k in ("voice_id", "language_code")):
        raise ValueError("Order snapshot differs from requested voice/language. Stop and inspect.")


def run(cue, root, action="dry", allow_paid=False, max_units=None):
    text = validate_line(cue)
    if action == "dry":
        profile = cue["actor"].upper().replace("-", "_")
        return dict(
            network=False,
            charged=False,
            mode="default",
            model=MODEL,
            characters=len(text),
            needs=["LUMEAN_API_KEY", "LUMEAN_TEMPLATE_" + profile, "LUMEAN_VOICE_" + profile],
        )
    if action not in ("quote", "submit", "fetch"):
        raise ValueError("Unknown remote action")
    if action == "submit" and (not allow_paid or not isinstance(max_units, int) or max_units <= 0):
        raise ValueError("Separate spend approval, --allow-paid and positive --max-units required")
    body = payload(cue)
    tag = json_key(body)
    folder = resolve(Path(root), ".voice")
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    receipt = folder / (tag + ".json")
    take = folder / (tag + ".audio")
    if receipt.is_symlink() or take.is_symlink():
        raise ValueError("Unsafe local receipt")
    if action == "fetch":
        if not receipt.is_file():
            raise ValueError(
                "No matching order. Check approved template, voice, and original wording."
            )
        record = json.loads(receipt.read_text("utf8"))
        if not record.get("id"):
            raise ValueError("Unconfirmed order: check provider history before doing anything else")
        order = str(uuid.UUID(record["id"]))
        status = api("/orders/" + order)
        state = status.get("status")
        if state in ("partially_completed", "cancelled", "failed", "compensated"):
            raise RuntimeError(f"Order {state}. No retry. Inspect the existing order.")
        if state not in ("completed", "result_delivered"):
            return {"state": state, "next": "fetch", "created": False}
        check_template(status.get("template") or {}, body, True)
        files = (status.get("result") or {}).get("files", [])
        if status.get("files_expired") or len(files) != 1 or not isinstance(files[0], str):
            raise ValueError("Need one available merged file. Inspect existing order.")
        if not take.exists():
            signed = api("/storage/url", {"path": files[0], "download": True})
            raw = signed_audio(signed["url"])
            tmp = take.with_suffix(".partial")
            with tmp.open("xb") as f:
                f.write(raw)
            tmp.replace(take)
        wave = decode(take)
        edges(wave)
        return {
            "state": state,
            "file": take.relative_to(Path(root).resolve()).as_posix(),
            "model": MODEL,
            "created": False,
        }
    if action == "submit" and receipt.exists():
        raise ValueError(
            "Duplicate prevented: use fetch or inspect existing receipt, never resubmit on timeout"
        )
    check_template(api("/templates/" + body["template_id"]), body)
    preview = api("/orders/chunks/preview", {**body, "generation_mode": "default"})
    if (
        preview.get("paragraphs", "unknown") is not None
        or preview.get("voiced_empty")
        or preview.get("has_blocked_content")
        or preview.get("blocked_chunks")
    ):
        raise ValueError(
            "Preview blocked, empty, missing mode, or not continuous. Submission stopped."
        )
    units = preview["total_price_units"]
    if type(units) != int or units < 0:
        raise ValueError("Invalid quote")
    result = {
        "quoted_units": units,
        "chunks": preview["chunks_count"],
        "created": False,
        "mode": "default",
        "model": MODEL,
    }
    if action == "quote":
        return result
    if units > max_units:
        raise ValueError("Quote exceeds approved token threshold. Submission stopped.")
    # /orders lacks a guaranteed idempotency key. A failed or timed-out POST must not be replayed.
    with receipt.open("x", encoding="utf8") as f:
        json.dump({"state": "submitting", "quote": units}, f)
        f.flush()
        os.fsync(f.fileno())
    record = api("/orders", body)
    order_id = str(uuid.UUID(record["id"]))
    atomic(receipt, {"id": order_id, "quote": units, "charged": record.get("price_units")})
    return {**result, "created": True, "price_units": record.get("price_units"), "next": "fetch"}
