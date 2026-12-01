# Local preparation audit — 2026-11-29

Historical 0.5.1 audit record: this was a local test build, with MIT selected at the time. The user selected PolyForm Noncommercial 1.0.0 for the first public source snapshot; films and installed user data are excluded.

See the current README and AGENT-HANDOFF.md for publication/license status. Earlier statements below describe the audit at that time.

## Changes and engineering handoff

Added an Adreplacer Test desktop shortcut opening YouTube, Prime Video, HBO Max, Hulu, Peacock, Paramount+, Tubi and Plex free Movies & Shows. It opens public URLs in Brave (or the default browser when unavailable), without signing in or changing browser settings. The approved library interface is unchanged.

Added architecture, agent handoff, branch/contribution policy, security boundaries, manual acceptance, source manifest, release gates, issue/PR templates and least-privilege CI. Documentation is bundled in the executable and copied into the installation's documentation directory. Wheel resources now include both browser companions, catalog and notes; normal installed wheels use persistent user data rather than the package directory.

Two focused Astra reviews covered release/security boundaries and the new packaging/launcher paths. Findings drove the wheel resource fix, canonical build instructions, explicit reviewed source manifest, and clean resource staging. Native-dependency licensing is not yet fully resolved; public binary release remains blocked. Two automatic consultations have been used for this audit task. Configured specialist: gpt-6-astra/medium; host execution metadata unavailable.

## Validation record

- Full Python suite and JavaScript browser-logic suite run locally; final counts recorded in VALIDATION.md.
- Installed wheel tested outside the repository: catalog (40 entries), Chromium/Firefox resources, documentation and persistent data paths verified.
- Source export is deterministic and uses SOURCE_MANIFEST.txt. Unexpected source files, pairing/state filenames, detected credentials, symlinks and media are rejected; local runtime/media/build folders are excluded.
- Linux standalone installer rebuilt with companion assets, documentation and collected dependency notices. Bundled license inventory is not a complete compliance determination.
- Current local documentary collection is verified by expected byte sizes and SHA-256, not merely by filenames.

## Browser and platform evidence

Brave, Chrome, Edge and Firefox are installed locally. Computer-use access in this session exposes only the in-app browser; native installed browsers cannot be driven by the available UI tool. No claim of automated live testing across those four browsers is made. Browser unit tests use fixtures and mocked extension APIs.

Prior user evidence confirms Brave documentary replacement/audio and private-window operation. YouTube automatic Skip remains unconfirmed despite detection. Plex ad-marker inspection informed its adapter; Tubi and other services still require end-to-end manual acceptance. Windows tests/build/device validation have not run here. Prepared GitHub CI has not run on GitHub.

Use MANUAL-TESTING.md tomorrow. Reload the installed companion after an update, check the displayed version, and record the browser/service, ad-start/end, skip outcome, fullscreen, tab switching, resume and audio restoration. Do not send cookies, tokens or installed pairing folders.

## Remaining release gates

Live YouTube skipping; full browser/service matrix; Windows runtime and installer; crash-safe audio recovery; complete native-license/source/relinking review; future GitHub repository protections and remote CI. No automatic publication is configured.
