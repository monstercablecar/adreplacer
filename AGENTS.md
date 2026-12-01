# Adreplacer agent instructions

Read README.md, docs/AGENT-HANDOFF.md, docs/ARCHITECTURE.md, and docs/RELEASE-CHECKLIST.md before changing behavior. Keep these documents synchronized with the final implementation. User instructions take precedence.

## Scope and invariants

- Keep work local unless the user explicitly authorizes GitHub publication. No remote, push, release, store submission, signing, or account login is implied by a code task.
- Preserve the desktop library UI, queue, shuffle, resume positions, and whole-library looping unless the task requires a change.
- Documentaries must be local files. Never package media, private settings, bridge-token, bridge-origins.json, local-pairing.json, cookies, credentials, or installed companion folders.
- Edit browser/common, then regenerate Chromium and Firefox with scripts/build_companions.py. Do not hand-edit generated copies.
- Detection must use a visible playing video and site-scoped evidence. Never infer success from a click attempt; confirm ad state clears. Do not block requests, bypass subscriptions/DRM, or claim undetectability.
- Preserve original audio mute state. On failures, prioritize restoring audio. Unknown audio ownership must stop acquisition without preventing restoration of known streams.
- Never add broad debugger/native-input access silently. Treat permissions, authentication, media capabilities, installer ownership, and private-data isolation as security-sensitive.

## Model routing and bounded delegation

The user's requested main agent is gpt-6.1-sol at high effort. Use native personal agents when available; never silently substitute an unavailable model/effort. Report inability to verify actual execution metadata.

Use astra_reviewer (gpt-6-astra, medium) for one focused substantive-change review; mandatory for security/auth/private-data isolation/destructive migrations. Use astra_debugger (gpt-6-astra, high) after two distinct evidence-based failed debugging attempts or immediately for serious security/data-integrity defects. Reviewers/debuggers are read-only and must not delegate. Brief them with bounded scope, files, test evidence, and failed hypotheses.

At most one specialist may be active at a time. At most two automatic consultations per user task, tracked across turns; a follow-up initiating more work counts. Beyond two, explain the blocker and obtain user approval. State the reason and configured model/effort; distinguish that from verified host execution metadata. These checks supplement, never replace, repository review gates.

## Change and branch procedure

1. Inspect git status and preserve other work. Never reset, clean, force-push, or revert unrelated edits.
2. Use a descriptive branch such as fix/youtube-skip or feature/service-name when working in a Git repository. Keep unrelated work separate; use a worktree if concurrent edits require isolation.
3. Explain the concrete defect before changing code. Prefer bounded fixes with negative/failure regression tests over speculative rewrites.
4. Run the relevant tests, then the full release checks listed below. Label simulated tests separately from live browser/device tests.
5. Update docs/AGENT-HANDOFF.md, site support, and the validation record. Record known failures honestly.
6. Review the staged diff and allowlisted source export for private data. Local commits are okay within an authorized task; publish only on explicit instruction.
7. PRs state behavior, validation, and remaining limitations. Do not enable auto-merge, bypass branch protection, or grant elevated workflow permissions.

## Required checks

- python scripts/build_companions.py
- node tests/browser.test.cjs
- QT_QPA_PLATFORM=offscreen python -m pytest -q (Linux audio session required)
- python -m pip check
- python scripts/package_source.py
- For packaging changes: build/install a wheel outside the repository and test resources; build the installer with scripts/build_installer.py and smoke-test it.
- For streaming changes: perform manual acceptance on the actual browser/service, or explicitly leave that gate pending. A green unit suite is not proof of live YouTube skipping.

Never run testing that signs in, changes subscriptions, or publishes data without user authorization. The Adreplacer Test launcher opens public service pages only; the user handles sign-in.
