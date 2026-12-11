"""Find licensed footage and fetch only bounded, directly accessible media."""

from __future__ import annotations

import hashlib
from html import unescape
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import tempfile
from time import monotonic
from urllib.error import URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

COMMONS = "https://commons.wikimedia.org/w/api.php"
PEXELS = "https://api.pexels.com"
USER_AGENT = "OriginalShorts/1.0 (https://github.com/tropchick/Animations)"
MAX_REMOTE_SECONDS = 600
VIDEO_EXTENSIONS = {".webm", ".mp4", ".mov", ".ogv", ".m4v", ".mkv"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".avif", ".tif", ".tiff"}
STOP_WORDS = set("a an and as at for in is it of on or that the to video with".split())


class SourceError(RuntimeError):
    """The source is unavailable, unsupported, or lacks adequate reuse metadata."""


def _remaining(deadline: float | None) -> float:
    remaining = 8.0 if deadline is None else deadline - monotonic()
    if remaining <= 0:
        raise SourceError("source deadline exceeded")
    return min(remaining, 8.0)


def _https(url: str) -> str:
    try:
        parts = urlsplit(url)
        host = parts.hostname
        port = parts.port
    except (TypeError, ValueError) as error:
        raise SourceError("invalid HTTPS URL") from error
    if (
        parts.scheme != "https"
        or not host
        or parts.username is not None
        or parts.password is not None
        or port not in (443, None)
        or "." not in host.rstrip(".")
        or host.endswith((".localhost", ".local", ".internal"))
    ):
        raise SourceError("use a direct public HTTPS URL")
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    if literal is not None and not literal.is_global:
        raise SourceError("private IP address is not a media source")
    return url


class MediaRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _https(newurl)
        if req.get_header("Authorization") and urlsplit(req.full_url).hostname != urlsplit(newurl).hostname:
            raise SourceError("refusing to forward authorization to another host")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = build_opener(MediaRedirect())


def _response(url, deadline, headers=None):
    request = Request(_https(url), headers={"User-Agent": USER_AGENT, **(headers or {})})
    return OPENER.open(request, timeout=_remaining(deadline))


def _read(response, deadline, max_bytes, sink):
    length = response.headers.get("Content-Length")
    if length and length.isdecimal() and int(length) > max_bytes:
        raise SourceError("source exceeds download size limit")
    size = 0
    while True:
        _remaining(deadline)
        block = response.read1(min(65536, max_bytes - size + 1))
        if not block:
            break
        size += len(block)
        if size > max_bytes:
            raise SourceError("source exceeds download size limit")
        sink(block)
    if not size:
        raise SourceError("source returned an empty response")


def _json(base, params, deadline, headers=None):
    data = bytearray()
    with _response(f"{base}?{urlencode(params)}", deadline, headers) as response:
        _read(response, deadline, 1_500_000, data.extend)
    result = json.loads(data)
    if result.get("error"):
        raise SourceError(f"source API returned {result['error']}")
    return result


def _text(value) -> str:
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", str(value or ""))).split())


def _extension(url: str) -> str:
    return Path(urlsplit(url).path).suffix.lower()


