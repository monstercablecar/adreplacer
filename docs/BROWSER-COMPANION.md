# Browser companion: desktop-controlled video overlays

For click-through installation and automatically paired Linux companion folders, use [the 0.3 installer](INSTALLER.md). Source packages below still support manual pairing. New enabled-by-default Prime Video, HBO Max/Max, Hulu, Peacock, Paramount+, Tubi and Plex free Movies & Shows adapters are documented in [site support](SITE-SUPPORT.md); they are not live-validated.

The native app stays open as a desktop window and plays documentary audio. The companion renders the same local film, muted, in an extension-origin frame inside the YouTube player. The original ad keeps running underneath. The desktop mutes other application sessions during replacement, including the original browser audio, and restores their prior mute states afterward.

**No ad-blocking APIs, network cancellation, ad-speed changes, ad-resource filtering, or hidden engagement simulation are used.** It does click a visible enabled YouTube skip control when automatic skipping is enabled. This is an overlay, but its presence is not guaranteed to be undetectable.

## Browser packages

- Chrome, Brave and Edge: `browser/chromium/` (same Manifest V3 package).
- Firefox: `browser/firefox/` (Firefox background script configuration).

These are development packages, not store-published or signed releases. Shared logic is in `browser/common/`; regenerate packages with `python scripts/build_companions.py` after editing it. No pairing codes or media are packaged.

## Open the desktop companion

Double-click the Adreplacer desktop shortcut. In source mode use `./start-linux.sh` or `start-windows.bat`. Replacement starts enabled each time the app opens. The main **Pause ad replacement / Enable ad replacement** button controls browser mode on Wayland, X11 and Windows; no OCR or screen-region setup is needed. Keep its window open; minimizing is okay. Closing the window pauses playback, saves progress, revokes browser access, restores audio and exits. If audio restoration fails, the window remains open with Return available to retry restoration and complete closing.

No service or launch-at-login is installed. Legacy `start-background-*` scripts and `--background` now open the visible desktop window too. The browser extension alone cannot play documentaries when the desktop app is closed. Windows hardware validation remains outstanding.

## Chromium automatic Skip permission

Version 0.6.0 adds the broad debugger permission to Chrome/Brave/Edge for browser-level YouTube Skip input, enabled as part of normal auto-skip. The browser may show a debugger warning during each brief attempt; do not suppress it. After updating, reload the extension and refresh YouTube; verify the 0.6.0 badge. The browser may require approval of the added permission.

Canceling the browser warning or a timed-out operation pauses browser input across worker restarts. Use companion options → Resume automatic Skip after cancellation to resume explicitly. Documentary replacement remains active while an ad is still present. Firefox has no new permission and keeps the DOM fallback. Live Skip acceptance is still required.

## Install locally, once per browser

Chrome, Brave, Edge:

1. Open the browser's Extensions page (`chrome://extensions`, `brave://extensions`, or `edge://extensions`).
2. Enable Developer mode, choose **Load unpacked**, and select the absolute project folder `browser/chromium`.
3. Open the companion's options using its extension icon.

Firefox:

1. Open `about:debugging#/runtime/this-firefox`.
2. Choose **Load Temporary Add-on**, then select `browser/firefox/manifest.json`.
3. Open the companion's options. Firefox temporary add-ons disappear when Firefox restarts; permanent use requires a signed package or a separately configured development edition. We do not change browser signing protections.

Pairing:

1. Open the native desktop app → Settings → **Copy browser pairing code**.
2. Paste it into the companion's options and choose **Connect this browser**.
3. Ensure **Enable browser video overlays** is checked in the native app. Return / restore audio stops replacement for the current session; re-enable it in Settings or reopen the app.
4. Reload the YouTube tab after installing. Play a normal YouTube video and wait for an actual in-player video ad. The app does not force ads or click advertising links.
5. Repeat pairing for every browser. The token is a local credential: do not share or commit it. It is stored in `.local/bridge-token` and extension-local storage, never inserted into YouTube's DOM.

## Scope and acceptance test

- Only the active tab in the focused browser window is eligible. Switching tabs/windows releases the replacement. One documentary lease exists across all browsers.
- YouTube uses its player ad state; subscription adapters enabled by default use visible player ad labels. Static ads, sponsorship segments in normal videos, Shorts and unlisted sites are not claimed as supported.
- The frame is a child of the player: it covers only that video, follows resize/theater mode, and scales with **YouTube player fullscreen**. Browser fullscreen without YouTube fullscreen keeps the overlay confined to the player. The video uses contain scaling, preserving aspect ratio.
- Disable auto-skip temporarily in native Settings if you want to observe an entire replacement break. Saving settings disarms monitoring, so re-enable browser replacement afterward.
- Verify normal content has no overlay, a real video ad produces documentary picture and audio, skip returns to content, progress resumes on the next ad, and tab switch/close restores audio.
- Repeat on each target browser, including fullscreen and resizing. Browser versions and YouTube's DOM can change; implementation support is not the same as completed browser validation.

## Failure behavior

Native audio acquisition waits for the iframe to report a loaded frame for the current documentary. Its readiness must remain fresh; losing the renderer pauses the documentary and restores audio. A lost browser heartbeat expires within three seconds. Lease/capability generations prevent stale tabs from controlling a later session. A buffering/unsupported video never intentionally starts native audio without readiness.

The service binds only `127.0.0.1:38765`. Commands require a random bearer secret; web origins are rejected. Exact extension origins are enrolled during authenticated pairing. The only unauthenticated resource is an unguessable short-lived video capability inside the extension-origin frame; it permits the current film only and is revoked when the session ends. The page cannot access the frame's DOM or credentials. No arbitrary local-file path API or browsing-history log exists.

Normal stops and termination signals restore audio. A hard native-process crash or forced kill can still leave sessions muted; use the system mixer in that case. A crash-recovery watchdog remains future work.
