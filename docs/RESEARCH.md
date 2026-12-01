# Existing software checked — November 25, 2026

A bounded search found related tools, but no verified maintained product combining OS-wide audio suppression, browser-independent visual ad detection, and a persistent offline documentary rotation. This is not proof that no such software exists.

| Project | Existing purpose | Difference from this project |
| --- | --- | --- |
| [SponsorBlock](https://github.com/ajayyy/SponsorBlock) | Community timestamps for skipping sponsorship segments | Does not implement this OS-level documentary playback workflow |
| [YouTube-AdSkipper](https://github.com/prslv/YouTube-AdSkipper) | Browser/player ad skipping and removal | YouTube/browser integration, not a desktop documentary library |
| [youtube-fast-skipper](https://github.com/MatheusOps/youtube-fast-skipper) | In-player skip/mute controls | Does not provide the offline documentary replacement workflow |
| [AdNauseam](https://github.com/dhowe/AdNauseam) | Ad blocking and simulated ad clicks | Different purpose; not reused here |

The prototype is original code; no GPL extension code was incorporated into Adreplacer.

## Why visible-region detection has limits

[Qt's QScreen documentation](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QScreen.html) explains that screen grabs contain overlapping windows. Therefore the documentary window must not cover the monitored browser labels. Ordinary screenshot/input approaches do not provide universal Wayland access. A future Wayland implementation needs explicit desktop-portal capture and remote-desktop input permission, with compositor testing.

A browser-independent approach reduces coupling to browser internals but trades that for visual detection errors. It cannot guarantee invisibility to websites or infer all ads from a universal OS signal.


## Updated comparison — November 29, 2026

This follow-up found a closer existing product than the initial search: [AdSwap — Commercial Replacer](https://chromewebstore.google.com/detail/adswap-%E2%80%94-commercial-repla/nieciconfgoojlieiaciknmfmeeceecl) advertises replacing streaming commercials with user-selected video, music, or images. Its listing shows version 1.6, updated June 11, 2026, and no ratings at inspection. Its claims have not been independently tested; the listing does not establish our cross-browser, native audio, queue/resume, and full-library-loop requirements.

| Tool | Relevant capability | Assessment for Adreplacer |
| --- | --- | --- |
| AdSwap | Custom-media commercial replacement | Closest product found; investigate as a comparison, not a verified dependency |
| [YouTube Auto Skip Ad](https://github.com/josephgthub/Youtube-Auto-Skip-Ad-Chrome-Extension) | Uses Chrome debugger input to click an available Skip button; author reports generic DOM clicks are unreliable | Relevant alternative if our DOM fallback remains ineffective; not proof of our live failure's cause |
| [AutoSkip for YouTube](https://github.com/Maher-Elmair/AutoSkip-for-YouTube) | Skip assistance/automatic modes, mute and blur features | Useful interaction comparison; not a native offline documentary library |
| [yourAd](https://github.com/mitmedialab/yourAd) | Open-source custom ad-design/replacement project | Related customization concept; not a verified streaming replacement solution |
| [SponsorBlock](https://github.com/ajayyy/SponsorBlock) | Community timestamps for in-video sponsor segments | Different detection source and content type from platform ad breaks |

No third-party extension code or binaries were incorporated. Project popularity or a store listing is not evidence of safety or live effectiveness.

### Browser API direction

The companion already uses Manifest V3, a Chromium service worker, a Firefox background script, exact HTTPS host permissions, and browser DOM interfaces. The 0.5.0 press/release fallback stays within those permissions. [HTMLElement.click](https://developer.mozilla.org/en-US/docs/Web/API/HTMLElement/click) and [MouseEvent](https://developer.mozilla.org/en-US/docs/Web/API/MouseEvent/MouseEvent) document the basic event interfaces; synthetic events do not become trusted hardware events.

[Chrome's debugger API](https://developer.chrome.com/docs/extensions/reference/api/debugger) can send browser-protocol input but also enables much broader tab inspection/control. It is not silently added to this build. If DOM attempts continue to fail, a separately reviewed, tightly scoped and explicitly authorized Chromium click mode is the next candidate. Firefox would require a different supported solution. No claim is made that a debugger-assisted implementation has been built or tested here.

### Dependency freshness

A live package-registry comparison of the project virtual environment found all installed runtime and build packages current on November 29, 2026; only pip was behind and was updated from 26.0.1 to 26.3. `pip check` reported no broken requirements. Key versions: PySide6/shiboken6 6.12.0, Pillow 13.0.0, PyInstaller 6.22.3, hooks 2026.10, pytesseract 0.3.13, PyAutoGUI 0.9.54, pytest 9.2.0. Registry freshness is not a security audit or a guarantee of correct playback. Windows-only dependencies and Windows runtime were not installed or validated on this Linux machine.

Official package references: [PySide6](https://pypi.org/project/PySide6/), [Pillow](https://pypi.org/project/pillow/), [PyInstaller](https://pypi.org/project/pyinstaller/). The exact local package snapshot is saved in `BUILD-ENVIRONMENT.json` beside this document.


## Proposed Chromium Skip input change — November 30, 2026

Status: user approved implementation, debugger permission, and two additional Astra consultations. Architecture input and final security review completed. The review finding on resuming after external detach was fixed with a regression test. User subsequently confirmed live Brave/YouTube automatic Skip with 0.6.0; broader browser/service acceptance remains pending. User confirmed the loaded 0.5.4 companion recognizes Skip but never activates it, while retaining the documentary. This confirms the new end-card behavior does not solve live click activation. It does not by itself prove that YouTube filters untrusted events.

The next candidate is the Chromium debugger transport with Input.dispatchMouseEvent, instead of another page-dispatched synthetic sequence. Official references: https://developer.chrome.com/docs/extensions/reference/api/debugger and https://chromedevtools.github.io/devtools-protocol/tot/Input/ . Chrome requires the debugger manifest permission. That permission grants broad tab inspection/control capability; application checks restrict use, but do not narrow the browser-granted permission. No suppression of browser warnings or security protections is proposed.

### Concrete proposed scope for review

- Brave/Chrome/Edge build only. The feature is part of automatic Skip when native auto-skip is enabled; it is not a separate optional product mode. Firefox remains on its existing DOM fallback until a supported equivalent is designed and validated.
- Add only debugger to the Chromium manifest. Preserve existing HTTPS host scopes, bridge authentication, user-controlled auto-skip and desktop-window lifetime. No native messaging, remote debugging listener, cookies, screenshot collection, network interception, subscription access or ad-request blocking.
- The background worker owns the operation. Accept no arbitrary target tab, protocol method, expression, selector or coordinates from the webpage. Require an authenticated current desktop lease with auto_skip enabled, the current top-level extension document, an exact YouTube watch route, the foreground active tab, and an enabled unique Skip inside the marked video-ad player.
- Independently revalidate the target through the extension content script, including the document identifier, viewport, player/video visibility, native ad class, unique enabled Skip, geometry and hit test. Recheck focus, document identity and geometry after attach and immediately before input. Do not reuse stale coordinates.
- Attach briefly to that tab, dispatch a paired button press/release using a fixed command allowlist, and detach in cleanup. No automatic reattach after user cancellation; do not interfere with an existing debugger/DevTools session. Architecture review must settle safe release/cancellation when state changes between press and release, timeouts, service-worker termination and navigation.
- Throttle attempts; bound attachment duration and concurrency. Do not infer success from sendCommand resolving. Only disappearance of the native ad state confirms success and releases replacement/audio.
- Retain documentary playback if input fails while the ad remains. Show the actual path/error in the transient badge. No browsing history, tokens or media capabilities in diagnostics.

### Acceptance before installation

Security architecture input is required before implementation and a focused review after changes. Continuing-Skip consultation budget was exhausted; the user explicitly approved these two additional consultations. Existing permission assertions/tests must be updated deliberately rather than removed indiscriminately.

Test unauthorized senders, inactive/changed tabs, lookalike hosts, non-watch routes, wrong document, expired/disabled lease, changed controls/coordinates, navigation, attach conflicts, cancellation, timeout, paired release and guaranteed detach. Verify Firefox manifest stays unchanged. Live browser acceptance must demonstrate that an actual YouTube ad ends and intended content resumes; mocked protocol responses do not establish this.
