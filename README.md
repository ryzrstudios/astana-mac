# Astana for Mac

A tiny wrapper that puts Talha's agent studio in its own Mac window, with its own icon in
Applications and Spotlight. It opens the live app — nothing is copied to the Mac, so the app in the
Dock is never out of date.

## Install (once the dmg exists)

1. Open `Astana.dmg`, drag **Astana** onto **Applications**.
2. First launch: right-click **Astana** → **Open** → **Open** again. (The build is not signed with
   an Apple Developer ID, so macOS asks once.)
3. Enter the PIN. Done.

## Build it

Built and published from this repo's GitHub Actions on `macos-latest` (the `macos-14` label no
longer schedules — jobs sit at "cancelled" with zero steps, which looks like a permissions problem
and is not). Every run attaches `Astana.dmg` to the release tagged `astana-mac`.

- **GitHub**: Actions → *Build Astana for Mac* → *Run workflow*.
- **A Mac**: `python3 make_dmg.py` — writes `build/Astana.app` and `build/Astana.dmg`.
- **Offline fallback**: `python3 build_app_linux.py` assembles the same bundle on Linux (plist,
  launcher, icns written by hand) and zips it — `build/Astana-mac.zip`, no macOS needed.

## What is in the bundle

`make_dmg.py` compiles a one-window AppleScript with `osacompile`, sets the bundle name,
identifier (`au.ryzrstudios.astana`) and version, slices `icon-1024.png` into every size Finder
wants with `sips` + `iconutil`, and wraps the result in a compressed disk image with an
`/Applications` symlink so it drags to install.

Set the address without editing code: `APP_URL=https://… python3 make_dmg.py`.

## Limits, stated plainly

- Not code-signed: first launch needs right-click → Open. A Developer ID ($99/yr) removes that step.
- The app is a window onto the live site, so it needs the network; it is not an offline copy.
- Auto-update is unnecessary by design — the site it opens is always current.
