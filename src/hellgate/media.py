"""YouTube URL normalization and zero-token/routed transcript extraction."""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from .config import windows_no_window_kwargs


class MediaExtractor:
    """Handles `/api/yt-transcript` using yt-dlp -> optional local-transcribe -> opt-in AI."""

    def __init__(self) -> None:
        self._cache: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def normalize_youtube_url(self, url: str) -> tuple[str, str]:
        try:
            u = urllib.parse.urlparse((url or "").strip())
            if u.scheme not in ("http", "https"):
                return "", ""
            host = (u.hostname or "").lower()
            vid = ""
            if host == "youtu.be":
                vid = u.path.strip("/").split("/")[0]
            elif host in ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"):
                qs = urllib.parse.parse_qs(u.query)
                vid = (qs.get("v") or [""])[0]
                if not vid and u.path.startswith("/shorts/"):
                    parts = u.path.split("/")
                    vid = parts[2] if len(parts) > 2 else ""
            if vid and re.fullmatch(r"[A-Za-z0-9_-]{6,32}", vid):
                return vid, f"https://www.youtube.com/watch?v={vid}"
        except Exception:
            pass
        return "", ""

    def extract_transcript(
        self,
        raw_url: str,
        *,
        title: str = "",
        author: str = "",
        language: str = "",
        allow_gemini: bool = False,
        local_transcribe_bin: str = "",
        gemini_api_key: str = "",
    ) -> dict[str, Any]:
        vid, clean_url = self.normalize_youtube_url(raw_url)
        if not vid:
            raise ValueError("Invalid YouTube URL")

        with self._lock:
            cached = self._cache.get(vid)
            if cached and (cached.get("source") != "gemini-api" or allow_gemini):
                return cached

        # 1. Zero-token yt-dlp subtitle pull
        if shutil.which("yt-dlp"):
            with tempfile.TemporaryDirectory() as tmpd:
                out_tmpl = os.path.join(tmpd, "sub")
                cmd = ["yt-dlp"]
                if shutil.which("node"):
                    cmd += ["--js-runtimes", "node"]
                cmd += ["--write-auto-sub", "--write-sub", "--sub-lang", "en.*,en", "--skip-download", "--sub-format", "vtt", "-o", out_tmpl, clean_url]
                try:
                    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10, check=False, **windows_no_window_kwargs())
                    vtts = glob.glob(os.path.join(tmpd, "*.vtt"))
                    if vtts:
                        lines, seen = [], set()
                        with open(vtts[0], encoding="utf-8", errors="ignore") as fh:
                            for ln in fh:
                                ln = re.sub(r"<[^>]+>", "", ln).strip()
                                if not ln or ln.startswith(("WEBVTT", "Kind:", "Language:")) or "-->" in ln or ln.isdigit():
                                    continue
                                if ln not in seen:
                                    seen.add(ln)
                                    lines.append(ln)
                        txt = "\n".join(lines).strip()
                        if len(txt) > 80:
                            res = {"ok": True, "videoId": vid, "url": clean_url, "transcript": txt[:32000], "source": "yt-dlp", "hasTranscript": True}
                            with self._lock:
                                self._cache[vid] = res
                            return res
                except Exception:
                    pass

        # 2. Optional local ASR binary (e.g. ~/.local/bin/local-transcribe)
        local_err = "local-transcribe not configured"
        if local_transcribe_bin and os.path.isfile(os.path.expanduser(local_transcribe_bin)):
            try:
                hint = " — ".join(p for p in (title.strip(), author.strip()) if p)[:180]
                cmd = [os.path.expanduser(local_transcribe_bin), "--json"]
                if language.strip():
                    cmd += ["--lang", language.strip()]
                if hint:
                    cmd += ["--prompt", hint]
                cmd.append(clean_url)
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=420, check=False, **windows_no_window_kwargs())
                lines = (proc.stdout or "").strip().splitlines()
                if lines:
                    data = json.loads(lines[-1])
                    txt = (data.get("transcript") or "").strip()
                    if data.get("ok") and txt:
                        res = {
                            "ok": True,
                            "videoId": vid,
                            "url": clean_url,
                            "transcript": txt[:48000],
                            "source": "local-whisper",
                            "model": data.get("model", ""),
                            "device": data.get("device", ""),
                            "hasTranscript": False,
                        }
                        with self._lock:
                            self._cache[vid] = res
                        return res
                    local_err = str(data.get("error") or proc.stderr or "empty output").strip()[:200]
            except Exception as exc:
                local_err = str(exc)[:200]

        if not allow_gemini:
            raise RuntimeError(f"Local extraction unavailable ({local_err}). Enable AI fallback or add a Gemini key in Hell'sGate.")
        if not gemini_api_key:
            raise RuntimeError("No Gemini API key available for fallback YouTube extraction.")

        prompt = (
            f"Extract a faithful, timestamped transcript & spoken-content capture.\nVideo title: {title or vid}\n"
            "Output ONLY clean Markdown headings `### Topic` and lines `**MM:SS** · <faithful transcript>`."
        )
        payload = {"contents": [{"role": "user", "parts": [{"file_data": {"file_uri": clean_url}}, {"text": prompt}]}]}
        last_errs = []
        for model in ("gemini-2.5-flash", "gemini-3.1-flash-lite", "gemini-3-flash-preview", "gemini-flash-latest"):
            api_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            for attempt in range(2):
                req = urllib.request.Request(
                    api_url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json", "x-goog-api-key": gemini_api_key},
                    method="POST",
                )
                try:
                    with urllib.request.urlopen(req, timeout=120) as resp:
                        data = json.loads(resp.read().decode("utf-8"))
                    parts = ((data.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
                    txt = "\n".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
                    txt = re.sub(r"^```(?:markdown)?\s*\n", "", txt)
                    txt = re.sub(r"\n```\s*$", "", txt).strip()
                    if txt:
                        res = {"ok": True, "videoId": vid, "url": clean_url, "transcript": txt, "source": "gemini-api", "hasTranscript": False}
                        with self._lock:
                            self._cache[vid] = res
                        return res
                except urllib.error.HTTPError as exc:
                    last_errs.append(f"{model}: HTTP {exc.code}")
                    if exc.code in (429, 503) and attempt == 0:
                        time.sleep(2)
                        continue
                    break
                except Exception as exc:
                    last_errs.append(f"{model}: {exc}")
                    break
        raise RuntimeError(" | ".join(last_errs[-3:]) or "Gemini fallback extraction failed")
