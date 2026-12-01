# Agent handoff

Read AGENTS.md first. The user authorized publishing the source to monstercablecar/adreplacer on November 30, 2026 and explicitly selected PolyForm Noncommercial 1.0.0. Publish a clean snapshot, retaining earlier MIT history locally. Documentary uploads, browser-store publication and public binaries are not authorized by this source publication. Check the remote for current publication/check status.

## Current status

- Version 0.6.0: authorized Chromium browser-level Skip input is implemented and final review findings are addressed; Firefox retains storage-only permission/DOM fallback. User confirmed live YouTube automatic Skip worked in the ongoing Brave test on November 30, 2026. See ARCHITECTURE.md for broad permission, validation, cancellation and residual races.
- Previous 0.5.4: YouTube end cards with a visible enabled Skip retain replacement and click retries; inactive desktop replies show a transient connection status. Audio restoration reads back mute states and retains failed recovery records; Linux identity uses stream generation/client rather than mutable display labels. The desktop retries a temporarily unavailable bridge port while open, avoiding a permanently disconnected restart. Live Skip and the historical audio failure remain unproven.
- Previous 0.5.3: the main monitoring control toggles browser ad replacement on Wayland and other desktops; legacy screen-region fields are disabled in browser mode. Desktop-window lifetime is preserved. Launch opens the companion and enables replacement; close restores audio and exits. Minimize remains active. No service or hidden tray mode. Legacy background flags/scripts open the visible window.
- Desktop library UI is approved by the user. Preserve its current queue/shuffle/import/resume/full-library-loop behavior.
- User confirmed documentary audio and YouTube replacement in Brave, including private mode.
- YouTube automatic Skip is now user-confirmed working with 0.6.0 browser input in Brave. Earlier DOM/synthetic attempts failed. Preserve this working baseline; this confirmation does not validate Firefox, other browsers/services, or every audio recovery case.
- Tubi is enabled with player-label detection; a live ad was not observed during inspection.
- Plex free VOD has an adapter based on an observed ad message just below the video and an observed transition to normal content. End-to-end replacement still requires user testing.
- All other services are conservative default-enabled adapters requiring live acceptance. See SITE-SUPPORT.md.
- Linux packaged execution has been exercised locally. Windows source/build recipes exist; Windows runtime remains unverified.

## Immediate next steps

1. Read the current audit report and manual checklist. Ask for the user's real browser/service results.
2. Preserve the user-confirmed working 0.6.0 Brave Skip path. Extend acceptance to repeated ads, cancellation/resume, fullscreen, other Chromium browsers, and audio restoration; record each result separately.
3. Test ad start/end, renderer loss, tab switching, fullscreen, queue transitions, and original audio restoration on each target browser.
4. Complete native-dependency license/source/relinking review and crash-safe audio recovery before calling the app production-ready.
5. Complete the authorized first source publication: verify remote CI, private vulnerability reporting and branch protections. Do not upload documentaries, installed pairing folders or public binaries.

## Evidence and consultation tracking

The historical skip task used its two automatic specialist consultations plus explicit user-approved extra review(s). Do not silently reset that budget by resuming the same bug. The GitHub-preparation audit is a distinct task with its own bounded audit review and final change review; consult the current chat for exact usage before spawning more specialists. Specialist configuration does not prove execution model metadata; report unavailable host metadata honestly.

## Research decisions

RESEARCH.md compares AdSwap, YouTube auto-skippers, SponsorBlock, and yourAd. No third-party extension code was copied. Manifest V3 and the local Qt/PipeWire architecture are current; dependency freshness alone is not a security or functional guarantee. BUILD-ENVIRONMENT.json is a local inventory, excluded from the publishable source export.

## 2026-11-30 continuation record

User explicitly authorized one extra Skip debugger consultation. It identified stale 0.4.2 page code and detector/fixture gaps; after reload the user confirmed 0.5.3 still failed Skip and lost replacement. The end-card correction does not prove accepted live clicks. Do not reset the exhausted continuing-Skip specialist budget.

The newly reported audio-close failure was treated as a separate defect, using its two consultations (debugger + focused reviewer); that audio budget is now exhausted too. User manually unmuted before inspection. Readback/stable-identity corrections and an isolated real audio-server check passed; inherited mute on browser-stream recreation and crash-safe recovery are still unresolved. No browser/native-input permission was added.

User subsequently confirmed loaded 0.5.4 still detects Skip but does not activate it; documentary now remains over the ad. The subsequent authorized Chromium input implementation is described in ARCHITECTURE.md and the approval record below. Do not keep adding unvalidated synthetic sequences or report this live bug solved.

The user approved two further Chromium-input consultations: security architecture and final review (both now used). Final review found failed detach → later external detach → Resume could leave the operation slot blocked; fixed by retiring only finished, unowned operations, with regression. Do not initiate another continuing-Skip consultation without approval. Configured specialists were gpt-6-astra/medium; actual execution metadata unavailable.

The GitHub repository starts with a clean PolyForm Noncommercial source snapshot. Earlier local development history (including earlier MIT notices and private commit email) must stay unpublished. Use the GitHub main history for future branches; never push archived local history. Repository protections and CI are separate from the agent-review procedures above.
