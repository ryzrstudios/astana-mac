#!/usr/bin/env python3
"""Build TNM OS.app on Linux — a real Mac app bundle, zipped for drag-to-Applications.

Why this exists: a .dmg needs macOS (hdiutil) and GitHub's macOS runners are unavailable to this
account, so the bundle is assembled here instead. A .app is just a directory, so it can be built
anywhere as long as the pieces are right; the zip keeps permissions and symlinks.

    python3 build_app_linux.py                 # -> build/TNM OS.app and build/TNM-OS-mac.zip

Structure produced:

    TNM OS.app/Contents/Info.plist           name, id, version, icon
    TNM OS.app/Contents/PkgInfo              APPL????
    TNM OS.app/Contents/Resources/applet.icns
    TNM OS.app/Contents/MacOS/TNMOS         the launcher (chmod 755)

The launcher opens the app in Chrome's "app mode" when Chrome is present (own window, no tabs),
otherwise Safari; if neither, the default browser.
"""
from __future__ import annotations

import io
import os
import plistlib
import shutil
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
APP = BUILD / "TNM OS.app"
ZIP = BUILD / "TNM-OS-mac.zip"
APP_URL = os.environ.get("APP_URL", "https://shifu.ryzrstudios.au/")
VERSION = os.environ.get("VERSION", "1.0.0")

LAUNCHER = f"""#!/bin/bash
# TNM OS — opens the studio in its own window. Nothing is stored locally: the app in the Dock is
# always the live one, so there is no updater to go stale.
URL="{APP_URL}"
CHROME="/Applications/Google Chrome.app"
EDGE="/Applications/Microsoft Edge.app"
BRAVE="/Applications/Brave Browser.app"

if [ -d "$CHROME" ]; then
  open -na "$CHROME" --args --app="$URL" --window-size=1200,860
elif [ -d "$EDGE" ]; then
  open -na "$EDGE" --args --app="$URL"
elif [ -d "$BRAVE" ]; then
  open -na "$BRAVE" --args --app="$URL"
else
  open "$URL"
fi
"""

# ICNS is a simple container: magic 'icns', total length, then typed chunks holding PNG data.
# Types below are the PNG-capable ones macOS reads for a modern Dock icon.
ICNS_TYPES = {
    "ic07": 128, "ic08": 256, "ic09": 512, "ic10": 1024,
    "ic11": 32, "ic12": 64, "ic13": 256, "ic14": 512,
}


def png_bytes(src: Path, size: int) -> bytes:
    out = BUILD / f"_i{size}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src),
                    "-vf", f"scale={size}:{size}:flags=lanczos", str(out)], check=True)
    data = out.read_bytes()
    out.unlink()
    return data


def make_icns(src: Path, dest: Path) -> None:
    chunks = []
    for typ, size in ICNS_TYPES.items():
        data = png_bytes(src, size)
        # 32 and 64 are the @2x variants: 32 -> 16@2x, 64 -> 32@2x on retina
        chunks.append(typ.encode("ascii") + struct.pack(">I", len(data) + 8) + data)
    body = b"".join(chunks)
    dest.write_bytes(b"icns" + struct.pack(">I", len(body) + 8) + body)


def main() -> int:
    icon = HERE / "icon-1024.png"
    if not icon.exists():
        print("missing icon-1024.png", file=sys.stderr)
        return 2
    if BUILD.exists():
        shutil.rmtree(BUILD)
    (APP / "Contents" / "MacOS").mkdir(parents=True)
    (APP / "Contents" / "Resources").mkdir(parents=True)

    info = {
        "CFBundleName": "TNM OS",
        "CFBundleDisplayName": "TNM OS",
        "CFBundleExecutable": "TNMOS",
        "CFBundleIdentifier": "au.ryzrstudios.astana",
        "CFBundleIconFile": "applet.icns",
        "CFBundlePackageType": "APPL",
        "CFBundleSignature": "????",
        "CFBundleShortVersionString": VERSION,
        "CFBundleVersion": VERSION,
        "LSMinimumSystemVersion": "11.0",
        "NSHighResolutionCapable": True,
        "NSHumanReadableCopyright": "Ryzr Studios",
        "LSUIElement": False,
    }
    with (APP / "Contents" / "Info.plist").open("wb") as fh:
        plistlib.dump(info, fh, fmt=plistlib.FMT_XML)
    (APP / "Contents" / "PkgInfo").write_text("APPL????")

    exe = APP / "Contents" / "MacOS" / "TNMOS"
    exe.write_text(LAUNCHER)
    exe.chmod(0o755)

    make_icns(icon, APP / "Contents" / "Resources" / "applet.icns")

    # Zip with permissions preserved; __MACOSX droppings avoided by writing entries by hand.
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in sorted(APP.rglob("*")):
            rel = path.relative_to(BUILD)
            zi = zipfile.ZipInfo(str(rel))
            zi.create_system = 3                      # unix — keeps the exec bit
            mode = 0o755 if path.is_dir() or os.access(path, os.X_OK) else 0o644
            if path.is_dir():
                zi.external_attr = ((0o40755 << 16) | 0x10)
                zf.writestr(zi, b"")
            else:
                zi.external_attr = mode << 16
                zf.writestr(zi, path.read_bytes())
        zi = zipfile.ZipInfo("Read me.txt")
        zi.create_system = 3
        zi.external_attr = 0o644 << 16
        zf.writestr(zi, (
            "TNM OS — Talha's second brain\n\n"
            "1. Unzip, then drag TNM OS into Applications.\n"
            "2. First launch: right-click TNM OS -> Open -> Open again. "
            "(Not signed with an Apple Developer ID, so macOS asks once.)\n"
            "3. Enter your PIN.\n\n"
            f"It opens {APP_URL} — the same studio, in its own window.\n"
            "There is no updater: the site it opens is always current.\n"
        ))
    print(f"app: {APP}\nzip: {ZIP} ({ZIP.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
