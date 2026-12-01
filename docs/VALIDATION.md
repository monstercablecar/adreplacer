# Validation — November 25, 2026

- Eleven tests passed: ad onset/end debounce, timeout, invalid capture, skip-label confidence/spacing, rotation/resume/missing files, mute-state preservation, new sessions, restoration retry, slow-backend serialization, saving failure during emergency stop, and detection during pending restoration.
- Native Qt application startup smoke passed with the offscreen rendering backend and local audio-service access.
- A real downloaded Hubblecast film decoded successfully. Playback resumed at 12,000 ms and advanced to 15,200 ms; detected duration was 469,080 ms, with no player error. Output was muted during the test.
- Desktop layout and attribution area were rendered and inspected. Offscreen screenshots do not establish real-screen video rendering.
- Two focused Astra reviewer consultations were completed. Findings were corrected; the final consecutive-ad finding has a regression test. Specialist configuration was GPT-6 Astra / medium; independent execution model metadata was not exposed.
- Live ad detection/clicking and real system-wide mute changes were not exercised against the user's active applications. Automated tests use fake audio backends. Windows and Linux X11 hardware validation remain outstanding.
- The current host reports Wayland. Automatic mode intentionally refuses to run there, rather than claiming screen/input access it does not have.
- No GitHub publication or Git commits were performed.

- All 40 catalog films downloaded locally (3.73 GB), with SHA-256 receipts. ffprobe successfully read every media container; combined duration is approximately 276 minutes. The local library is pre-populated.

## Browser overlay feature — November 25, 2026

- 18 Python tests passed, including authenticated loopback routes, host/origin restrictions, range handling, lease expiry/revocation, renderer readiness and delayed audio completion.
- 7 JavaScript regression tests passed: sender restrictions, capability isolation, release, film readiness, rejected playback, iframe recreation, and back/forward-cache restoration.
- Shared Chromium/Firefox files and manifest permissions verified. Neither package requests ad-blocking permissions.
- Architectural and implementation reviews used the configured native Astra reviewer; findings were corrected with regression tests. Execution model metadata remained unavailable.
- The desktop service was started for the current Linux login session and verified active/running. Its authenticated bridge rejected invalid credentials without triggering playback. No login autostart was installed.
- Chrome/Brave/Edge and Firefox packages are built but not installed into the user's browsers. Current browser tools expose only the in-app browser. Actual YouTube ad replacement, fullscreen behavior and browser-specific media policies remain to be verified after installation/pairing.

## Installer and multisite feature — November 26, 2026

- All 40 existing documentary files matched saved SHA-256 hashes: 3.73 GB of complete local media. Catalog now pins sizes/hashes for future explicit downloads.
- 25 Python tests and 12 JavaScript tests passed, including interrupted-install recovery, ownership/symlink restrictions, clean release staging, browser manifests, automatic pairing retry, exact host allowlists, subscription opt-in and detector false positives.
- Standalone Linux setup executable built successfully (~96 MiB). Inspected its archive: correct Chromium/Firefox manifests, no pairing secrets, private state or video files.
- Setup UI rendered and visually inspected. Packaged setup smoke test passed. A temporary installed copy registered all 40 local films and its standalone application smoke test passed.
- Configured Astra architectural and implementation reviews completed; identified manifest-shadowing and interrupted-install issues were fixed and regression-tested. Independent execution-model metadata unavailable.
- No Windows executable was built. No browser store submission, signing, GitHub upload, silent extension installation, or login-autostart change occurred. Subscription-service adapters remain opt-in and fixture-tested, not live validated.

## Prime Video and installation — November 26, 2026