def validate(candidate: dict) -> dict:
    """Normalize provenance and check commercial use and editing permission.

    For manually supplied records, the user or agent must verify the stated
    rights on the linked evidence page. This validates the record, not ownership.
    """
    item = dict(candidate)
    if not item.get("id") or not item.get("title"):
        raise SourceError("candidate needs an id and title")
    if item.get("kind") not in {"video", "image"}:
        raise SourceError("candidate kind must be video or image")
    if not item.get("path") and not (item.get("media_url") or item.get("segment_url")):
        raise SourceError("candidate needs a local path or direct media URL")
    if item.get("path") and item.get("segment_url"):
        raise SourceError("use either the local cut or the provider's segment URL")
    for field in ("media_url", "segment_url"):
        if item.get(field):
            _https(item[field])
    if not item.get("page_url"):
        raise SourceError("candidate needs a source page")
    _https(item["page_url"])
    if item.get("restrictions") or item.get("reuse_allowed") is False:
        raise SourceError("source has restrictions that require review")

    original_license = _text(item.get("license")).lower()
    license_url = item.get("license_url") or ""
    if license_url.startswith("http://creativecommons.org/"):
        license_url = "https://" + license_url[len("http://") :]
    if not original_license:
        raise SourceError("reuse permission is not documented")
    license_url = _https(license_url)
    parts = urlsplit(license_url)
    cc_host = parts.hostname == "creativecommons.org"
    cc_license = re.fullmatch(r"/licenses/(by|by-sa)/(\d\.\d)(?:/[a-z.-]+)?/?", parts.path)
    if re.search(r"noncommercial|non-commercial|no.?derivatives|\bby-(?:nc|nd)\b", original_license):
        raise SourceError("source prohibits commercial reuse or editing")
    if cc_host and cc_license and original_license.startswith(("cc by ", "cc by-sa ", "creative commons attribution")):
        variant, version = cc_license.groups()
        if ("-sa" in original_license or "sharealike" in original_license or "share alike" in original_license) != (variant == "by-sa"):
            raise SourceError("license name and license URL disagree")
        normalized = f"CC {variant.upper()} {version}"
    elif cc_host and parts.path.rstrip("/") == "/publicdomain/zero/1.0" and original_license.startswith("cc0"):
        normalized = "CC0 1.0"
    elif original_license in {"public domain", "pd", "pdm", "public domain mark"} and (
        (cc_host and parts.path.rstrip("/") == "/publicdomain/mark/1.0")
        or item.get("provider") == "commons" and license_url == item["page_url"]
    ):
        normalized = "Public domain"
    elif (
        original_license == "pexels license" and parts.hostname in {"pexels.com", "www.pexels.com"}
        and parts.path.rstrip("/") == "/license" and urlsplit(item["page_url"]).hostname in {"pexels.com", "www.pexels.com"}
    ):
        normalized = "Pexels License"
    elif (
        original_license == "permission"
        and item.get("commercial_use") is True
        and item.get("derivatives") is True
        and _text(item.get("rights_evidence") or item.get("permission_evidence"))
    ):
        normalized = "Permission"
        item["rights_evidence"] = _text(item.get("rights_evidence") or item.get("permission_evidence"))
    else:
        raise SourceError("source must document commercial reuse and permission to edit")
    if not _text(item.get("author")):
        raise SourceError("candidate needs the author or credited institution")
    item.update(license=normalized, license_url=license_url, author=_text(item["author"]))
    if normalized.startswith("CC BY-SA"):
        item["share_alike"] = True
    if item.get("segment_url"):
        # Segment timestamps must retain their coordinates in the original recording.
        start = item.get("segment_start")
        if not isinstance(start, (int, float)) or not 0 <= start < float("inf"):
            raise SourceError("source-provided segment needs its non-negative segment_start")
        item["offset"] = float(start)
    else:
        item.setdefault("offset", 0.0)
    offset = item["offset"]
    if not isinstance(offset, (int, float)) or not math.isfinite(offset) or offset < 0:
        raise SourceError("source offset must be a non-negative number of seconds")
    return item


def _commons(query, kind, deadline, limit):
    prop = "videoinfo" if kind == "video" else "imageinfo"
    prefix = "vi" if kind == "video" else "ii"
    has = "video" if kind == "video" else "bitmap"
    properties = "url|mime|size|extmetadata"
    if kind == "video":
        properties += "|derivatives|timedtext"
    result = _json(
        COMMONS,
        {
            "action": "query",
            "generator": "search",
            "gsrnamespace": 6,
            "gsrsearch": f"{query} filetype:{has}",
            "gsrlimit": limit,
            "prop": prop,
            f"{prefix}prop": properties,
            f"{prefix}extmetadatafilter": "LicenseShortName|LicenseUrl|Artist|ImageDescription|Restrictions",
            "format": "json",
            "formatversion": 2,
        },
        deadline,
    )
    for page in sorted(result.get("query", {}).get("pages", []), key=lambda page: page.get("index", 0)):
        entries = page.get(prop)
        if not entries:
            continue
        media = entries[0]
        if not media.get("url") or not media.get("descriptionurl"):
            continue
        mime = media.get("mime", "")
        if kind == "video" and not (mime.startswith("video/") or _extension(media["url"]) in VIDEO_EXTENSIONS):
            continue
        if kind == "image" and _extension(media["url"]) not in IMAGE_EXTENSIONS:
            continue
        meta = {key: _text(value.get("value")) for key, value in media.get("extmetadata", {}).items()}
        license_name = meta.get("LicenseShortName", "")
        license_url = meta.get("LicenseUrl", "")
        if not license_url and license_name.lower() == "public domain":
            license_url = media["descriptionurl"]
        if not license_url and license_name.lower().startswith("cc0"):
            license_url = "https://creativecommons.org/publicdomain/zero/1.0/"
        item = {
            "id": f"commons:{page['pageid']}",
            "provider": "commons",
            "title": Path(page["title"].removeprefix("File:")).stem,
            "description": meta.get("ImageDescription", ""),
            "media_url": media["url"],
            "page_url": media["descriptionurl"],
            "kind": kind,
            "license": license_name,
            "license_url": license_url,
            "author": meta.get("Artist", ""),
            "restrictions": meta.get("Restrictions", ""),
            "width": media.get("width", 0),
            "height": media.get("height", 0),
            "size": media.get("size"),
        }
        if kind == "video":
            item["duration"] = media.get("duration")
            alternatives = []
            for derivative in media.get("derivatives", []):
                if derivative.get("type", "").startswith("video/") and derivative.get("src"):
                    bandwidth = derivative.get("bandwidth", 0)
                    size = round(1.15 * bandwidth * item["duration"] / 8) if bandwidth > 0 and item["duration"] else None
                    alternatives.append(
                        {"media_url": derivative["src"], "width": derivative.get("width", 0),
                         "height": derivative.get("height", 0), "size": size}
                    )
            item["alternatives"] = alternatives
            tracks = sorted(media.get("timedtext", []), key=lambda track: not track.get("srclang", "").lower().startswith("en"))
            if tracks:
                item["captions_url"] = tracks[0].get("src")
        yield item


