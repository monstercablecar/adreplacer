# Architecture and invariants

## Desktop lifetime

Adreplacer is a window-owned application, not a service. Launch always shows the desktop window and enables a new browser-replacement session. Minimize keeps it active; close stops timers, disarms/revokes the bridge, saves progress and queues audio restoration. Only successful restoration permits window close and process exit. Failure keeps shutdown pending with playback controls disabled and Return available; a successful retry completes the exit. No tray-only lifetime or service launcher is used. If the local bridge port is temporarily unavailable after closing, a window-owned timer retries startup every 1.5 seconds. Closing cancels retries; no socket-reuse or authentication rules are relaxed.

The main Pause/Enable ad replacement button and Settings checkbox control the same browser bridge state. Legacy OCR is selected only without a browser bridge, and cannot run on Wayland. Browser mode disables unused screen-region settings.

## Runtime flow

1. `browser/common/sites.js` recognizes exact allowed HTTPS routes and visible player-scoped ad evidence. YouTube additionally resolves an enabled Skip control. Plex is restricted to hosted VOD routes and its observed control-bar message.
2. `content.js` debounces ad detection, asks the background worker for a lease, places a pointer-transparent iframe over the video, and reports skip attempts. Click attempts never count as ad-end confirmation.
3. `background.js` validates sender/frame/site/focus, serializes tab operations, and calls the native bridge. The webpage never receives pairing secrets or local-media capabilities.
4. `bridge.py` accepts authenticated commands only on IPv4 loopback. One lease owns replacement. Heartbeat expiry, release, or disarm revokes access. Renderer readiness is bound to a film generation.
5. `app.py` prepares the local film, waits for renderer readiness, acquires the audio lease, and plays documentary audio natively. The extension iframe is muted. Tab loss/ad end/failure stops playback, saves progress, and restores audio. YouTube also retains the ad state for an ended/paused video with a unique visible enabled Skip and a native ad marker.

## Module map

| File | Responsibility / boundary |
| --- | --- |
| `core.py` | Library persistence, queue, global cycles, shuffle, legacy OCR debounce |
| `audio.py` | Serialized per-session mute leases; PipeWire owner lookup; original mute restoration |
| `bridge.py` | Authentication, host/origin validation, ephemeral capability streaming and ranges |
| `app.py` | Qt controls, playback state machine, bridge polling, window lifetime, local single-instance activation |
| `install.py`, `setup_ui.py` | Owned per-user install, private companion pairing, checksum-verified media, shortcuts |
| `test_launcher.py` | Fixed public streaming destinations; executable discovery; no account handling |
| `detection.py` | Experimental screen OCR/input path; not the Wayland companion path |
| `scripts/build_companions.py` | Generates browser packages from shared source |
| `scripts/build_installer.py` | Builds on target OS from allowlisted resources; bundles documentation/notices |
| `setup.py` | Includes browser/catalog assets in wheels |
| `scripts/package_source.py` | Deterministic allowlisted GitHub source export; rejects sensitive/unexpected files |

## Data and packaging

Installed user data: `~/.local/share/adreplacer` on Linux; `%LOCALAPPDATA%/Adreplacer` on Windows. Development state uses `.local`. Never put state in onefile extraction directories. `state.json` holds local paths/progress; `bridge-token` and prepared `local-pairing.json` are secrets. The public `catalog/hubble.json` contains source/credit/size/hash metadata only.

Generated browser packages are credential-free. Setup adds a pairing seed only to the private installed Linux copy. Windows uses manual pairing pending user-only ACL validation. Wheels resolve `_resources`; frozen builds resolve `_MEIPASS`; editable development resolves the repository.

## Failure behavior

Audio restoration verifies the observed mute state before retiring recovery records for surviving streams. Verification failure leaves the window open for Return/retry; a new lease must first complete pending recovery. Linux generation identity uses object.serial/client and raw PID, preserving identity if best-effort PID resolution fails. Never transfer an unmuted baseline to a different stream using only PID or a generic media-role key.

