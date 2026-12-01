# Release gates

## Source preparation (local)

- [ ] Full Python and JavaScript suites pass; real-browser fixture and package smoke results recorded
- [ ] Wheel works outside repository; installer includes browser/catalog/docs/notices
- [ ] Generated companions match shared source and version
- [ ] Independent security/release review findings addressed
- [ ] Source ZIP passes allowlist and secret/media exclusion tests
- [ ] README, agent handoff, site matrix, manual checklist, and audit report match actual evidence
- [ ] Staged diff contains no user data, media, private paths, pairing credentials, or build environment

## GitHub setup (source publication authorized 2026-11-30)

- [ ] Review initial commit and intended repository/account; do not infer identity from a casual handle
- [ ] Enable private vulnerability reporting; set repository description and PolyForm Noncommercial 1.0.0 source license
- [ ] Protect main: PR review, required checks, no force pushes; preserve existing organization gates
- [ ] Run prepared CI on Linux/Windows and supported Python versions; verify before claiming green GitHub CI
- [ ] Keep Actions token contents read-only; actions pinned to reviewed commit hashes
- [ ] Dependabot updates go through review/tests, not auto-merge
- [ ] Publish source only after approval; no automatic release/push workflow

## Public binaries (not ready)

- [ ] Complete dependency/native-library license texts, notices, corresponding-source and relinking audit
- [ ] Validate Windows executable, audio backend and permissions on Windows hardware
- [ ] Complete live browser/service acceptance, especially YouTube automatic skipping
- [ ] Address/document crash-safe audio recovery and failure limits
- [ ] Decide signing, distribution, update policy and support commitments
- [ ] Verify checksum, no media/secrets, fresh-machine installation and uninstall/upgrade paths

Never promote a test count to a claim of universal ad detection, invisible operation, or production readiness.
