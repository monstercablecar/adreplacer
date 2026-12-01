"""Include runtime assets in wheels without packaging personal media or pairing data."""
from pathlib import Path
import shutil
from setuptools import setup
from setuptools.command.build_py import build_py

class BuildPy(build_py):
    def run(self):
        super().run()
        root=Path(__file__).parent
        target=Path(self.build_lib)/'adreplacer'/'_resources'
        if target.exists():shutil.rmtree(target)
        names=('background.js','input.js','content.js','sites.js','overlay.html','overlay.js','overlay.css','options.html','options.js','options.css','manifest.json')
        for browser in ('chromium','firefox'):
            source=root/'browser'/browser
            if (source/'local-pairing.json').exists():raise RuntimeError('Refusing to package pairing credentials')
            dest=target/'browser'/browser;dest.mkdir(parents=True,exist_ok=True)
            for name in names:shutil.copy2(source/name,dest/name)
        (target/'catalog').mkdir(parents=True,exist_ok=True)
        shutil.copy2(root/'catalog/hubble.json',target/'catalog/hubble.json')
        DOCUMENTATION=('ARCHITECTURE.md','AGENT-HANDOFF.md','MANUAL-TESTING.md','RELEASE-CHECKLIST.md','SITE-SUPPORT.md','INSTALLER.md','BUILDING.md','DOWNLOAD-RELEASE.md','SOURCING.md','PREPARATION-AUDIT.md','VALIDATION.md')
        (target/'docs').mkdir(parents=True,exist_ok=True)
        for name in DOCUMENTATION:
            shutil.copy2(root/'docs'/name,target/'docs'/name)
        for name in ('AGENTS.md','LICENSE','THIRD_PARTY_NOTICES.md','CONTRIBUTING.md','SECURITY.md'):
            shutil.copy2(root/name,target/name)

setup(cmdclass={'build_py':BuildPy})