def _pexels(query, kind, deadline, limit, key):
    api = f"{PEXELS}/videos/search" if kind == "video" else f"{PEXELS}/v1/search"
    results = _json(api, {"query": query, "per_page": limit}, deadline, {"Authorization": key})
    key_name = "videos" if kind == "video" else "photos"
    for media in results.get(key_name, []):
        page_url = media["url"]
        slug = urlsplit(page_url).path.strip("/").split("/")[-1]
        title = re.sub(r"-\d+$", "", slug).replace("-", " ").strip()
        item = {
            "id": f"pexels:{kind}:{media['id']}",
            "provider": "pexels",
            "title": title,
            "description": media.get("alt", ""),
            "page_url": page_url,
            "kind": kind,
            "license": "Pexels License",
            "license_url": "https://www.pexels.com/license/",
            "author": (media.get("user") or {}).get("name") if kind == "video" else media.get("photographer"),
            "width": media.get("width", 0),
            "height": media.get("height", 0),
        }
        if kind == "image":
            item["media_url"] = media["src"]["large2x"]
        else:
            variants = [
                {"media_url": file["link"], "width": file.get("width") or 0, "height": file.get("height") or 0,
                 "size": file.get("size")}
                for file in media.get("video_files", [])
                if file.get("file_type") == "video/mp4" and file.get("link")
            ]
            if not variants:
                continue
            item["duration"] = media.get("duration")
            item.update(max(variants, key=lambda variant: variant["height"]))
            item["alternatives"] = variants
        yield item


