"""Desktop Accent Theme plugin for Hell'sGate (isolated python -I, stdlib-only)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

RGB = tuple[int, int, int]

_DEFAULT_ACCENT: RGB = (234, 98, 44)
_DARK_INK: RGB = (18, 12, 10)
_LIGHT_INK: RGB = (250, 247, 244)
_CHALK_TEXT: RGB = (239, 234, 228)

_GNOME_ACCENTS: dict[str, RGB] = {
    "blue": (53, 132, 228),
    "teal": (33, 144, 164),
    "green": (58, 148, 74),
    "yellow": (200, 136, 0),
    "orange": (237, 91, 0),
    "red": (230, 45, 66),
    "pink": (213, 97, 153),
    "purple": (145, 65, 172),
    "slate": (111, 131, 150),
}

_MACOS_ACCENTS: dict[str, tuple[RGB, str]] = {
    "-1": ((142, 142, 147), "Graphite"),
    "0": ((255, 69, 58), "Red"),
    "1": ((255, 159, 10), "Orange"),
    "2": ((255, 214, 10), "Yellow"),
    "3": ((48, 209, 88), "Green"),
    "4": ((10, 132, 255), "Blue"),
    "5": ((191, 90, 242), "Purple"),
    "6": ((255, 55, 95), "Pink"),
}


def _rgb_to_hex(rgb: RGB) -> str:
    r, g, b = (max(0, min(255, int(c))) for c in rgb)
    return f"#{r:02x}{g:02x}{b:02x}"


def _mix_rgb(a: RGB, b: RGB, weight_b: float) -> RGB:
    w = max(0.0, min(1.0, weight_b))
    return (
        round(a[0] * (1.0 - w) + b[0] * w),
        round(a[1] * (1.0 - w) + b[1] * w),
        round(a[2] * (1.0 - w) + b[2] * w),
    )


def _rel_luminance(rgb: RGB) -> float:
    def _lin(ch: int) -> float:
        c = max(0, min(255, ch)) / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def _contrast_ratio(a: RGB, b: RGB) -> float:
    la = _rel_luminance(a)
    lb = _rel_luminance(b)
    hi, lo = (la, lb) if la >= lb else (lb, la)
    return (hi + 0.05) / (lo + 0.05)


def _composite_over(fg: RGB, bg: RGB, alpha: float) -> RGB:
    return _mix_rgb(bg, fg, alpha)


def _clamp_max_lum(rgb: RGB, max_y: float) -> RGB:
    cur = rgb
    for _ in range(32):
        if _rel_luminance(cur) <= max_y:
            return cur
        cur = _mix_rgb(cur, (0, 0, 0), 0.12)
    return cur


def _lift_min_lum(rgb: RGB, min_y: float) -> RGB:
    cur = rgb
    for _ in range(32):
        if _rel_luminance(cur) >= min_y:
            return cur
        cur = _mix_rgb(cur, (255, 255, 255), 0.10)
    return cur


def _ensure_fg_contrast(fg: RGB, bgs: list[RGB], min_cr: float, toward: RGB = _LIGHT_INK) -> RGB:
    cur = fg
    for _ in range(36):
        if min(_contrast_ratio(cur, bg) for bg in bgs) >= min_cr:
            return cur
        cur = _mix_rgb(cur, toward, 0.10)
    return cur


def _parse_color_rgb(raw: str) -> RGB | None:
    s = (raw or "").strip().strip("'\";,").strip()
    if not s:
        return None
    m_hex = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})", s)
    if m_hex:
        h = m_hex.group(1)
        if len(h) == 3:
            return (int(h[0] * 2, 16), int(h[1] * 2, 16), int(h[2] * 2, 16))
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

    m_0x = re.fullmatch(r"0x([0-9a-fA-F]{6}|[0-9a-fA-F]{8})", s, re.IGNORECASE)
    if m_0x:
        h = m_0x.group(1)
        if len(h) == 8:
            return (int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16))
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

    m_hypr = re.fullmatch(r"rgba?\(\s*([0-9a-fA-F]{6})(?:[0-9a-fA-F]{2})?\s*\)", s, re.IGNORECASE)
    if m_hypr:
        h = m_hypr.group(1)
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

    m_fn = re.fullmatch(
        r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})(?:\s*,\s*[0-9.]+)?\s*\)",
        s,
        re.IGNORECASE,
    )
    if m_fn:
        r, g, b = int(m_fn.group(1)), int(m_fn.group(2)), int(m_fn.group(3))
        if 0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255:
            return (r, g, b)

    m_triple = re.fullmatch(r"(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})", s)
    if m_triple:
        r, g, b = int(m_triple.group(1)), int(m_triple.group(2)), int(m_triple.group(3))
        if 0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255:
            return (r, g, b)
    return None


def _parse_css_tokens(text: str) -> dict[str, RGB]:
    clean = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    raw_vars: dict[str, str] = {}
    for name, val in re.findall(r"@define-color\s+([A-Za-z0-9_-]+)\s+([^;]+);", clean):
        raw_vars[name.lower()] = val.strip()
    for name, val in re.findall(r"(--[A-Za-z0-9_-]+)\s*:\s*([^;}\n]+)", clean):
        raw_vars[name.lower()] = val.strip()

    resolved: dict[str, RGB] = {}
    for key, val in raw_vars.items():
        cur = val
        for _ in range(4):
            if cur.startswith("@"):
                cur = raw_vars.get(cur[1:].strip().lower(), "")
            elif cur.lower().startswith("var(") and cur.endswith(")"):
                inner = cur[4:-1].split(",", 1)[0].strip().lower()
                cur = raw_vars.get(inner, "")
            else:
                break
        rgb = _parse_color_rgb(cur)
        if rgb is not None:
            resolved[key] = rgb
    return resolved


def _first_token(tokens: dict[str, RGB], keys: tuple[str, ...]) -> RGB | None:
    for k in keys:
        val = tokens.get(k.lower())
        if val is not None:
            return val
    return None


def _extract_from_gtk_css(path: Path, label: str) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        tokens = _parse_css_tokens(path.read_text(encoding="utf-8", errors="ignore"))
    except OSError:
        return None
    accent = _first_token(
        tokens,
        ("--accent-bg-color", "--accent-color", "accent_bg_color", "accent_color", "theme_selected_bg_color"),
    )
    if accent is None:
        return None
    return {
        "source": label,
        "accent": accent,
        "bgDeep": _first_token(tokens, ("--secondary-sidebar-bg-color", "secondary_sidebar_bg_color")),
        "bg": _first_token(
            tokens,
            ("--window-bg-color", "--view-bg-color", "window_bg_color", "view_bg_color", "theme_bg_color", "theme_base_color"),
        ),
        "surface": _first_token(tokens, ("--card-bg-color", "--sidebar-bg-color", "card_bg_color", "sidebar_bg_color")),
        "surface2": _first_token(tokens, ("--headerbar-bg-color", "--popover-bg-color", "headerbar_bg_color", "popover_bg_color")),
        "surface3": _first_token(tokens, ("--dialog-bg-color", "--thumbnail-bg-color", "dialog_bg_color", "thumbnail_bg_color")),
        "text": _first_token(
            tokens,
            ("--window-fg-color", "--view-fg-color", "--card-fg-color", "window_fg_color", "view_fg_color", "theme_fg_color", "theme_text_color"),
        ),
        "accentFg": _first_token(tokens, ("--accent-fg-color", "accent_fg_color", "theme_selected_fg_color")),
        "border": _first_token(tokens, ("--headerbar-border-color", "headerbar_border_color", "borders")),
    }


def _extract_from_m3_mapping(raw: dict[str, Any], label: str) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    colors = raw.get("colors") if isinstance(raw.get("colors"), dict) else raw
    if not isinstance(colors, dict):
        return None

    def _pick(*keys: str) -> RGB | None:
        for k in keys:
            val = colors.get(k)
            if isinstance(val, dict) and isinstance(val.get("dark"), dict):
                val = val["dark"].get("color")
            elif isinstance(val, dict) and "hex" in val:
                val = val.get("hex")
            rgb = _parse_color_rgb(str(val or ""))
            if rgb is not None:
                return rgb
        return None

    accent = _pick("primary", "mPrimary", "accent", "color4", "color1")
    if accent is None:
        return None
    return {
        "source": label,
        "accent": accent,
        "accentFg": _pick("onPrimary", "mOnPrimary", "on_primary"),
        "bgDeep": _pick("surfaceContainerLowest", "surface_container_lowest"),
        "bg": _pick("background", "surface", "mSurface", "color0"),
        "surface": _pick("surfaceContainerLow", "surface_container_low"),
        "surface2": _pick("surfaceContainer", "surface_container"),
        "surface3": _pick("surfaceContainerHigh", "surface_container_high", "surfaceVariant", "mSurfaceVariant"),
        "text": _pick("onSurface", "mOnSurface", "on_surface", "foreground", "color7"),
        "border": _pick("outlineVariant", "outline_variant", "outline", "mOutline"),
    }


def _extract_from_m3_json(path: Path, label: str) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return _extract_from_m3_mapping(raw, label)


def _read_json_dict(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _extract_from_ryoku_shell(cfg: Path) -> dict[str, Any] | None:
    """Resolve Ryoku v2.0+ shell theme policy (signature or fixed themePalette) before wallpaper CSS/JSON."""
    ryoku_dir = cfg / "ryoku"
    shell = _read_json_dict(ryoku_dir / "shell.json")
    ryogami = _read_json_dict(ryoku_dir / "ryogami.json")
    if not shell and not ryogami:
        return None

    shell_theme = shell.get("theme") if isinstance(shell.get("theme"), dict) else {}
    ryogami_theme = ryogami.get("theme") if isinstance(ryogami.get("theme"), dict) else {}
    colours = str(shell_theme.get("colours") or "").strip().lower()
    policy = str(ryogami_theme.get("policy") or "").strip().lower()
    contrast = str(shell_theme.get("contrast") or "standard").strip().lower()
    theme_palette = shell.get("themePalette")

    if policy == "wallpaper" or (not policy and colours == "wallpaper" and not isinstance(theme_palette, dict)):
        return None

    if policy != "ryoku" and colours != "ryoku" and isinstance(theme_palette, dict) and theme_palette:
        hit = _extract_from_m3_mapping(theme_palette, "Ryoku Shell Fixed Scheme (~/.config/ryoku/shell.json)")
        if hit:
            return hit

    if policy == "ryoku" or (not policy and colours == "ryoku"):
        high = contrast == "high"
        return {
            "source": "Ryoku Lithic Signature (~/.config/ryoku/shell.json)",
            "accent": (206, 94, 50),
            "accentFg": (0, 0, 0),
            "bgDeep": (0, 0, 0),
            "bg": (0, 0, 0),
            "surface": (31, 29, 28) if high else (22, 21, 20),
            "surface2": (37, 35, 33) if high else (27, 25, 24),
            "surface3": (46, 44, 42) if high else (35, 33, 31),
            "text": (230, 220, 210) if high else (205, 196, 186),
            "text2": (205, 196, 186) if high else (176, 169, 160),
            "border": (87, 84, 80) if high else (70, 67, 63),
        }

    return None


def _extract_from_matugen_obsidian(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        tokens = _parse_css_tokens(path.read_text(encoding="utf-8", errors="ignore"))
    except OSError:
        return None
    accent = _first_token(
        tokens,
        ("--interactive-accent", "--text-accent", "--mat-primary-rgb", "--interactive-accent-rgb"),
    )
    if accent is None:
        return None
    return {
        "source": "Matugen Obsidian CSS (~/.config/matugen/generated/obsidian.css)",
        "accent": accent,
        "bgDeep": _first_token(tokens, ("--color-base-10",)),
        "bg": _first_token(tokens, ("--background-primary", "--background-primary-alt", "--color-base-00", "--mat-bg-rgb")),
        "surface": _first_token(tokens, ("--background-secondary", "--color-base-20")),
        "surface2": _first_token(tokens, ("--background-secondary-alt", "--color-base-25")),
        "surface3": _first_token(tokens, ("--color-base-30", "--color-base-35")),
        "text": _first_token(tokens, ("--text-normal", "--color-base-100", "--mat-on-surface-rgb")),
        "text2": _first_token(tokens, ("--text-muted", "--color-base-60")),
        "border": _first_token(tokens, ("--background-modifier-border", "--color-base-40")),
    }


def _collect_waybar_text(path: Path, *, seen: set[Path] | None = None, depth: int = 0) -> str:
    if depth > 2 or not path.is_file():
        return ""
    seen = seen if seen is not None else set()
    try:
        resolved = path.resolve()
    except OSError:
        return ""
    if resolved in seen:
        return ""
    seen.add(resolved)
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""
    chunks: list[str] = []
    for imp in re.findall(r"""@import\s+(?:url\()?["']([^"']+)["']\)?\s*;""", text):
        cand = (resolved.parent / imp.strip())
        chunks.append(_collect_waybar_text(cand, seen=seen, depth=depth + 1))
    chunks.append(text)
    return "\n".join(c for c in chunks if c)


def _extract_from_waybar_dir(waybar_dir: Path) -> dict[str, Any] | None:
    for fn in ("colors.css", "style.css"):
        fp = waybar_dir / fn
        combined = _collect_waybar_text(fp)
        if not combined:
            continue
        tokens = _parse_css_tokens(combined)
        accent = _first_token(
            tokens,
            ("--accent", "--accent-color", "--primary", "accent", "accent_color", "accent_bg_color", "primary", "theme_selected_bg_color", "color4", "color1"),
        )
        if accent is not None:
            return {
                "source": f"Waybar CSS (~/.config/waybar/{fn})",
                "accent": accent,
                "bg": _first_token(tokens, ("--bg", "--background", "background", "background_darker", "bg", "window_bg_color", "theme_bg_color", "color0")),
                "surface": _first_token(tokens, ("--surface", "surface", "surface0", "card_bg_color", "color8")),
                "text": _first_token(tokens, ("--text", "--foreground", "foreground", "fg", "text", "theme_fg_color", "color7", "color15")),
            }
    return None


def _extract_from_kdeglobals(path: Path, label: str) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    section = ""
    groups: dict[str, dict[str, RGB]] = {}
    for raw_ln in text.splitlines():
        ln = raw_ln.strip()
        if not ln or ln.startswith(("#", ";")):
            continue
        if ln.startswith("[") and ln.endswith("]"):
            section = ln[1:-1].strip()
            continue
        if "=" in ln and section:
            k, v = (p.strip() for p in ln.split("=", 1))
            rgb = _parse_color_rgb(v)
            if rgb is not None:
                groups.setdefault(section, {})[k] = rgb

    sel = groups.get("Colors:Selection", {})
    win = groups.get("Colors:Window", {})
    view = groups.get("Colors:View", {})
    accent = sel.get("BackgroundNormal") or view.get("ForegroundActive") or win.get("DecorationFocus")
    if accent is None:
        return None
    return {
        "source": label,
        "accent": accent,
        "bg": win.get("BackgroundNormal") or view.get("BackgroundNormal"),
        "surface": view.get("BackgroundAlternate") or win.get("BackgroundAlternate"),
        "text": win.get("ForegroundNormal") or view.get("ForegroundNormal"),
    }


def _extract_from_terminal_themes(cfg_dir: Path) -> dict[str, Any] | None:
    # Kitty & Ghostty simple key=val color palettes
    for rel, label in (
        ("kitty/current-theme.conf", "Kitty theme (~/.config/kitty/current-theme.conf)"),
        ("ghostty/ryoku-colors", "Ghostty palette (~/.config/ghostty/ryoku-colors)"),
    ):
        fp = cfg_dir / rel
        if not fp.is_file():
            continue
        try:
            text = fp.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        kv: dict[str, RGB] = {}
        for line in text.splitlines():
            clean = line.strip()
            if not clean or clean.startswith("#"):
                continue
            if rel.startswith("ghostty") and "=" in clean:
                parts = [p.strip() for p in clean.split("=", 1)]
                if parts[0] == "palette" and "=" in parts[1]:
                    idx, col = (x.strip() for x in parts[1].split("=", 1))
                    rgb = _parse_color_rgb(col)
                    if rgb is not None:
                        kv[f"color{idx}"] = rgb
                    continue
                rgb = _parse_color_rgb(parts[1])
                if rgb is not None:
                    kv[parts[0].lower()] = rgb
            else:
                cols = clean.split(None, 1)
                if len(cols) == 2:
                    rgb = _parse_color_rgb(cols[1])
                    if rgb is not None:
                        kv[cols[0].lower()] = rgb
        accent = _first_token(kv, ("selection_background", "cursor", "color4", "color10", "color2", "color1"))
        if accent is not None:
            return {
                "source": label,
                "accent": accent,
                "bg": _first_token(kv, ("background", "color0")),
                "text": _first_token(kv, ("foreground", "color7", "color15")),
            }
    return None


def _extract_from_hypr_conf(cfg_dir: Path, cache_dir: Path) -> dict[str, Any] | None:
    for fn in ("colors.conf", "palette.conf", "theme.conf"):
        fp = cfg_dir / "hypr" / fn
        if not fp.is_file():
            continue
        try:
            text = fp.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        raw_map: dict[str, str] = {}
        vars_map: dict[str, RGB] = {}
        for line in text.splitlines():
            stripped = re.sub(r"(?:^|\s)#(?![0-9a-fA-F]{3,8}\b).*$", "", line).strip()
            if "=" not in stripped:
                continue
            k, v = (part.strip() for part in stripped.split("=", 1))
            key = k.lstrip("$").lower()
            raw_map[key] = v
            first_part = v.split()[0] if v.split() else ""
            rgb = _parse_color_rgb(first_part) or _parse_color_rgb(v)
            if rgb is not None:
                vars_map[key] = rgb

        # Resolve chained `$var` references cleanly (e.g. `$accent = $primary`)
        for key, val in raw_map.items():
            if key in vars_map:
                continue
            cur = val.split()[0] if val.split() else val
            for _ in range(4):
                if cur.startswith("$"):
                    cur = raw_map.get(cur[1:].strip().lower(), "")
                else:
                    break
            rgb = _parse_color_rgb(cur)
            if rgb is not None:
                vars_map[key] = rgb

        accent = _first_token(vars_map, ("accent", "primary", "accent_color", "col.active_border", "color4", "color1"))
        if accent is not None:
            return {
                "source": f"Hyprland config (~/.config/hypr/{fn})",
                "accent": accent,
                "bg": _first_token(vars_map, ("background", "bg", "surface_dim", "color0")),
                "surface": _first_token(vars_map, ("surface", "surface_container", "color8")),
                "text": _first_token(vars_map, ("foreground", "on_surface", "text", "color7")),
            }

    lua_fp = cache_dir / "ryoku" / "hypr-colors.lua"
    if lua_fp.is_file():
        try:
            lua_txt = lua_fp.read_text(encoding="utf-8", errors="ignore")
            m = re.search(r"""active\s*=\s*["'](#[0-9a-fA-F]{6})["']""", lua_txt)
            if m:
                rgb = _parse_color_rgb(m.group(1))
                if rgb is not None:
                    return {"source": "Hyprland border palette (~/.cache/ryoku/hypr-colors.lua)", "accent": rgb}
        except OSError:
            pass
    return None


def _extract_from_pywal(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    colors = data.get("colors") if isinstance(data.get("colors"), dict) else {}
    special = data.get("special") if isinstance(data.get("special"), dict) else {}

    accent: RGB | None = None
    fallback_acc: RGB | None = None
    for key in ("color4", "color1", "color6", "color2", "color5", "color3", "color12", "color9"):
        rgb = _parse_color_rgb(str(colors.get(key) or ""))
        if rgb is None:
            continue
        if fallback_acc is None:
            fallback_acc = rgb
        if max(rgb) - min(rgb) >= 28:
            accent = rgb
            break
    accent = accent or fallback_acc
    if accent is None:
        return None
    return {
        "source": "Pywal palette (~/.cache/wal/colors.json)",
        "accent": accent,
        "bg": _parse_color_rgb(str(special.get("background") or "")),
        "text": _parse_color_rgb(str(special.get("foreground") or "")),
    }


def _extract_from_gsettings() -> dict[str, Any] | None:
    gs = shutil.which("gsettings")
    if not gs:
        return None
    try:
        proc = subprocess.run(
            [gs, "get", "org.gnome.desktop.interface", "accent-color"],
            capture_output=True,
            text=True,
            timeout=1.5,
            check=False,
        )
        if proc.returncode != 0:
            return None
        key = proc.stdout.strip().strip("'\"").lower()
        rgb = _GNOME_ACCENTS.get(key)
        if rgb is None:
            return None
        return {"source": f"GNOME gsettings ({key})", "accent": rgb}
    except Exception:
        return None


def _extract_from_macos() -> dict[str, Any] | None:
    defaults_bin = shutil.which("defaults")
    if not defaults_bin:
        return None
    try:
        proc = subprocess.run(
            [defaults_bin, "read", "-g", "AppleAccentColor"],
            capture_output=True,
            text=True,
            timeout=1.5,
            check=False,
        )
        if proc.returncode == 0:
            key = proc.stdout.strip()
            hit = _MACOS_ACCENTS.get(key)
            if hit:
                rgb, label = hit
                return {"source": f"macOS AppleAccentColor ({label})", "accent": rgb}
        # Default macOS "Multicolor" / Blue omits AppleAccentColor; verify defaults DB works via Aqua/Highlight check.
        hl = subprocess.run(
            [defaults_bin, "read", "-g", "AppleHighlightColor"],
            capture_output=True,
            text=True,
            timeout=1.5,
            check=False,
        )
        if hl.returncode == 0 and hl.stdout.strip():
            parts = hl.stdout.strip().split()
            if len(parts) >= 3:
                try:
                    rgb = (round(float(parts[0]) * 255), round(float(parts[1]) * 255), round(float(parts[2]) * 255))
                    return {"source": "macOS AppleHighlightColor", "accent": rgb}
                except ValueError:
                    pass
        return {"source": "macOS System Accent (Default Blue)", "accent": _MACOS_ACCENTS["4"][0]}
    except Exception:
        return None


def _extract_from_windows() -> dict[str, Any] | None:
    if sys.platform != "win32":
        return None
    try:
        import winreg

        for subkey, names in (
            (r"Software\Microsoft\Windows\DWM", (("AccentColor", True), ("ColorizationColor", False))),
            (r"Software\Microsoft\Windows\CurrentVersion\Explorer\Accent", (("AccentColorMenu", True),)),
        ):
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey) as key:
                    for val_name, is_abgr in names:
                        try:
                            raw, _ = winreg.QueryValueEx(key, val_name)
                            if isinstance(raw, int):
                                if is_abgr:
                                    rgb = (raw & 0xFF, (raw >> 8) & 0xFF, (raw >> 16) & 0xFF)
                                else:
                                    rgb = ((raw >> 16) & 0xFF, (raw >> 8) & 0xFF, raw & 0xFF)
                                return {"source": f"Windows DWM ({val_name})", "accent": rgb}
                        except OSError:
                            continue
            except OSError:
                continue
    except Exception:
        return None
    return None


def _detect_linux_palette(cfg: Path, cache: Path) -> dict[str, Any] | None:
    ryoku_shell = _extract_from_ryoku_shell(cfg)
    if ryoku_shell:
        return ryoku_shell

    gtk4_path = cfg / "gtk-4.0" / "gtk.css"
    m3_ryoku_path = cache / "ryoku" / "colors.json"
    m3_matugen_path = cfg / "matugen" / "colors.json"

    gtk4 = _extract_from_gtk_css(gtk4_path, "GTK 4 CSS (~/.config/gtk-4.0/gtk.css)")
    m3_path = m3_ryoku_path if m3_ryoku_path.is_file() else m3_matugen_path
    m3_label = (
        "Ryoku Material 3 JSON (~/.cache/ryoku/colors.json)"
        if m3_path == m3_ryoku_path
        else "Matugen JSON (~/.config/matugen/colors.json)"
    )
    m3 = _extract_from_m3_json(m3_path, m3_label)

    # Prefer Material 3 JSON over GTK 4 CSS only if GTK 4 CSS is missing or demonstrably older (e.g. "Theme apps" off).
    if gtk4 and m3:
        try:
            if m3_path.stat().st_mtime > gtk4_path.stat().st_mtime + 2.0:
                return m3
        except OSError:
            pass
        return gtk4
    if gtk4:
        return gtk4
    if m3:
        return m3

    extractors = (
        lambda: _extract_from_matugen_obsidian(cfg / "matugen" / "generated" / "obsidian.css"),
        lambda: _extract_from_gtk_css(cfg / "gtk-3.0" / "gtk.css", "GTK 3 CSS (~/.config/gtk-3.0/gtk.css)"),
        lambda: _extract_from_waybar_dir(cfg / "waybar"),
        lambda: _extract_from_kdeglobals(cfg / "kdeglobals", "KDE Plasma (~/.config/kdeglobals)"),
        lambda: _extract_from_kdeglobals(cache / "ryoku" / "kdeglobals-colors.conf", "Ryoku KDE colors (~/.cache/ryoku/kdeglobals-colors.conf)"),
        lambda: _extract_from_hypr_conf(cfg, cache),
        lambda: _extract_from_terminal_themes(cfg),
        lambda: _extract_from_pywal(cache / "wal" / "colors.json"),
        _extract_from_gsettings,
    )
    for fn in extractors:
        hit = fn()
        if hit:
            return hit
    return None


def detect_desktop_raw() -> dict[str, Any]:
    target_platform = (os.environ.get("HELLGATE_TARGET_PLATFORM") or sys.platform).strip().lower()
    if target_platform == "darwin":
        hit = _extract_from_macos()
        if hit:
            return {**hit, "detected": True}
    elif target_platform == "win32":
        hit = _extract_from_windows()
        if hit:
            return {**hit, "detected": True}
    else:
        home = Path.home()
        cfg = Path(os.environ.get("XDG_CONFIG_HOME") or (home / ".config"))
        cache = Path(os.environ.get("XDG_CACHE_HOME") or (home / ".cache"))
        hit = _detect_linux_palette(cfg, cache)
        if hit:
            return {**hit, "detected": True}

    return {
        "source": "Default Basalt & Ember (no desktop theme file detected)",
        "accent": _DEFAULT_ACCENT,
        "detected": False,
    }


def build_accessible_theme() -> dict[str, Any]:
    raw = detect_desktop_raw()
    accent: RGB = _lift_min_lum(raw["accent"], 0.11)

    cr_dark = _contrast_ratio(accent, _DARK_INK)
    cr_light = _contrast_ratio(_LIGHT_INK, accent)
    extracted_fg = raw.get("accentFg")
    if extracted_fg is not None and _contrast_ratio(accent, extracted_fg) >= 4.5:
        accent_ink = extracted_fg
    elif cr_dark >= 4.5 and cr_dark >= cr_light:
        accent_ink = _DARK_INK
    elif cr_light >= 4.5:
        accent_ink = _LIGHT_INK
    elif cr_dark >= cr_light:
        accent = _lift_min_lum(accent, 0.21)
        accent_ink = _DARK_INK
    else:
        accent = _clamp_max_lum(accent, 0.17)
        accent_ink = _LIGHT_INK

    raw_bg: RGB | None = raw.get("bg")
    if raw_bg is not None and _rel_luminance(raw_bg) <= 0.08:
        bg = _clamp_max_lum(raw_bg, 0.04)
        bg_deep = _clamp_max_lum(raw.get("bgDeep") or _mix_rgb(bg, (0, 0, 0), 0.35), min(0.025, max(0.004, _rel_luminance(bg) * 0.72)))
        surface = _clamp_max_lum(raw.get("surface") or _mix_rgb(bg, (255, 255, 255), 0.045), 0.055)
        surface_2 = _clamp_max_lum(raw.get("surface2") or _mix_rgb(surface, (255, 255, 255), 0.045), 0.07)
        surface_3 = _clamp_max_lum(raw.get("surface3") or _mix_rgb(surface_2, (255, 255, 255), 0.045), 0.08)
    else:
        bg_deep = _mix_rgb((12, 11, 11), accent, 0.03)
        bg = _mix_rgb((18, 16, 16), accent, 0.045)
        surface = _mix_rgb((25, 23, 22), accent, 0.055)
        surface_2 = _mix_rgb((35, 32, 30), accent, 0.065)
        surface_3 = _mix_rgb((42, 38, 35), accent, 0.075)

    raw_text: RGB | None = raw.get("text")
    base_text = raw_text if (raw_text is not None and _rel_luminance(raw_text) >= 0.45) else _CHALK_TEXT
    text = _ensure_fg_contrast(base_text, [bg, surface, surface_3], 7.0)
    base_text2 = raw.get("text2") or _mix_rgb(text, surface_2, 0.25)
    text_2 = _ensure_fg_contrast(base_text2, [surface_3, (42, 38, 35)], 5.4, toward=text)
    if _rel_luminance(text_2) >= _rel_luminance(text):
        text_2 = _mix_rgb(text, surface_2, 0.24)

    # Guarantee monotonic text hierarchy: lum(text) > lum(text_2) > lum(muted) while keeping >= 4.55:1 AA contrast.
    muted = _ensure_fg_contrast(_mix_rgb(text_2, surface_2, 0.30), [surface_3, (42, 38, 35)], 4.55, toward=text_2)
    if _rel_luminance(muted) >= _rel_luminance(text_2):
        muted = _mix_rgb(text_2, surface_2, 0.16)
        muted = _ensure_fg_contrast(muted, [surface_3, (42, 38, 35)], 4.5, toward=text_2)

    border_tint = _mix_rgb(text, raw.get("border") or accent, 0.22)
    accent_soft_full = _composite_over(accent, surface_2, 0.14)
    accent_soft_base = _composite_over(accent, (35, 32, 30), 0.14)
    accent_text = _ensure_fg_contrast(
        accent,
        [surface_3, (42, 38, 35), accent_soft_full, accent_soft_base],
        4.9,
        toward=_LIGHT_INK,
    )

    tokens_accent = {
        "--accent": _rgb_to_hex(accent),
        "--accent-ink": _rgb_to_hex(accent_ink),
        "--accent-text": _rgb_to_hex(accent_text),
        "--accent-soft": f"rgba({accent[0]}, {accent[1]}, {accent[2]}, 0.14)",
        "--border-accent": f"rgba({accent[0]}, {accent[1]}, {accent[2]}, 0.36)",
    }
    tokens_full = {
        **tokens_accent,
        "--bg-deep": _rgb_to_hex(bg_deep),
        "--bg": _rgb_to_hex(bg),
        "--surface": _rgb_to_hex(surface),
        "--surface-2": _rgb_to_hex(surface_2),
        "--surface-3": _rgb_to_hex(surface_3),
        "--border": f"rgba({border_tint[0]}, {border_tint[1]}, {border_tint[2]}, 0.11)",
        "--border-strong": f"rgba({border_tint[0]}, {border_tint[1]}, {border_tint[2]}, 0.20)",
        "--text": _rgb_to_hex(text),
        "--text-2": _rgb_to_hex(text_2),
        "--muted": _rgb_to_hex(muted),
    }

    contrast_ratio = round(_contrast_ratio(text, surface), 1)
    return {
        "name": "Desktop Accent Theme",
        "source": raw["source"],
        "detected": bool(raw.get("detected")),
        "scheme": "dark",
        "contrastRatio": contrast_ratio,
        "tokensFull": tokens_full,
        "tokensAccent": tokens_accent,
    }


def handle(request: dict[str, Any]) -> dict[str, Any]:
    action = request.get("action") or "health"
    if action == "health":
        return {
            "ok": True,
            "pluginId": os.environ.get("HELLGATE_PLUGIN_ID", "desktop-accent-theme"),
            "version": "0.2.0",
        }

    if action == "theme":
        thm = build_accessible_theme()
        return {"ok": True, "theme": thm}

    if action == "widget":
        ctx = request.get("context") or {}
        thm = build_accessible_theme()
        tf = thm["tokensFull"]
        mode = str(ctx.get("themeMode") or "full")
        src = thm["source"]
        return {
            "ok": True,
            "widget": {
                "title": "Desktop Accent Theme (v0.2.0)",
                "subtitle": f"Source: {src}"[:180],
                "badge": tf["--accent"],
                "stats": [
                    {"label": "Accent", "value": tf["--accent"]},
                    {"label": "Surface", "value": tf["--surface"]},
                    {"label": "Contrast", "value": f"{thm['contrastRatio']}:1"},
                    {"label": "Mode", "value": mode},
                ],
                "items": [
                    {
                        "title": "Active palette tokens (monotonic WCAG contrast)",
                        "detail": f"Accent {tf['--accent']} · Text {tf['--text']} · Text2 {tf['--text-2']} · Muted {tf['--muted']}",
                        "command": f"accent={tf['--accent']} bg={tf['--bg']} surface={tf['--surface']} text={tf['--text']} border={tf['--border']}",
                    },
                    {
                        "title": "Switch full surfaces vs accent-only or force resync",
                        "detail": "Toggle via Plugins & Store, or POST /api/plugins/theme-mode and /api/plugins/theme-refresh.",
                        "command": "curl -s -X POST http://127.0.0.1:8765/api/plugins/theme-refresh -H 'Content-Type: application/json' -d '{}'",
                    },
                ],
            },
        }

    if action == "commands":
        return {"ok": True, "commands": []}

    return {"ok": False, "error": f"Unknown action: {action}"}


if __name__ == "__main__":
    payload = json.loads(sys.stdin.read() or "{}")
    print(json.dumps(handle(payload)))
