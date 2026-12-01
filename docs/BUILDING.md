# Build and package

Use Python 3.11+ in a virtual environment and install `pip install -e ".[dev]"`. Build on the target operating system; this project does not cross-compile.

```sh
python scripts/build_companions.py
python scripts/build_installer.py
```

The second command is the canonical installer build. It includes both companion packages, catalog metadata, original license, dependency notice inventory, and curated operational documentation. Do not use a bare PyInstaller command: it omits required setup resources. No film or private pairing file is bundled.

Outputs: `dist/Adreplacer-Setup` (Linux) or `dist/Adreplacer-Setup.exe` (Windows), plus `dist/SHA256SUMS`. Use `--smoke-test` with a temporary data directory to test setup; add `--run` to test app mode. Start normally with `--run --data-dir <personal-directory>`.

To test Python packaging, run `python -m pip wheel --no-deps . -w dist/wheels`, then install the wheel into an isolated environment outside the source tree and verify `adreplacer.install.catalog()` and companion resources. Editable installs alone do not validate packaging.

`python scripts/package_source.py` creates a deterministic allowlisted source ZIP and checksum. That is the review artifact for future GitHub publication. It excludes media, state, pairing credentials, virtual environments, local package inventories, and build artifacts.

Public binary publication remains gated on dependency license/native-library review, target-platform testing, and signing decisions. Documentation bundled in the executable is informational and does not waive these requirements. See RELEASE-CHECKLIST.md and THIRD_PARTY_NOTICES.md.
