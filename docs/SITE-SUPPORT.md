# Video-ad site coverage

| Site | Default | Detection / validation |
| --- | --- | --- |
| YouTube | Enabled | User confirmed overlay/audio in Brave including private windows; live automatic Skip confirmed with 0.6.0 on 2026-11-30 |
| Prime Video | Enabled | Experimental visible player ad counter/timer labels; primevideo.com and US Amazon /gp/video/ routes only; no signed-in device validation |
| HBO Max / Max | Enabled | Experimental visible player ad counter/timer labels; no signed-in device validation |
| Hulu | Enabled | Experimental visible player ad counter/timer labels; no signed-in device validation |
| Peacock | Enabled | Experimental visible player ad counter/timer labels; no signed-in device validation |
| Paramount+ | Enabled | Experimental visible player ad counter/timer labels; no signed-in device validation |
| Tubi | Enabled | Visible player ad counter/timer labels; normal playback inspected, real ad replacement remains unverified |
| Plex free Movies & Shows | Enabled | Hosted app.plex.tv/desktop VOD routes only; observed live ad-message/control bar and transition to content; replacement integration remains unverified |

All listed services run by default after browser installation. Companion options let you disable individual services. Only exact allowlisted HTTPS hosts are accepted. Adapters require a single visible playing video and a matching ad marker inside its video area. Plex also accepts its exact observed advertisement message within 80 pixels below the video, where its player control bar is rendered. Personal-server and explicit rental routes are excluded. Titles, unrelated page text, off-player badges, multiple playing videos and unsupported native video fullscreen fail closed. They do not infer advertising from scene content or access encrypted streams.

The overlay uses the selected video's rectangle, including when the video wrapper enters fullscreen. Normal video, static advertisements and other windows are not intentionally covered. Labels missing from the accessible DOM, cross-origin iframe players, closed shadow DOM, server-side ads with no marker and browser-native protected fullscreen may not be detectable. A site update can invalidate detection. The implementation is a conservative starting adapter, not a claim of universal service compatibility.

No DRM, subscriptions, geographic controls or ad requests are bypassed. Unskippable service ads keep running under the overlay; automatic skip clicks remain YouTube-only. [HBO Max's own help](https://help.hbomax.com/us/Answer/Detail/000002520) says its ad breaks cannot be skipped.

## Live acceptance checks still needed per service/browser

Use an existing signed-in ad-supported account. Check normal content, a real ad, ad ending, paused ads, fullscreen, resize, scrolling and tab/window switches. Confirm native audio restores and documentary progress resumes. If no reliable ad marker is available, keep the adapter disabled and capture a narrowly scoped player DOM example for a future adapter update. Do not label fixture-only tests as live validation.

## YouTube click fallback (0.5.0)

The first attempt uses the detected button's DOM click. If the ad and the same visible enabled control remain, subsequent attempts send pointer/mouse press and release followed by a click at the button's center. Each event rechecks the ad and target; an unrelated element covering the button prevents the fallback. These are synthetic DOM events, not trusted operating-system clicks. There is no debugger permission, privileged input injection, or claim that this resolves the live YouTube failure. The badge distinguishes click from press/release attempts.

Plex reference: [Movies & Shows](https://support.plex.tv/articles/video-on-demand-overview/) and [hosted web app](https://support.plex.tv/articles/200288666-opening-plex-web-app/).

Desktop 0.5.3 routes the main Pause/Enable control to browser detection, including Wayland. This fixes control selection and does not establish new live service acceptance.

## 0.5.4 end-card and connection handling

An ended/paused YouTube video remains an ad only while its player retains a native ad marker and a unique visible enabled Skip. This preserves overlay and retries on end cards; missing ad markers, hidden/disabled/ambiguous controls still clear it. Inactive desktop replies show a transient connection status without clicking. This is a tested detector correction, not proof of accepted live YouTube input. User confirmed 0.5.3 still failed clicking after reloading; prior 0.4.2 badge was stale code. No broader input permissions were added.

## Chromium browser input (0.6.0)

Chrome/Brave/Edge now use the user-authorized debugger Input.dispatchMouseEvent path on exact YouTube watch pages, with active document, native desktop lease, focus and same-button hit-test checks. Input errors retain replacement. Other services and Firefox receive no privileged input path. User confirmed live automatic Skip worked after the 0.6.0 update in the ongoing Brave test. Earlier 0.5.4 DOM activation failed. Other browser/service combinations and the wider acceptance matrix remain pending. The broad permission, browser warning, cancellation latch and residual pointer/navigation races are documented in ARCHITECTURE.md.
