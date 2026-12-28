#!/usr/bin/env python3
"""Zero-dependency HTTP live preview studio for ditmotion renders."""

from __future__ import annotations

import argparse
import html
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED_DIRS = ("build", "docs")
ALLOWED_EXTS = {".mp4", ".gif"}
_META_CACHE: dict[tuple[str, int, int], dict] = {}


def safe_resolve(rel_or_abs: str) -> Path | None:
    """Resolve a path inside the repository root only."""
    try:
        candidate = Path(rel_or_abs)
        if not candidate.is_absolute():
            candidate = ROOT / candidate
        resolved = candidate.resolve()
        resolved.relative_to(ROOT)
        return resolved
    except (ValueError, OSError):
        return None


def list_media_files() -> list[dict]:
    items: list[dict] = []
    for folder in ALLOWED_DIRS:
        base = ROOT / folder
        if not base.is_dir():
            continue
        for entry in sorted(base.rglob("*")):
            if not entry.is_file() or entry.suffix.lower() not in ALLOWED_EXTS:
                continue
            try:
                st = entry.stat()
            except OSError:
                continue
            rel = entry.relative_to(ROOT).as_posix()
            items.append(
                {
                    "path": rel,
                    "name": entry.name,
                    "dir": folder,
                    "ext": entry.suffix.lower(),
                    "size": st.st_size,
                    "mtime": st.st_mtime_ns,
                }
            )
    return items


def _parse_rate(rate: str | None) -> float | None:
    if not rate:
        return None
    if "/" in rate:
        num, den = rate.split("/", 1)
        try:
            n, d = float(num), float(den)
            return n / d if d else None
        except ValueError:
            return None
    try:
        return float(rate)
    except ValueError:
        return None


def probe_media(path: Path) -> dict:
    info: dict = {
        "fps": 30.0,
        "frames": None,
        "duration": None,
        "width": None,
        "height": None,
    }
    if not shutil.which("ffprobe"):
        return info
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height,r_frame_rate,nb_frames,duration",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(path),
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=False)
        if res.returncode != 0:
            return info
        data = json.loads(res.stdout or "{}")
        streams = data.get("streams") or []
        if streams:
            s = streams[0]
            info["width"] = s.get("width")
            info["height"] = s.get("height")
            fps = _parse_rate(s.get("r_frame_rate"))
            if fps and fps > 0:
                info["fps"] = round(fps, 3)
            if s.get("nb_frames") not in (None, "N/A"):
                try:
                    info["frames"] = int(s["nb_frames"])
                except ValueError:
                    pass
            if s.get("duration") not in (None, "N/A"):
                try:
                    info["duration"] = float(s["duration"])
                except ValueError:
                    pass
        if info["duration"] is None:
            fmt_dur = (data.get("format") or {}).get("duration")
            if fmt_dur not in (None, "N/A"):
                try:
                    info["duration"] = float(fmt_dur)
                except ValueError:
                    pass
        if info["frames"] is None and info["duration"] and info["fps"]:
            info["frames"] = int(round(info["duration"] * info["fps"]))
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        pass
    return info


def get_meta(path: Path) -> dict:
    rel = path.relative_to(ROOT).as_posix()
    if not path.is_file():
        return {
            "path": rel,
            "exists": False,
            "mtime": 0,
            "size": 0,
            "ext": path.suffix.lower(),
            "fps": 30.0,
            "frames": None,
            "duration": None,
            "width": None,
            "height": None,
        }
    st = path.stat()
    cache_key = (rel, st.st_mtime_ns, st.st_size)
    if cache_key not in _META_CACHE:
        probed = probe_media(path) if path.suffix.lower() == ".mp4" else {}
        _META_CACHE[cache_key] = {
            "path": rel,
            "exists": True,
            "mtime": st.st_mtime_ns,
            "size": st.st_size,
            "ext": path.suffix.lower(),
            "fps": probed.get("fps", 30.0),
            "frames": probed.get("frames"),
            "duration": probed.get("duration"),
            "width": probed.get("width"),
            "height": probed.get("height"),
        }
    return _META_CACHE[cache_key]