Do not mute any stream when ownership cannot be resolved. Restoration must still work when a new stream is unknown. Do not hide the user's normal content after the ad ends. Reject ambiguous multiple playing videos. Close or disarm on expired renderer leases. Keep click exceptions isolated from valid overlay playback. Preserve in-progress documentary positions and prevent stale previous-cycle player positions from overwriting a library reset.

Tests mock audio mutation unless explicitly doing a manual device acceptance check. Avoid testing by muting the user's live apps. A force-kill cannot run restoration; this remains an explicit release limitation.


## Chromium browser-input boundary (0.6.0)

Chromium requires storage + debugger, minimum Chrome 118; Firefox requires storage only. The debugger permission is broad at browser level. Application checks restrict its use, not the permission itself. The background worker owns all protocol calls; only fixed Input.dispatchMouseEvent press/release parameters are constructed internally. No page-provided tab, expression, method, selector or coordinates are accepted.

A request must match the current content UUID, active browser document ID, exact HTTPS www.youtube.com/watch URL with a video ID, foreground tab/window, unchanged session object and a fresh authenticated desktop heartbeat with auto-skip enabled. Validation is addressed to that browser document's top frame. The isolated content validator retains the same button and nonce across locate/prepare/verify, checks ad class, visibility/focus, unique enabled Skip, point hit test, viewport, video bounds and scroll. Pinch-zoom/offset viewports are rejected. Browser chrome can resize the viewport on attach: coordinates are established afterward for the same button, then verified without movement before input.

One global operation is allowed. Native attempts are throttled to at least 2.5 seconds. Navigation, focus loss, release, disable and ad-ending messages cancel immediately outside the per-tab queue. A 1.4-second watchdog returns a failure and requests cleanup. Original API promises remain observed: late attach is detached without input and the operation slot stays occupied until late outcomes finish. Uncertain press attempts trigger a best-effort off-viewport release through the still-owned attachment, followed by detach. Existing debugger conflicts are not detached. Failed detach blocks new operations until cleanup succeeds.

Browser/user cancellation and watchdog timeout persist a single cancellation boolean in extension local storage, across worker/browser restarts. Only the companion settings Resume automatic Skip button clears it. No URLs, target identifiers, browsing history, pairing secrets or media capabilities are stored for this feature.

Residual limits: layout/navigation can change between the last check and browser execution. Off-viewport release is not a guaranteed cancellation primitive; pointer capture/page handlers can receive it. Browser crashes/forced termination cannot be made safe by JavaScript finally. Active debugger sessions normally keep modern Chromium workers alive. No warning suppression or remote debugging port is used. Input completion never means ad completion; the detector must observe the native ad state clearing.

## Download installer candidates (0.6.1)

`build_installer.py` freezes a directory application, converts only internal shared-file aliases to regular files, hashes every payload file, and creates a deterministic ZIP. A separate stdlib-only PyInstaller self-extractor embeds that ZIP and its SHA-256. It validates hashes, entry types, path traversal, case collisions, Windows reserved names and expansion limits before extracting to a temporary directory. It runs the setup window there until exit; it has no network or elevation path. The full application's Qt/native libraries remain separate files after installation.

`payload.py` rejects link/reparse-point inputs, unowned app roots, changed/missing/extra files and unsafe manifest paths. Setup holds `app.lock`, copies into a unique owner-only `app/releases/<manifest-hash>-<random>/` directory, re-verifies copied bytes and atomically updates `installation.json` last. Earlier executable paths remain valid; copy/verification/promotion failure preserves the previous selection. Interrupted and previous versions are retained rather than recursively deleted. State, media and pairing live outside these directories. Setup resolves launch from owned installation metadata; legacy onefile installs remain supported.

Validation happens on installation, not application launch. Users can replace interface-compatible LGPL libraries in their installed release folder; a reinstall may restore release originals. Payload hashes establish content integrity, not publisher authenticity. Unsigned binaries can trigger OS warnings. Neither unsigned installer builds nor complete checks authorize skipping the repository's review/native-license/platform gates.
