# Adreplacer

[![Checks](https://github.com/monstercablecar/adreplacer/actions/workflows/checks.yml/badge.svg)](https://github.com/monstercablecar/adreplacer/actions/workflows/checks.yml)

Replace video-ad breaks with downloaded documentaries while keeping your place. A Python/Qt desktop library supplies local playback and audio control; a browser companion places the documentary over the active video player.

**Experimental prototype — not a production release.** Original source is available under [PolyForm Noncommercial 1.0.0](LICENSE): free for permitted noncommercial use, modification and sharing; commercial use is not granted. This is source-available software, not MIT or OSI-approved open source. Documentaries are never included in source or installers. YouTube automatic Skip is user-confirmed working in Brave with 0.6.0; other browser/service combinations still need validation; Windows runtime and most service/browser combinations still need manual validation.

## Features

- Browse, import, watch, and resume local videos.
- Edit a priority queue or shuffle upcoming videos.
- After every available film finishes, reset the whole library and loop again. Missing files do not block the cycle.
- Replace only the focused tab's detected video ad; pause the documentary and restore other audio when the break ends.
- Chrome, Brave, Edge, and Firefox companion packages. YouTube, Prime Video, HBO Max/Max, Hulu, Peacock, Paramount+, Tubi, and Plex free Movies & Shows adapters enabled by default.
- Desktop companion that runs while its window is open, normal desktop shortcut, and **Adreplacer Test** shortcut for opening all service entry pages in Brave.

No ad requests are blocked. There is no promise that sites cannot detect the overlay. [Site coverage and evidence](docs/SITE-SUPPORT.md) distinguish implemented adapters from live validation.

## Downloads and installation

**Downloadable installer candidates are being prepared; no public binary release is approved yet.** Source is available now. See [release status and remaining gates](docs/DOWNLOAD-RELEASE.md). Do not download an executable from an unrelated site.

Build a candidate with `python scripts/build_installer.py`, then run the platform’s `dist/release/Adreplacer-0.6.1-…-Setup` executable (`.exe` on Windows). Setup installs for the current user and prepares browser companion folders. Approve the companion in your browser. The Chromium build requires the broad `debugger` permission for automatic YouTube Skip; the browser may show its debugger warning during an attempt. Firefox retains its existing permissions and DOM fallback; unpublished Chromium packages use Load unpacked, and Firefox temporary add-ons last only until restart. Private windows require the browser's separate extension permission.

[Installation guide](docs/INSTALLER.md) · [Browser setup](docs/BROWSER-COMPANION.md) · [Build guide](docs/BUILDING.md)

The app never downloads on launch. Import your own lawful local videos, or explicitly download the optional 40-film ESA/Hubble astronomy-short catalog. Metadata links are attribution only; playback reads downloaded bytes. [Sourcing and credits](docs/SOURCING.md)

## Development

Python 3.11+ and Node 22+:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python scripts/build_companions.py
.venv/bin/python -m adreplacer.app
node tests/browser.test.cjs
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
.venv/bin/python scripts/package_source.py
```

Windows: use `.venv\Scripts\python` instead. Linux audio requires `pactl`; native PipeWire streams also need `pw-dump`. A working desktop audio session is required for Qt integration tests. The companion supports Wayland without screen capture. Use the main Pause/Enable ad replacement button to control browser detection. Legacy OCR is separate, experimental, needs Tesseract, and does not support Wayland.

## Manual testing

Double-click **Adreplacer Test** on the desktop to open public service pages in Brave. It does not sign in, change Shields, install companions, or start subscriptions. Open Adreplacer separately; replacement starts enabled. Closing the desktop companion stops replacement, restores audio, and exits. Minimizing keeps it active. A different browser can be selected with:

```sh
python -m adreplacer.test_launcher --browser firefox
```

Use [the manual test checklist](docs/MANUAL-TESTING.md). Test each browser separately, with its own companion installed. Other browsers opening pages successfully does not establish ad-replacement support.

## Limits and release status

- Chromium automatic Skip uses brief browser debugger input on the focused YouTube `/watch` tab. Firefox uses synthetic DOM events. Detecting Skip or sending input does not establish that YouTube accepted it. Canceling the debugger warning or a timed-out operation pauses browser input until Resume automatic Skip is clicked in companion settings.
- Services need visible, recognizable ad markers. Cross-origin iframe players, closed shadow DOM, and protected/native fullscreen can prevent replacement.
- Normal stop/failure restores recorded audio mute states and verifies the result; failed recovery keeps the window open for retry. Hard crashes/forced termination can leave sessions muted; recover through the system mixer. Crash-safe audio recovery remains a production gap.
- Pairing and library state stay in the personal data directory; never share installed companion folders.
- Windows installer build, self-extraction, disposable install/upgrade and Qt launch passed on a GitHub Windows runner. Real Windows audio/device and permission acceptance remain unverified.
- Source publication and binary publication have separate gates. Bundled dependencies retain their licenses; public binary distribution remains blocked on a complete native-dependency/license compliance review and signing decisions.

[Agent handoff](docs/AGENT-HANDOFF.md) · [Architecture](docs/ARCHITECTURE.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Release checklist](docs/RELEASE-CHECKLIST.md) · [Validation history](docs/VALIDATION.md) · [Existing software research](docs/RESEARCH.md)