- Added opt-in Prime Video detection for primevideo.com and www.primevideo.com, plus www.amazon.com/gp/video/ only. Shopping paths and lookalike hosts are rejected.
- Focused configured Astra review identified an origin-only Chromium web-accessible-resource manifest requirement; corrected with a generated-manifest regression test.
- 26 Python tests and 13 JavaScript tests passed. Version 0.3.1 rebuilt.
- Installed into ~/.local/share/adreplacer with an application-menu launcher. Gracefully stopped the development instance, preserved pairing/library/progress, registered all 40 checksum-verified local films, and launched the installed executable via a user service. Verified active/running and authenticated bridge response without playback.
- Prepared private Chromium and Firefox companions include Prime. Browser approval/loading remains user-mediated; Prime live subscription playback remains unvalidated.

### Default service behavior correction — November 26, 2026

At the user's request, 0.3.2 enables all allowlisted services by default, including Prime. Explicit per-site false settings remain respected. 26 Python and 14 JavaScript checks pass; focused reviewer follow-up found no remaining scope defects. The installed executable and private companion folders were upgraded, preserving library/progress/pairing, and the background service restarted successfully. Browser companion approval is still required; live service validation remains pending.

### Queue, global loop, desktop shortcut — November 26, 2026

Version 0.4.0 adds a persistent priority queue, shuffle, local-video import controls, resume playback, and whole-library cycling. Missing files are excluded from the completion threshold. Configured Astra review found a stale end-position write during cycle reset; playback now tracks its loaded cycle so it cannot overwrite reset positions. The regression test covers manual completion followed by Play queue. All 30 Python and 14 JavaScript checks pass. Review execution metadata was unavailable.

Chrome, Edge, and Firefox were installed from per-user Flathub alongside existing Brave. The three requested streaming pages opened in the in-app browser; the installed browsers were not exposed to UI control. Browser companion approval and live subscription ad validation remain pending.

The rebuilt 0.4.0 executable was installed for the current user, preserving library/progress/pairing and re-verifying all 40 local media checksums. The desktop launcher exists with executable permission; the user-restricted activation socket is reachable. The background user service reports active/running and browser replacement is enabled. Queue layout was rendered and visually inspected offscreen. No live website ad playback or Windows runtime was validated.

### Native PipeWire self-mute and YouTube skip — November 26, 2026

Observed the installed Qt documentary audio stream omitted application.process.id. Resolved its client.id via pw-dump pipewire.sec.pid to the actual installed child process. Acquisition now validates ownership before muting; restoration remains possible when a new stream is unknown or PipeWire identity lookup fails. Stable stream identities do not depend on fallback lookup availability.

YouTube detection retains paused ads with a visible skip control, recognizes the skip container button, attempts skips before deciding whether to display the overlay, and rechecks ad state after the click. An unsuccessful click does not itself dismiss replacement. Simulated skip regression passes; the reported live skip failure still requires retesting in Brave. 34 Python and 15 JavaScript tests passed. Version 0.4.1. Corrected an invalid pytesseract dependency constraint to match the installed 0.3.13 release.

### YouTube semantic skip detection and diagnostics — November 26, 2026

User confirmed private-window operation and documentary audio, but 0.4.1 still failed to skip live ads. Brave remains unavailable for direct UI inspection, so the live control markup and click response are unknown. Version 0.4.2 preserves known selectors and adds exact English Skip/Skip ad/Skip ads labels on actionable buttons within the player, rejecting disabled, hidden, countdown, intro, and ambiguous matches. A transient on-video status displays version, detection state, click failures, and attempt count; no browsing data is recorded. Click errors no longer tear down a valid documentary overlay.

34 Python and 18 JavaScript tests pass, including semantic negative cases and throwing/no-op clicks. The debugger identified the previous selector-test gap; live root cause and successful YouTube skipping remain unverified until the user retests.

Focused review found no blocking issues. Corrected a minor diagnostic label when the next ad starts during the existing click throttle, then reran all 18 browser tests successfully. Specialist configuration was Astra high for diagnosis and Astra medium for review; independent execution metadata was unavailable.

### YouTube press/release fallback; Plex and Tubi — November 29, 2026