def build_html(default_video: str) -> bytes:
    default_json = json.dumps(default_video)
    title = html.escape(f"ditmotion studio — {default_video}")
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>{title}</title>
<style>
  :root {{
    color-scheme: dark;
    --bg: #0b0d12;
    --panel: #12161f;
    --panel-alt: #181d29;
    --border: #242c3b;
    --text: #e6ebf5;
    --muted: #8a95aa;
    --accent: #5ea1ff;
    --accent-dim: rgba(94, 161, 255, 0.16);
    --warn: #f5b942;
    --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: var(--sans);
    height: 100vh;
    display: grid;
    grid-template-rows: 48px 1fr;
    overflow: hidden;
  }}
  header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 16px;
    background: var(--panel);
    border-bottom: 1px solid var(--border);
    gap: 12px;
  }}
  .brand {{
    display: flex;
    align-items: center;
    gap: 10px;
    font-weight: 600;
    font-size: 14px;
    letter-spacing: 0.01em;
  }}
  .brand .dot {{
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--accent);
    box-shadow: 0 0 10px var(--accent);
  }}
  .active-path {{
    font-family: var(--mono);
    font-size: 12px;
    color: var(--muted);
  }}
  #reloadBanner {{
    display: none;
    align-items: center;
    gap: 8px;
    padding: 4px 10px;
    border-radius: 6px;
    background: rgba(245, 185, 66, 0.14);
    border: 1px solid rgba(245, 185, 66, 0.45);
    color: var(--warn);
    font-size: 12px;
  }}
  #reloadBanner.show {{ display: inline-flex; }}
  #reloadBanner button {{
    background: var(--warn);
    color: #111;
    border: 0;
    border-radius: 4px;
    padding: 3px 8px;
    font-weight: 600;
    font-size: 11px;
    cursor: pointer;
  }}
  .layout {{
    display: grid;
    grid-template-columns: 260px 1fr;
    min-height: 0;
  }}
  aside {{
    background: var(--panel);
    border-right: 1px solid var(--border);
    overflow-y: auto;
    padding: 12px 10px;
  }}
  .aside-title {{
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--muted);
    padding: 4px 8px 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .comp-btn {{
    width: 100%;
    text-align: left;
    background: transparent;
    color: var(--text);
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 7px 9px;
    margin-bottom: 3px;
    cursor: pointer;
    display: flex;
    flex-direction: column;
    gap: 2px;
    font-family: var(--sans);
  }}
  .comp-btn:hover {{ background: var(--panel-alt); }}
  .comp-btn.active {{
    background: var(--accent-dim);
    border-color: rgba(94, 161, 255, 0.45);
  }}
  .comp-name {{
    font-size: 13px;
    font-weight: 500;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .comp-meta {{
    font-family: var(--mono);
    font-size: 11px;
    color: var(--muted);
    display: flex;
    justify-content: space-between;
  }}
  main {{
    display: grid;
    grid-template-rows: 1fr auto;
    min-width: 0;
    min-height: 0;
  }}
  .stage {{
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 20px;
    min-height: 0;
    background:
      radial-gradient(circle at center, rgba(94, 161, 255, 0.06), transparent 60%),
      var(--bg);
  }}
  video, #gifView {{
    max-width: 100%;
    max-height: 100%;
    border-radius: 8px;
    border: 1px solid var(--border);
    background: #000;
    box-shadow: 0 18px 48px rgba(0, 0, 0, 0.55);
  }}
  #gifView {{ display: none; }}
  .empty {{
    color: var(--muted);
    font-family: var(--mono);
    font-size: 13px;
  }}
  .controls {{
    background: var(--panel);
    border-top: 1px solid var(--border);
    padding: 12px 18px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }}
  #scrubber {{
    width: 100%;
    accent-color: var(--accent);
    cursor: pointer;
  }}
  .transport {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
  }}
  .btn-group {{
    display: flex;
    align-items: center;
    gap: 6px;
  }}
  button.ctrl {{
    background: var(--panel-alt);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 500;
    cursor: pointer;
    font-family: var(--mono);
  }}
  button.ctrl:hover {{ border-color: var(--accent); }}
  button.ctrl.active {{
    background: var(--accent-dim);
    border-color: var(--accent);
    color: #fff;
  }}
  .readout {{
    font-family: var(--mono);
    font-size: 12px;
    color: var(--text);
    display: flex;
    align-items: center;
    gap: 16px;
  }}
  .readout span.label {{ color: var(--muted); margin-right: 4px; }}
  .hint {{
    color: var(--muted);
    font-size: 11px;
    font-family: var(--mono);
  }}