def discover(queries, context, deadline, limit, *, kinds=("video", "image"), diagnostics=None):
    """Collect and deduplicate candidates from Commons and optional Pexels."""
    found = {}
    queries = list(dict.fromkeys(str(query).strip() for query in queries if str(query).strip()))
    if not queries or limit < 1:
        return []
    pexels_key = os.environ.get("PEXELS_API_KEY")
    providers = [("commons", _commons, ())]
    if pexels_key:
        providers.append(("pexels", _pexels, (pexels_key,)))
    requests = [(provider, fn, args, query, kind) for query in queries[:4] for kind in kinds for provider, fn, args in providers]
    per_request = max(3, min(limit, 8))
    for provider, fetch, args, query, kind in requests:
        if deadline is not None and deadline <= monotonic():
            break
        # A slow provider must leave time for another query or provider.
        request_deadline = min(deadline, monotonic() + 4.0) if deadline is not None else monotonic() + 4.0
        try:
            for candidate in fetch(query, kind, request_deadline, per_request, *args):
                try:
                    candidate = validate(candidate)
                except SourceError as error:
                    if diagnostics is not None:
                        diagnostics.append(f"{provider}: {candidate['title']}: {error}")
                    continue
                found.setdefault(candidate["id"], candidate)
        except (SourceError, OSError, URLError, ValueError, KeyError) as error:
            if diagnostics is not None:
                diagnostics.append(f"{provider} {kind}: {type(error).__name__}")
    ranked = rank(found.values(), {"queries": queries}, context)
    # Reserve representation for video if the quota would be filled with photos.
    videos = [item for item in ranked if item["kind"] == "video"]
    return list({item["id"]: item for item in [*videos[: (limit + 1) // 2], *ranked]}.values())[:limit]


def _tokens(text):
    return set(re.findall(r"[^\W_]+", str(text or "").casefold())) - STOP_WORDS


def _timed_entries(candidate):
    for key in ("chapters", "captions"):
        entries = candidate.get(key) or []
        if isinstance(entries, list):
            yield from (entry for entry in entries if isinstance(entry, dict))


def rank(candidates, shot, context):
    """Metadata prefilter. Visual analysis remains responsible for confirming the action."""
    query = _tokens(" ".join(shot.get("queries") or []))
    action = _tokens(" ".join(str(shot.get(key, "")) for key in ("visual", "action", "description")))
    entity = _tokens(shot.get("subject") or shot.get("entity"))
    context_terms = _tokens(json.dumps(context, ensure_ascii=False) if isinstance(context, dict) else context)
    def score(candidate):
        title = _tokens(candidate.get("title"))
        description = _tokens(candidate.get("description"))
        text = title | description
        timed = set().union(*(_tokens(entry.get("text") or entry.get("title")) for entry in _timed_entries(candidate)))
        return (
            3.0 * len(entity & text) / max(len(entity), 1)
            + 2.0 * len((action or query) & title) / max(len(action or query), 1)
            + 2.0 * len(action & (description | timed)) / max(len(action), 1)
            + len(query & text) / max(len(query), 1)
            + 0.35 * len(context_terms & (text | timed)) / max(len(context_terms), 1)
            + 0.25 * (candidate.get("kind") == "video")
            + 0.10 * (min(candidate.get("width") or 0, candidate.get("height") or 0) >= 720)
        )
    kind = shot.get("media_kind")
    if any(shot.get(key) for key in ("action", "before", "after")):
        kind = "video"
    return sorted(
        (candidate for candidate in candidates if kind is None or candidate.get("kind") == kind),
        key=score, reverse=True,
    )


_TIMESTAMP = re.compile(r"(?:(\d+):)?(\d{2}):(\d{2})[.,](\d{3})")
def _seconds(value):
    match = _TIMESTAMP.fullmatch(value)
    if not match:
        raise ValueError(f"invalid subtitle timestamp: {value}")
    hour, minute, seconds, millis = (int(group or 0) for group in match.groups())
    return hour * 3600 + minute * 60 + seconds + millis / 1000


def load_captions(candidate, deadline):
    """Fetch an optional provider-declared VTT/SRT track before visual search."""
    if candidate.get("captions") or not candidate.get("captions_url"):
        return candidate
    data = bytearray()
    try:
        with _response(candidate["captions_url"], deadline) as response:
            _read(response, deadline, 384_000, data.extend)
    except (SourceError, OSError, URLError):
        return candidate
    captions = []
    for group in re.split(r"\r?\n\s*\r?\n", data.decode("utf-8-sig", "replace")):
        lines = group.splitlines()
        for index, line in enumerate(lines):
            if " --> " not in line:
                continue
            start, end = line.split(" --> ", 1)
            try:
                entry = {"start": _seconds(start.strip()), "end": _seconds(end.split()[0]), "text": _text(" ".join(lines[index+1:]))}
            except (ValueError, IndexError):
                break
            if entry["text"] and entry["end"] > entry["start"]:
                captions.append(entry)
            break
    return {**candidate, "captions": captions}


def acquire(candidate, cache: Path, deadline, max_bytes, *, free_bytes=None) -> Path:
    """Use a verified local file or fetch a bounded copy to the project cache."""
    item = validate(candidate)
    if item.get("path"):
        path = Path(item["path"]).resolve()
        if not path.is_file():
            raise SourceError(f"local source does not exist: {path}")
        return path
    if item.get("segment_url"):
        choices = [{"media_url": item["segment_url"], "size": item.get("segment_size")}]
    else:
        duration = item.get("duration")
        if duration and duration > MAX_REMOTE_SECONDS:
            raise SourceError("long remote video needs a provider-supplied segment URL or a permitted local copy")
        choices = [
            {"media_url": item["media_url"], "size": item.get("size")},
            *sorted(item.get("alternatives") or [], key=lambda option: abs((option.get("height") or 0) - 720)),
        ]
    cache.mkdir(parents=True, exist_ok=True)
    new_file_limit = max_bytes if free_bytes is None else min(max_bytes, free_bytes)
    for choice in choices:
        url = _https(choice["media_url"])
        size = choice.get("size")
        if size and size > max_bytes:
            continue
        extension = _extension(url)
        valid_extensions = VIDEO_EXTENSIONS if item["kind"] == "video" else IMAGE_EXTENSIONS
        if extension not in valid_extensions:
            continue
        fingerprint = hashlib.sha256(url.encode()).hexdigest()[:20]
        target = cache / f"{fingerprint}{extension}"
        if target.is_file() and 0 < target.stat().st_size <= max_bytes:
            return target
        if new_file_limit <= 0 or (size and size > new_file_limit):
            continue
        temp_path = None
        try:
            with _response(url, deadline) as response:
                mime = response.headers.get_content_type()
                if not mime.startswith(item["kind"] + "/") and mime not in {"application/octet-stream", "application/ogg"}:
                    raise SourceError(f"source returned {mime}, expected {item['kind']}")
                with tempfile.NamedTemporaryFile(dir=cache, suffix=".part", delete=False) as handle:
                    temp_path = Path(handle.name)
                    _read(response, deadline, new_file_limit, handle.write)
                temp_path.replace(target)
                return target
        except (SourceError, OSError, URLError):
            if deadline is not None and deadline <= monotonic():
                break
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
    raise SourceError(f"no permitted direct media within download budget for {item['id']}")