User reports Skip is detected but ineffective; private-window overlay/audio works. Added revalidated, hit-tested synthetic pointer/mouse down/up/click fallback after an ordinary click. Tested coordinate-sensitive controls, stopped/covered targets, throttled content-script transition, and preserved overlays. This is not live confirmation of successful YouTube skipping.

Observed a real Plex ad in the in-app browser with a paused content video and playing ad video; the exact AdInfoBar message was rendered just below the video. It disappeared and only a playing content video remained after the break. Added a detector scoped to exact hosted VOD routes and observed player/message classes, with nearby control-bar geometry. Excluded personal-server routes, explicit rentals and host lookalikes. Tubi already had default-enabled support; inspected normal playback and added Tubi-specific label/removal fixtures. No Tubi ad was observed in the inspection. Test tabs closed after inspection.

35 Python and 25 JavaScript checks pass. No desktop library-interface changes. Live replacement/skip acceptance still requires Brave retesting.

The user authorized one extra focused review. The reviewer found that default-canceled mousedown prematurely aborted the synthetic input sequence. Corrected cancellation handling: mousedown cancellation no longer prevents release/click; pointerdown cancellation suppresses compatibility mouse down/up while preserving pointer release/click. Both regression tests pass, alongside existing target invalidation checks. Total: 35 Python + 27 JavaScript checks. No additional permissions were introduced for YouTube input.

Installed the rebuilt 0.5.0 executable and prepared companions, preserving existing library, pairing and settings; all 40 local films reverified. Background service active/running, browser replacement enabled, and installed skip detector byte-matches final source. Existing-software and dependency research saved in RESEARCH.md; package snapshot saved in BUILD-ENVIRONMENT.json. Additional review configured as GPT-6 Astra medium; independent execution metadata unavailable. User must reload the companion/YouTube tab before live acceptance testing.


## 0.5.1 local GitHub preparation — 2026-11-29

Final regression suite: 62 Python tests and 27 JavaScript fixture tests passed. New coverage includes all four browser command paths, Flatpak discovery/failure, non-launching destination listing, shortcut ownership/quoting, installed notes, deterministic source export, unexpected/private source files, nested companion directories, and stale wheel resource cleanup. Python dependency consistency passed. Wheel installation outside the repository verified both companions, catalog and documentation. These are local automated tests, not live streaming or Windows acceptance. See PREPARATION-AUDIT.md for review findings and remaining gates.


## 0.5.2 desktop lifetime — 2026-11-30

Added regression checks for close revocation before asynchronous restoration, successful exit after restoration, failed restoration keeping controls available for retry, opening a new enabled session after a previous stop, and visible application launchers including legacy background arguments. These tests mock audio mutation. Live browser/service acceptance remains unchanged and pending where previously listed.

Final local checks: 66 Python and 27 JavaScript fixture tests passed. Focused Astra lifecycle review identified shutdown-failure recovery; shutdown now remains pending with playback disabled until Return succeeds, then exits. Packaged Linux setup/app and bridge shutdown smoke checked. No live streaming behavior changed or newly validated.


## 0.5.3 Wayland control routing — 2026-11-30

The main control now pauses/enables the browser bridge on every desktop, keeping the Settings checkbox synchronized. It no longer invokes legacy OCR when a browser bridge is active. Unused screen-region fields are disabled in browser mode; a missing bridge on Wayland gives connection instructions. Regression tests cover toggling on Wayland without OCR lookup, lease revocation, re-enabling, and missing-bridge guidance. Final suite: 68 Python tests and 27 JavaScript fixture tests. No new live site/skip acceptance is claimed.


## 0.5.4 end cards and verified audio restore — 2026-11-30

User confirmed loaded 0.5.3 still detects Skip but loses replacement without skipping, and required manual audio unmute after closing. The historical live cause is unproven. An explicitly authorized extra Skip debugger confirmed an ended-video detection gap and unrealistic inactive-reply fixtures. Fixed these with negative tests and inactive-connection status; no new input permissions or synthetic sequences. Live Skip remains pending.