</style>
</head>
<body>
<header>
  <div class="brand">
    <span class="dot"></span>
    <span>ditmotion studio</span>
    <span class="active-path" id="activePath"></span>
  </div>
  <div id="reloadBanner">
    <span>File updated on disk</span>
    <button id="reloadBtn" type="button">Reload</button>
  </div>
</header>

<div class="layout">
  <aside>
    <div class="aside-title">
      <span>Renders</span>
      <button class="ctrl" id="refreshListBtn" type="button" style="padding:2px 6px;font-size:10px;">Refresh</button>
    </div>
    <div id="compList"></div>
  </aside>

  <main>
    <div class="stage">
      <video id="video" playsinline preload="metadata" loop></video>
      <img id="gifView" alt="GIF preview" />
      <div class="empty" id="emptyMsg" style="display:none;">File not found on disk.</div>
    </div>

    <div class="controls">
      <input id="scrubber" type="range" min="0" max="1000" value="0" step="1" />
      <div class="transport">
        <div class="btn-group">
          <button class="ctrl" id="stepBackBtn" type="button">-1f</button>
          <button class="ctrl" id="playBtn" type="button">Play</button>
          <button class="ctrl" id="stepFwdBtn" type="button">+1f</button>
        </div>

        <div class="btn-group" id="speedGroup">
          <button class="ctrl" data-speed="0.5" type="button">0.5x</button>
          <button class="ctrl active" data-speed="1" type="button">1x</button>
          <button class="ctrl" data-speed="2" type="button">2x</button>
        </div>

        <div class="readout">
          <div><span class="label">FRAME</span><span id="frameReadout">0 / 0</span></div>
          <div><span class="label">TIME</span><span id="timeReadout">00:00.000</span></div>
          <div><span class="label">FPS</span><span id="fpsReadout">30</span></div>
          <div class="hint">Space · ←/→</div>
        </div>
      </div>
    </div>
  </main>
</div>

