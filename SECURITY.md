# Security reporting and boundaries

This is a local prototype. Do not include credentials, browser cookies, pairing seeds, private library state, or media in issues. Use [GitHub private vulnerability reporting](https://github.com/monstercablecar/adreplacer/security/advisories/new) for exploitable findings. Do not disclose credentials or an exploit in a public issue.

The companion uses exact supported HTTPS hosts. Native commands require a bearer token at an IPv4-loopback-only server; media uses short-lived revocable capabilities. The webpage receives no pairing secret. Pausing/stopping replacement restores original session mute states. Hard crashes or forced termination may still leave audio sessions muted: recover in the system mixer.

Review authentication, permissions, media access, installer ownership, and private-data isolation changes independently before merging. Require tests for denial/revocation and failure recovery. Never disable browser signing, certificate checks, or security policy to make setup easier.

The software does not guarantee invisibility to sites, universal ad detection, or trusted automatic clicks. Current platform/service limitations are tracked in docs/SITE-SUPPORT.md and docs/RELEASE-CHECKLIST.md.


Chromium 0.6.0 adds the user-authorized debugger permission for automatic YouTube Skip. This is broad tab inspection/control access at browser level; exact-tab/document/lease/target restrictions are implementation checks. Only Input.dispatchMouseEvent is emitted. Browser warnings stay enabled. The cancellation latch is a local boolean; no browsing history is collected. Firefox retains storage-only permissions. See docs/ARCHITECTURE.md for lifecycle, cancellation and residual input-race limits. A successful protocol response is not proof of a successful skip.
