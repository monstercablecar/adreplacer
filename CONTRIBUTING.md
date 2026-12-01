# Contributing

Use Python 3.11+ and Node 22+. Work in a virtual environment; install `pip install -e ".[dev]"`. Generate companions with `python scripts/build_companions.py`. Edit browser/common, not generated browser/chromium or browser/firefox files.

Run `node tests/browser.test.cjs`, `QT_QPA_PLATFORM=offscreen python -m pytest -q` (Linux), and `python scripts/package_source.py`. Desktop Qt tests need a usable audio session. Keep network-independent fixtures separate from live streaming acceptance. CI runs on pull requests and pushes. Require the checks to pass before merging.

Use focused commits and PRs that explain the behavior change and validation. Obtain independent review for security-sensitive changes. Do not weaken existing review, signing, authentication, or publication gates. No auto-merge or publication workflow is configured.

Contributions must be compatible with PolyForm Noncommercial 1.0.0 and retain required notices. Record dependency licenses separately. Never commit media, local settings, pairing files, credentials, build environments, or installed companion folders. Use the source packager's allowlist to prepare a reviewable export. User installation paths and account names belong only in local test notes, not source.
