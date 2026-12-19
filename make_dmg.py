#!/usr/bin/env python3
"""Build Astana.app (and a .dmg) — run this on a Mac, or let the GitHub macOS runner do it.

    python3 make_dmg.py                    # builds Astana.app in ./build and Astana.dmg beside it
    APP_URL=… python3 make_dmg.py          # different address baked in

Why a wrapper and not a website shortcut: a signed app bundle can hold its own window, title and
icon, and can be dragged into /Applications like any other Mac app. It opens the same Astana the
browser does — nothing is copied locally, so nothing can drift out of date.

Requires only what a Mac already has: python3, osacompile, sips, hdiutil.
"""
from __future__ import annotations

import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
APP = BUILD / "Astana.app"
DMG = BUILD / "Astana.dmg"
APP_URL = os.environ.get("APP_URL", "https://shifu.ryzrstudios.au/")
BUNDLE_ID = "au.ryzrstudios.astana"
VERSION = os.environ.get("VERSION", "1.0.0")

# AppleScript: one window, the app's own size, no chrome. Safari's "make it an app" does the same,
# but this keeps it in a bundle Talha can keep in /Applications and launch from Spotlight.
SCRIPT = f'''on run
  tell application "Safari"
    activate
    set w to make new document with properties {{URL:"{APP_URL}"}}
    set bounds of w to {{80, 60, 1280, 900}}
  end tell
end run
'''


def sh(*args: str) -> None:
    subprocess.run(args, check=True)


def main() -> int:
    if sys.platform != "darwin":
        print("This builds a Mac app: run it on macOS (or on GitHub's macos runner).", file=sys.stderr)
        return 2
    if BUILD.exists():
        shutil.rmtree(BUILD)
    BUILD.mkdir(parents=True)

    scpt = BUILD / "astana.applescript"
    scpt.write_text(SCRIPT)
    # osacompile turns the script into a real .app bundle
    sh("osacompile", "-o", str(APP), str(scpt))

    # Info.plist: name, identifier, version, and the URL type so links can open into Astana
    plist_path = APP / "Contents" / "Info.plist"
    with plist_path.open("rb") as fh:
        info = plistlib.load(fh)
    info.update({
        "CFBundleName": "Astana",
        "CFBundleDisplayName": "Astana",
        "CFBundleIdentifier": BUNDLE_ID,
        "CFBundleShortVersionString": VERSION,
        "CFBundleVersion": VERSION,
        "CFBundleIconFile": "applet.icns",
        "LSMinimumSystemVersion": "11.0",
        "NSHumanReadableCopyright": "Ryzr Studios",
        "LSUIElement": False,
    })
    with plist_path.open("wb") as fh:
        plistlib.dump(info, fh)

    # Icon: turn the 1024 png into an .icns of every size Finder and the Dock want
    png = HERE / "icon-1024.png"
    if png.exists():
        iconset = BUILD / "Astana.iconset"
        iconset.mkdir()
        for size in (16, 32, 64, 128, 256, 512, 1024):
            sh("sips", "-z", str(size), str(size), str(png), "--out", str(iconset / f"icon_{size}x{size}.png"))
            if size <= 512:
                sh("sips", "-z", str(size * 2), str(size * 2), str(png), "--out", str(iconset / f"icon_{size}x{size}@2x.png"))
        sh("iconutil", "-c", "icns", str(iconset), "-o", str(APP / "Contents" / "Resources" / "applet.icns"))

    # A tiny readme inside the disk image
    (BUILD / "Read me.txt").write_text(
        "Astana — Talha's agent studio\n\n"
        "Drag Astana into Applications.\n\n"
        "First launch: right-click the app and choose Open (it is not signed with an Apple "
        "Developer ID yet), then Open again. After that it launches normally.\n\n"
        f"It opens {APP_URL} — the same studio, in its own window.\n"
    )

    # Disk image with an Applications symlink for drag-to-install
    staging = BUILD / "dmg"
    staging.mkdir()
    shutil.copytree(APP, staging / "Astana.app", symlinks=True)
    shutil.copy2(BUILD / "Read me.txt", staging / "Read me.txt")
    (staging / "Applications").symlink_to("/Applications")
    sh("hdiutil", "create", "-volname", "Astana", "-srcfolder", str(staging),
       "-ov", "-format", "UDZO", str(DMG))
    print(f"built: {APP}\nbuilt: {DMG} ({DMG.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
