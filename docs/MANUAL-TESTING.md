# Manual browser acceptance

Double-click **Adreplacer Test** on the desktop. It opens eight public streaming entry pages in Brave: YouTube, Prime Video, HBO Max, Hulu, Peacock, Paramount+, Tubi, and Plex Movies & Shows. Sign in yourself where needed. It does not start a subscription or change browser settings. Open Adreplacer separately; replacement starts enabled. Keep its desktop window open (minimizing is okay). Closing it turns replacement off.

Chromium 0.6.0 requires the newly disclosed debugger permission. Reload the extension and approve that permission in the browser, then refresh YouTube and verify the 0.6.0 badge. Browser warnings remain enabled. Test Cancel → no further browser input until Resume automatic Skip in companion options. Never infer success from an attempted status; verify actual program content resumes. Firefox has no new permission.

For another installed browser: run the installed executable with `--test-services --browser chrome` (or `edge`, `firefox`). Each browser needs its own companion. Reload the companion and refresh existing service tabs after updates. Private windows require explicit extension permission. Brave Shields or another blocker may prevent test ads from appearing; adjust only the intended test site yourself if necessary.

| Check | Expected result | Result / browser / service |
| --- | --- | --- |
| Open / close desktop companion | Opens visibly with replacement enabled; close restores audio, removes overlay and exits; reopen enables a new session | |
| Ordinary content | No overlay or unwanted muting | |
| Real video ad | Documentary covers only video; local documentary audible | |
| Skip offered (YouTube) | Click/press attempt status; verify actual ad end, not just attempted status | |
| Unskippable ad ends | Overlay removed; normal audio restored | |
| Switch tab/window | Replacement pauses and original audio returns | |
| Close ad tab / stop app | Audio restores; documentary position saved | |
| Fullscreen / resize / scroll | Overlay follows only player | |
| Regular/private windows | Correct focus handling and no unwanted cross-tab control | |
| Queue / shuffle | Current film resumes; each available film finishes before full reset | |
| Completed documentary during ad | Next documentary starts without leaving apps muted | |
| Browser/native app disconnect | Stops safely within heartbeat timeout | |
| Already muted app | Remains muted after the break | |

Do not use force-kill to test normal stop: crash-safe mute recovery remains unimplemented. If audio remains muted, use the system volume mixer and report the sequence. Never share pairing codes, cookies, account details, private paths, or media. Record app version and the exact on-screen skip status with a sanitized screenshot if needed.

Automated tests and an installed browser are not substitutes for these live acceptance checks. Windows and untested services must stay marked unverified until checked.
