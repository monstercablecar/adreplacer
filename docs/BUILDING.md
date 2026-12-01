# Build and package

Use Python 3.11+ in a virtual environment and install `pip install -e ".[dev]"`. Build on the target operating system; this project does not cross-compile.

```sh
python scripts/build_companions.py
python scripts/build_installer.py
```

The second command is the canonical installer build. It includes both companion packages, catalog metadata, original license, dependency notice inventory, and curated operational documentation. Do not use a bare PyInstaller command: it omits required setup resources. No film or private pairing file is bundled.

Candidate outputs are in `dist/release/`: a platform/version-named self-extracting Setup executable (`.exe` on Windows), a replaceable application-payload ZIP, separate credential-free `chromium-unpacked.zip` and `firefox-unpacked.zip`, and `SHA256SUMS`. The internal directory build is `dist/payload/Adreplacer-Setup/`. Outputs are candidates, not automatically publishable releases.

Use a clean target-platform environment and `pip install -c scripts/build-constraints.txt -e ".[dev]"`. The reviewed constraints pin known build dependencies, but are not a complete hash lock. Record all resolved packages and native files:

```sh
python scripts/smoke_installer.py dist/payload/Adreplacer-Setup --setup-executable dist/release/Adreplacer-0.6.1-linux-x86_64-Setup
python scripts/inventory_payload.py dist/payload/Adreplacer-Setup build/installer-evidence/native-inventory.json
```

Use the corresponding `windows-amd64-Setup.exe` path on Windows. The smoke test runs the actual self-extractor, then installs/upgrades in disposable paths, prepares companions, creates shortcuts in temporary folders, and launches packaged setup/app windows offscreen. It does not sign in, play a documentary or test real audio muting. Linux needs a working desktop audio session even offscreen.

The Installer candidates workflow builds on Ubuntu 22.04 and Windows, with read-only repository permission and evidence-only artifact upload. No workflow creates releases or uploads executables. Public redistribution gates cover Actions binary artifacts too. See [download release status](DOWNLOAD-RELEASE.md).

 Use `--setup --smoke-test` with a temporary data directory to test setup; add `--run` to test app mode. Start normally with `--run --data-dir <personal-directory>`.

To test Python packaging, run `python -m pip wheel --no-deps . -w dist/wheels`, then install the wheel into an isolated environment outside the source tree and verify `adreplacer.install.catalog()` and companion resources. Editable installs alone do not validate packaging.

`python scripts/package_source.py` creates a deterministic allowlisted source ZIP and checksum. That is the review artifact for future GitHub publication. It excludes media, state, pairing credentials, virtual environments, local package inventories, and build artifacts.

Public binary publication remains gated on dependency license/native-library review, target-platform testing, and signing decisions. Documentation bundled in the executable is informational and does not waive these requirements. See RELEASE-CHECKLIST.md and THIRD_PARTY_NOTICES.md.