<script>
(() => {{
  const video = document.getElementById("video");
  const gifView = document.getElementById("gifView");
  const emptyMsg = document.getElementById("emptyMsg");
  const activePathEl = document.getElementById("activePath");
  const compListEl = document.getElementById("compList");
  const scrubber = document.getElementById("scrubber");
  const playBtn = document.getElementById("playBtn");
  const stepBackBtn = document.getElementById("stepBackBtn");
  const stepFwdBtn = document.getElementById("stepFwdBtn");
  const speedButtons = Array.from(document.querySelectorAll("#speedGroup button"));
  const frameReadout = document.getElementById("frameReadout");
  const timeReadout = document.getElementById("timeReadout");
  const fpsReadout = document.getElementById("fpsReadout");
  const reloadBanner = document.getElementById("reloadBanner");
  const reloadBtn = document.getElementById("reloadBtn");
  const refreshListBtn = document.getElementById("refreshListBtn");

  let currentPath = {default_json};
  let currentMeta = null;
  let currentFps = 30;
  let currentSpeed = 1;
  let isGif = false;
  let scrubbing = false;
  let lastMtime = 0;
  let lastSize = 0;

  function formatBytes(bytes) {{
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(2) + " MB";
  }}

  function formatTimecode(sec) {{
    if (!Number.isFinite(sec) || sec < 0) sec = 0;
    const mins = Math.floor(sec / 60);
    const rem = sec - mins * 60;
    return String(mins).padStart(2, "0") + ":" + rem.toFixed(3).padStart(6, "0");
  }}

  function updateReadout() {{
    if (isGif) {{
      frameReadout.textContent = "GIF";
      timeReadout.textContent = "--:--.---";
      return;
    }}
    const cur = video.currentTime || 0;
    const dur = Number.isFinite(video.duration) ? video.duration : (currentMeta?.duration || 0);
    const totalFrames = currentMeta?.frames || (dur ? Math.round(dur * currentFps) : 0);
    const curFrame = Math.min(totalFrames || Infinity, Math.round(cur * currentFps));
    frameReadout.textContent = `${{curFrame}} / ${{totalFrames}}`;
    timeReadout.textContent = formatTimecode(cur);
    fpsReadout.textContent = String(currentFps);
    if (!scrubbing && dur > 0) {{
      scrubber.value = String(Math.round((cur / dur) * 1000));
    }}
  }}

  function setSpeed(speed) {{
    currentSpeed = speed;
    video.playbackRate = speed;
    speedButtons.forEach((b) => {{
      b.classList.toggle("active", Number(b.dataset.speed) === speed);
    }});
  }}

  function togglePlay() {{
    if (isGif) return;
    if (video.paused) {{
      video.play().catch(() => {{}});
    }} else {{
      video.pause();
    }}
  }}

  function stepFrame(delta) {{
    if (isGif) return;
    video.pause();
    const dt = 1 / (currentFps || 30);
    const dur = Number.isFinite(video.duration) ? video.duration : 0;
    const target = Math.max(0, Math.min(dur || 1e9, (video.currentTime || 0) + delta * dt));
    video.currentTime = target;
    updateReadout();
  }}

  async function fetchMeta(path) {{
    const res = await fetch(`/api/meta?path=${{encodeURIComponent(path)}}&_=${{Date.now()}}`, {{ cache: "no-store" }});
    if (!res.ok) return null;
    return res.json();
  }}

  async function loadMedia(path, preserveTime = false) {{
    currentPath = path;
    activePathEl.textContent = path;
    reloadBanner.classList.remove("show");

    const prevTime = preserveTime && !isGif ? video.currentTime : 0;
    const wasPlaying = preserveTime && !isGif && !video.paused;

    const meta = await fetchMeta(path);
    currentMeta = meta;
    isGif = path.toLowerCase().endsWith(".gif");

    if (!meta || !meta.exists) {{
      video.style.display = "none";
      gifView.style.display = "none";
      emptyMsg.style.display = "block";
      lastMtime = 0;
      lastSize = 0;
      updateReadout();
      renderListActive();
      return;
    }}

    emptyMsg.style.display = "none";
    lastMtime = meta.mtime;
    lastSize = meta.size;
    currentFps = meta.fps || 30;
    const srcUrl = `/media?path=${{encodeURIComponent(path)}}&v=${{meta.mtime}}`;

    if (isGif) {{
      video.pause();
      video.style.display = "none";
      gifView.style.display = "block";
      gifView.src = srcUrl;
      scrubber.disabled = true;
      playBtn.disabled = true;
      stepBackBtn.disabled = true;
      stepFwdBtn.disabled = true;
    }} else {{
      gifView.style.display = "none";
      video.style.display = "block";
      scrubber.disabled = false;
      playBtn.disabled = false;
      stepBackBtn.disabled = false;
      stepFwdBtn.disabled = false;
      video.src = srcUrl;
      video.load();
      video.onloadedmetadata = () => {{
        setSpeed(currentSpeed);
        if (prevTime > 0 && Number.isFinite(video.duration)) {{
          video.currentTime = Math.min(prevTime, Math.max(0, video.duration - 0.001));
        }}
        if (wasPlaying) video.play().catch(() => {{}});
        updateReadout();
      }};
    }}
    updateReadout();
    renderListActive();
  }}

  function renderListActive() {{
    compListEl.querySelectorAll(".comp-btn").forEach((btn) => {{
      btn.classList.toggle("active", btn.dataset.path === currentPath);
    }});
  }}

  async function refreshList() {{
    const res = await fetch(`/api/list?_=${{Date.now()}}`, {{ cache: "no-store" }});
    if (!res.ok) return;
    const data = await res.json();
    const items = data.items || [];
    compListEl.innerHTML = "";
    items.forEach((item) => {{
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "comp-btn" + (item.path === currentPath ? " active" : "");
      btn.dataset.path = item.path;
      btn.innerHTML = `
        <span class="comp-name">${{item.name}}</span>
        <span class="comp-meta"><span>${{item.dir}}</span><span>${{formatBytes(item.size)}}</span></span>
      `;
      btn.onclick = () => loadMedia(item.path, false);
      compListEl.appendChild(btn);
    }});
  }}

  async function pollMeta() {{
    if (!currentPath) return;
    const meta = await fetchMeta(currentPath);
    if (!meta || !meta.exists) return;
    if (lastMtime && (meta.mtime !== lastMtime || meta.size !== lastSize)) {{
      reloadBanner.classList.add("show");
    }}
  }}

  playBtn.onclick = togglePlay;
  stepBackBtn.onclick = () => stepFrame(-1);
  stepFwdBtn.onclick = () => stepFrame(1);
  speedButtons.forEach((b) => {{
    b.onclick = () => setSpeed(Number(b.dataset.speed));
  }});
  reloadBtn.onclick = () => loadMedia(currentPath, true);
  refreshListBtn.onclick = refreshList;

  video.addEventListener("play", () => {{ playBtn.textContent = "Pause"; }});
  video.addEventListener("pause", () => {{ playBtn.textContent = "Play"; }});
  video.addEventListener("timeupdate", updateReadout);
  video.addEventListener("seeked", updateReadout);

  scrubber.addEventListener("input", () => {{
    if (isGif) return;
    scrubbing = true;
    const dur = Number.isFinite(video.duration) ? video.duration : 0;
    if (dur > 0) {{
      video.currentTime = (Number(scrubber.value) / 1000) * dur;
    }}
    updateReadout();
  }});
  scrubber.addEventListener("change", () => {{ scrubbing = false; }});

  window.addEventListener("keydown", (e) => {{
    if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") return;
    if (e.code === "Space") {{
      e.preventDefault();
      togglePlay();
    }} else if (e.code === "ArrowLeft") {{
      e.preventDefault();
      stepFrame(-1);
    }} else if (e.code === "ArrowRight") {{
      e.preventDefault();
      stepFrame(1);
    }}
  }});

  refreshList();
  loadMedia(currentPath, false);
  setInterval(pollMeta, 1500);
}})();
</script>
</body>
</html>
"""
    return page.encode("utf-8")


RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")


def make_handler(default_video: str):
    html_bytes = build_html(default_video)

    class StudioHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            # Keep terminal output quiet unless there's an error.
            return

        def _send_json(self, payload: dict, status: int = HTTPStatus.OK) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _serve_media(self, target: Path) -> None:
            if not target.is_file() or target.suffix.lower() not in ALLOWED_EXTS:
                self.send_error(HTTPStatus.NOT_FOUND, "Media file not found")
                return
            file_size = target.stat().st_size
            ctype, _ = mimetypes.guess_type(target.name)
            if not ctype:
                ctype = "video/mp4" if target.suffix.lower() == ".mp4" else "image/gif"

            range_hdr = self.headers.get("Range")
            start = 0
            end = file_size - 1
            status = HTTPStatus.OK

            if range_hdr:
                m = RANGE_RE.match(range_hdr.strip())
                if m:
                    s_str, e_str = m.groups()
                    if s_str:
                        start = int(s_str)
                        if e_str:
                            end = int(e_str)
                    elif e_str:
                        suffix_len = int(e_str)
                        start = max(0, file_size - suffix_len)
                    if start >= file_size or start > end:
                        self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                        self.send_header("Content-Range", f"bytes */{file_size}")
                        self.end_headers()
                        return
                    end = min(end, file_size - 1)
                    status = HTTPStatus.PARTIAL_CONTENT

            length = end - start + 1
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(length))
            if status == HTTPStatus.PARTIAL_CONTENT:
                self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()

            chunk_size = 64 * 1024
            try:
                with target.open("rb") as f:
                    f.seek(start)
                    remaining = length
                    while remaining > 0:
                        data = f.read(min(chunk_size, remaining))
                        if not data:
                            break
                        self.wfile.write(data)
                        remaining -= len(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)

            if parsed.path in ("/", "/index.html"):
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html_bytes)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(html_bytes)
                return

            if parsed.path == "/api/list":
                self._send_json({"items": list_media_files()})
                return

            if parsed.path == "/api/meta":
                req_path = (qs.get("path") or [default_video])[0]
                resolved = safe_resolve(req_path)
                if resolved is None:
                    self._send_json({"error": "Invalid path"}, status=HTTPStatus.BAD_REQUEST)
                    return
                self._send_json(get_meta(resolved))
                return

            if parsed.path == "/media":
                req_path = (qs.get("path") or [default_video])[0]
                resolved = safe_resolve(req_path)
                if resolved is None:
                    self.send_error(HTTPStatus.BAD_REQUEST, "Invalid path")
                    return
                self._serve_media(resolved)
                return

            self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    return StudioHandler


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Zero-dependency HTTP live preview studio for ditmotion renders."
    )
    parser.add_argument(
        "--video",
        default="build/mega_demo.mp4",
        help="Default video or GIF path to load (default: build/mega_demo.mp4).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        help="Port to bind the local HTTP server (default: 8765).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    resolved = safe_resolve(args.video)
    if resolved is not None:
        default_rel = resolved.relative_to(ROOT).as_posix()
    else:
        default_rel = args.video

    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(default_rel))
    url = f"http://127.0.0.1:{args.port}/"
    print(f"ditmotion studio serving {default_rel} at {url}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