The separate audio defect used a bounded debugger and focused review. Muting tests reproduced success-without-state-change and mutable-identity loss. Restore now verifies postconditions and retains failed records; Linux identities use stream generation/client instead of changing labels. No baseline is guessed across recreated streams. 74 Python and 30 JavaScript tests pass, including delayed successful readback. Crash recovery and inherited mute on stream recreation remain unresolved limitations, not silently treated as fixed. User manually restored live audio; agent did not change those live streams.

A real Linux audio-server integration check used only a disposable silent paplay stream filtered by its exact child PID. Acquire muted that stream, restore verified it unmuted, and an initially muted stream remained muted after restoration. The disposable stream was then removed. No user audio streams were mutated. This validates the backend path, not browser-stream recreation or the historical incident. Focused audio review reported no blocking findings.

Packaged restart testing exposed fixed-port TIME_WAIT: the existing exclusive bind can temporarily return EADDRINUSE after closing an active bridge. Kept exclusive binding and authentication unchanged; the visible desktop app now retries bridge startup every 1.5 seconds and stops retries during close. Regression tests cover recovery after a busy port and no restart after close.


## 0.6.0 Chromium browser input — 2026-11-30

User approved debugger permission and two additional bounded Astra consultations for security architecture and final review. Chrome/Brave/Edge add debugger to storage, minimum Chrome 118. Firefox remains storage-only and keeps the DOM fallback. No host permissions expanded, warnings suppressed, remote-debugging port or native-input service added. Final review's external-detach/resume slot-retirement defect was corrected and regression-tested.

74 Python and 56 JavaScript tests pass. New fixtures cover active browser document/UUID and route binding, fresh lease and expiry/disable, navigation/focus/ad-end cancellation outside queues, same-button/geometry/viewport/hit testing, invalid/foreign messages, attach conflict, timeout/late attach, uncertain press, failed release/detach, persistent Cancel across worker restart, explicit Resume and background throttling. Browser-input failure keeps the documentary overlay. These are mocked API tests; they are not evidence that YouTube accepts the live click.

Isolated installed-wheel assets and distinct browser permissions verified. Linux installer includes the new helper and permission disclosures; source export remains allowlisted, without media or pairing state. Native installed browsers are not exposed to the available UI automation surface, so live Brave/Chrome/Edge click acceptance remains a user test. Confirm the 0.6.0 badge after browser Reload and YouTube refresh, approve the added permission in the browser, and verify actual program content/audio resumes. Cancel must pause input until explicit Resume. Residual input/navigation/pointer-capture and forced-termination limitations are recorded in ARCHITECTURE.md.


### Live user confirmation — 2026-11-30

After installing 0.6.0 and providing reload/permission instructions, the user reported “IT WORKED” in the ongoing Brave/YouTube Skip test. This is live user confirmation of automatic Skip activation, beyond mocked protocol tests. Preserve 0.6.0 as the working baseline. It does not establish every browser/service, private-mode behavior for the new input path, cancellation/resume, fullscreen or every audio-restoration scenario. No runtime changes were made to record this result.


## Initial source publication preparation — 2026-11-30

The user selected PolyForm Noncommercial 1.0.0 after clarification that MIT permits commercial use. The original-source license, package metadata, notices and guides were updated; dependency/media licenses remain separate. A focused publication review found no blocking privacy issue in the 87-file allowlisted snapshot. Old local Git history was excluded. The private staging repository's two initial commits use GitHub no-reply author and committer addresses, and every uploaded blob matched the reviewed source. No films, binaries, private state or pairing data were uploaded.

GitHub Checks run 46549581191 passed all four jobs: Ubuntu and Windows, each on Python 3.11 and 3.14. Linux ran the full Python suite; Windows ran core/bridge/launcher tests; every job ran the JavaScript suite and source-export validation. This establishes CI execution on Windows, not Windows audio, installer or browser-device acceptance. Final repository visibility/protection/reporting state is available from GitHub settings; do not infer completion from prepared checklist boxes.


## 2026-12-01 — downloadable installer candidates (0.6.1)

