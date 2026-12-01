# Click-to-run setup candidates (0.6.1)

## Linux artifact

No public binary release is approved yet; see [download release status](DOWNLOAD-RELEASE.md). For local testing, run `dist/release/Adreplacer-0.6.1-linux-x86_64-Setup`. On Linux you may need Properties → Permissions → Allow executing as a program after downloading. It includes its Python/Qt runtime: no terminal installation commands are required. This Linux x86-64 build is tested on the current Nobara system; other distributions need compatible system libraries. A desktop audio server and `pactl` remain host prerequisites for system audio muting. Browser mode does not need Tesseract.

The setup window has three steps:

1. **Install desktop app & prepare companions.** Installs only for the current user, adds application-menu and desktop launchers (including Adreplacer Test), and prepares private companion folders. Existing downloaded films in the selected folder are checksum-verified and registered automatically.
2. **Use existing downloads** or **Download 40 films**. Downloading is explicit and writes complete files to disk. Each expected size and SHA-256 must match before promotion. The player never starts an internet documentary stream.
3. Open the appropriate companion folder and approve installation in the browser. On Linux these copies connect automatically; no pairing-code copying is required. Then **Open Adreplacer desktop companion**.

If you already have the optional starter collection, select its folder to reuse the 40 complete files (3.73 GB). They must remain at that location unless re-imported. Source-page links provide attribution and sourcing; playback reads local files. The browser receives local bytes from `127.0.0.1`, not from the documentary website.

The installer itself contains **no documentaries**, private library state, account information, or pairing credentials. This preserves the requirement to keep films out of future GitHub uploads. Pairing seeds are generated only inside owner-only installed companion folders; do not share those personal folders. Generic source packages remain safe to share.

## Browser approval is still required

Chrome/Brave/Edge use the Chromium folder; Firefox uses the Firefox manifest. Chrome-family browsers need Load unpacked for this local development build. Firefox's temporary add-on lasts until browser restart. No browser security policy or extension-signing restriction is disabled.

A normal public one-click browser installation requires distribution through the relevant stores or a signed Firefox package. That requires a later signing/publication task; nothing is published now. [Chrome distribution guidance](https://developer.chrome.com/docs/extensions/how-to/distribute) and [Firefox signing requirements](https://support.mozilla.org/en-US/kb/add-on-signing-in-firefox).

## Windows

The same installer source is included. Build on Windows with `python scripts/build_installer.py` after installing development dependencies to produce a version/platform-named Setup `.exe` in `dist/release/`. The Windows installer and payload were built and passed self-extraction, disposable installation/upgrade and Qt launch checks on a GitHub Windows runner. Real Windows device/audio and owner-only permission acceptance remain unverified. Automatic pairing seeds are intentionally disabled on Windows until user-only ACL handling is validated; manual pairing remains available there.

## Existing app and upgrades

The installed app uses persistent per-user data (`~/.local/share/adreplacer` on Linux, `%LOCALAPPDATA%/Adreplacer` on Windows), never a temporary onefile extraction directory. Existing films, progress and pairing keys are preserved. Close the installed app before setup changes its library or files. Unknown pre-existing app/companion folders and symbolic-link destinations are rejected. Setup 0.6.1 copies the complete shared-library payload to a new version folder before selecting it. Previous versions remain available if a copy or promotion fails. Old and interrupted folders are retained for recovery; no automatic recursive cleanup is performed. Setup never recursively deletes a selected folder. The installed shared libraries can be replaced with compatible modified versions; see DOWNLOAD-RELEASE.md.

The earlier development service may still occupy the local bridge port. Close its desktop window before starting the installed copy. Setup checks this before launch; it does not silently kill another process. No service or launch-at-login is installed. Replacement is enabled when the desktop window opens; closing it restores audio and exits. Minimizing keeps replacement active.

Checksums for the executable are in `dist/release/SHA256SUMS`. Published original project code is PolyForm Noncommercial 1.0.0; bundled dependencies retain their licenses. The binary includes PyInstaller's normal dependency packaging; a public release still requires a dependency notice/license audit and platform signing decisions.

Installed handoff notes, architecture, manual testing instructions and contribution/security policies are available in the data directory’s `documentation/` folder and are bundled in the executable.
