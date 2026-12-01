# Downloadable installer release

The user authorized GitHub installer distribution on December 1, 2026. **No public binary release has been approved or uploaded yet.** The existing source repository remains available. Browser-store submission and documentary uploads are not part of this authorization.

## Candidate design

- Linux: `Adreplacer-0.6.1-linux-x86_64-Setup`, a double-click self-extractor. A downloaded file may need its executable permission enabled in the file manager. System graphics/audio libraries and `pactl` are still prerequisites; native PipeWire ownership resolution uses `pw-dump`.
- Windows: the same target-platform build produces a Setup `.exe`. Hosted Windows build/install checks do not establish real Windows audio or permission acceptance.
- Both installers contain the desktop application and both browser companions. No runtime network downloads, elevation, service or login autostart are added. Documentary downloads remain explicit in setup.
- Setup opens a window, installs for the current user, adds desktop/application shortcuts, and prepares companion folders. The application runs only while its desktop window is open; minimizing leaves it active and closing restores audio and exits.
- Credential-free companion ZIPs are also produced for inspection/development. They contain no pairing seed. Installed personal companion folders must never be uploaded.

## Browser installation limits

Chromium browsers require Developer mode → Load unpacked for these development packages. Firefox uses about:debugging → This Firefox → Load Temporary Add-on → manifest.json; it expires at restart. Browser permission approval and private-window permission remain explicit. Windows keeps manual pairing until owner-only ACL acceptance is completed. The setup cannot silently install permanent browser companions.

Permanent consumer installation requires the relevant store/signing process: [Chrome distribution](https://developer.chrome.com/docs/extensions/how-to/distribute), [Firefox signing](https://extensionworkshop.com/documentation/publish/signing-and-distribution-overview/). Do not disable signature enforcement or browser policies. A companion ZIP is not a signed XPI or store package.

## Verified and pending evidence

Local Linux candidate testing exercised complete installation and reinstallation, state preservation, companion preparation, temporary desktop/menu shortcuts, and packaged Qt app/setup launch. It used disposable folders with spaces and non-ASCII characters and played no media. Native Qt initialized FFmpeg 9.0.1 LGPL 2.1-or-later. The initial payload inventory found 338 ELF files among 913 payload files, including duplicated aliases; this is a candidate-specific observation, not a stable release contract.

The candidate workflow builds Linux on Ubuntu 22.04 and Windows. It uploads relative-path inventories/checksums only, never binaries. Exact run results belong in VALIDATION.md. Four existing source CI checks and an eligible reviewer approval remain mandatory for main. An agent's review does not supply GitHub approval.

Outstanding public-release gates:

1. Map every actual native library and the thin bootstrap runtime to applicable notices/licenses, exact source/build configuration and corresponding-source obligations. The inventory and generic upstream links do not satisfy this. Current collected Qt metadata lacks complete license files. Include exact FFmpeg configuration and codec dependencies.
2. Verify replacing/rebuilding interface-compatible Qt/FFmpeg libraries on both target platforms. Provide all required texts/source/build materials alongside the download and record an evidence-backed distribution decision. Preserve the rights granted by dependency licenses.
3. Complete real Windows executable/audio/permission acceptance. Continue the documented browser/service acceptance matrix. Decide unsigned experimental release labeling, signing/update policy and support expectations; do not claim production readiness.
4. Obtain an eligible GitHub PR approval and passing required checks, merge normally, then tag the reviewed main commit. Do not weaken protections, self-approve or release a feature branch to bypass them.

## Library replacement and recovery

Installations retain complete shared-library folders under the personal data directory's `app/releases/`. `installation.json` selects the current executable; existing shortcuts target a specific complete release. New installs are verified before selection, and previous/interrupted versions remain on disk. No automatic cleanup/uninstaller removes them. Keep media, state and pairing outside these folders.

Installed payload hashes are checked during installation, not on launch. A user may replace compatible LGPL libraries in their installed version without a runtime integrity block. For a rebuilt payload, regenerate its manifest with `adreplacer.payload.write_manifest`, then build the thin installer using the public build source. Full replacement/rebuild acceptance and component-specific instructions remain part of the pending native audit. Do not use modified/unverified libraries from an unknown source.

## Final manual release procedure

After the gates above pass, build from the reviewed tag in clean target-platform environments. Re-run packaged acceptance outside the repository and validate the thin Setup itself. Record component/source evidence and hashes. Inspect both payload and bootstrap, companion archives and notices for media, pairing, state, credentials and private paths. Verify that the release's source commit, checksums and component sources match the artifacts.

Prepare the GitHub release with Setup executables, payload ZIPs, companion ZIPs, SHA256SUMS, required dependency/source/replacement materials and an honest validation/unsigned warning. Use the user-authorized manual publication action; do not introduce a privileged automatic release workflow. Re-download and verify the published bytes. Do not upload the local build environment, installed companion copies or documentaries.
