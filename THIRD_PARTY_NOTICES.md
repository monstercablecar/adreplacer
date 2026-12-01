# Third-party components

PolyForm Noncommercial 1.0.0 covers original Adreplacer source only. Documentaries retain their individual licenses and credits; no film is included in source or executables. No external extension source has been copied into this project.

| Component | Role | Upstream license information |
| --- | --- | --- |
| Python | Runtime | https://docs.python.org/3/license.html |
| Qt / PySide6 / shiboken6 | Interface, media, IPC | https://doc.qt.io/qtforpython-6/licenses.html |
| Qt multimedia / FFmpeg | Media decoding | https://doc.qt.io/qt-6/qtmultimedia-index.html and https://ffmpeg.org/legal.html |
| Pillow | Image handling | https://github.com/python-pillow/Pillow/blob/main/LICENSE |
| pytesseract | Optional OCR wrapper | https://github.com/madmaze/pytesseract/blob/master/LICENSE |
| PyAutoGUI and its helpers | Legacy X11/Windows input | https://github.com/asweigart/pyautogui |
| pycaw / comtypes | Windows audio integration | https://github.com/AndreMiras/pycaw and https://github.com/enthought/comtypes |
| PyInstaller | Executable packaging | https://pyinstaller.org/en/stable/license.html |

Builds collect available installed-package license texts and metadata in third_party_licenses. Some upstream Qt wheels in the current environment do not include license files in their package metadata. This collection is an inventory, not a claim of complete compliance. Before public binary distribution, verify exact bundled native libraries, applicable license texts, source/relinking requirements, and corresponding-source availability. Public binary publication is blocked until that work is complete. Source-only GitHub publication is a separate gate.

Installer 0.6.1 candidates retain dynamically loaded libraries as separate installed files and include a file/hash manifest plus an actual native-dependency inventory. This improves auditability; it does **not** complete the audit. The thin self-extractor has a separate PyInstaller/Python runtime that must also be included in distribution analysis. Original project licensing does not restrict rights granted by third-party licenses, including modification of LGPL-covered libraries and reverse engineering to debug those modifications. A source link or inventory alone is not proof of corresponding-source/build compliance. Do not publish either installer or payload ZIP until the exact target artifacts clear DOWNLOAD-RELEASE.md.