The user authorized public installer distribution including companions. Publication is pending the existing native-distribution, Windows-device and GitHub review gates; no candidate binaries have been uploaded. Work is on `feature/downloadable-installers`.

- Generated companions and deterministic allowlisted source export passed; no media or pairing data included.
- 96 Python tests passed with the actual Linux audio session available; 56 browser JavaScript tests passed. Audio mutations remain mocked. New tests cover complete directory upgrades, retained previous versions, failed metadata promotion, corrupted/missing/extra/symlink payloads, unsafe ZIP names/types/collisions and checksums.
- Initial Linux candidate build and packaged disposable install/reinstall, state preservation, companion preparation, temporary shortcuts and Qt app/setup launch smoke passed in paths with spaces/non-ASCII characters. No documentary or user audio was played/muted.
- An initial sandbox-only Qt run could not connect to the audio server and timed out; it is not counted as a product pass. Re-running with desktop-session access passed. The first suite run during edits found an unallowlisted newly created constraints file; the source manifest was updated and the full suite passed.
- A wheel built without dependency downloads was installed into an isolated environment outside the repository; the payload module, both companions, 40 metadata entries and release documentation were verified.
- Actual initial payload inventory recorded 338 ELF/native files in 913 payload files; Qt reported FFmpeg 9.0.1 LGPL 2.1-or-later. Exact component source/license/build/replacement evidence remains incomplete. The thin bootstrap runtime also needs audit.
- `pip check` passed. Candidate workflow retains read-only contents permission and uploads evidence only; target-platform run results must be appended when observed. Final focused review findings were addressed: retry after first-install failure, canonical path containment, fail-closed missing manifests, and actual self-extractor execution. The first self-extractor smoke found an embedded ZIP destination mismatch; fixed the build staging path and added both-platform full-extractor CI smoke.

These are package/simulated tests, not new live browser skipping or Windows audio acceptance. The existing installed 0.6.0 app and user library were left untouched.


Installer PR #4 initially passed all four source CI checks (run 46597050198). Initial Windows candidate unit execution found ZIP reader normalization of a backslash fixture; extraction now rejects normalized original names (also embedded NUL names), and the fixture writes the exact raw name on all platforms. This was a real Windows-runner finding, not ignored or marked passed. Candidate checks are rerun on the corrective commit. Local final Linux full self-extractor plus packaged installation acceptance passed before this narrow guard update; rebuild/recheck follows.


Corrective source CI run 46597438195 passed all four jobs; Ubuntu candidate package/actual self-extractor acceptance passed in run 46597438212. Windows built both executables and passed all candidate unit tests, then package smoke exposed the runner's short (8.3) TEMP path versus canonical long-path comparison. The smoke check now uses file identity; it does not suppress installation or launch failures. Final runs also verify that standalone companion archives carry the original LICENSE and explicit browser-approval/restart limitations.


Final candidate snapshot **e2b50bdd6ae800ca201eb502804a9098d977478d** passed all four required source jobs in [run 46597979049](https://github.com/monstercablecar/adreplacer/actions/runs/46597979049) and both Ubuntu 22.04/Windows installer build, full self-extractor, disposable install/upgrade/companion/shortcut and packaged Qt launch jobs in [run 46597979098](https://github.com/monstercablecar/adreplacer/actions/runs/46597979098). The corrected Windows identity check passed. Only inventory/checksum evidence artifacts were uploaded. Local final 96 Python + 56 JavaScript tests, wheel/privacy checks, actual self-extractor and full payload acceptance passed. This record is a documentation-only continuation of that tested snapshot; its own required source checks must pass too.

[PR #4](https://github.com/monstercablecar/adreplacer/pull/4) remains open with no eligible approval. Binary publication remains blocked on native-component/source/replacement evidence, real Windows device/audio/permission acceptance, and signing/support decisions. No executable assets, documentary files or private companion copies were published. User's installed 0.6.0 application and media/progress remain unchanged.
