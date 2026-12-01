"""Build unpacked Chromium and Firefox companions from shared source. No credentials bundled."""
import json
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]
sites=['www.primevideo.com','primevideo.com','www.youtube.com','play.hbomax.com','www.hbomax.com','play.max.com','www.max.com','www.hulu.com','www.peacocktv.com','www.paramountplus.com','tubitv.com','www.tubitv.com']
matches=['https://'+host+'/*' for host in sites]+['https://www.amazon.com/gp/video/*','https://app.plex.tv/desktop/*']
resource_matches=['https://'+host+'/*' for host in sites]+['https://www.amazon.com/*','https://app.plex.tv/*']
base=dict(manifest_version=3,name='Adreplacer Companion',version='0.6.1',description='Offline documentary overlays during video ads. No ad blocking rules.',
          permissions=['storage'],host_permissions=['http://127.0.0.1/*']+matches,
          content_scripts=[dict(matches=matches,js=['sites.js','content.js'],run_at='document_idle')],
          web_accessible_resources=[dict(resources=['overlay.html','overlay.js','overlay.css'],matches=resource_matches)],
          options_ui=dict(page='options.html',open_in_tab=True),action=dict(default_title='Adreplacer settings'),
          content_security_policy=dict(extension_pages="script-src 'self'; object-src 'none'; connect-src 'self' http://127.0.0.1:38765; media-src http://127.0.0.1:38765"))
for browser_name in ('chromium','firefox'):
    target=ROOT/'browser'/browser_name;target.mkdir(exist_ok=True)
    names=('background.js','input.js','content.js','sites.js','overlay.html','overlay.js','overlay.css','options.html','options.js','options.css')
    if (ROOT/'browser'/'common'/'local-pairing.json').exists() or (target/'local-pairing.json').exists():raise RuntimeError('Pairing seeds must never enter source/release directories')
    for name in names:shutil.copy2(ROOT/'browser'/'common'/name,target/name)
    manifest=base.copy()
    manifest['background']={'service_worker':'background.js'} if browser_name=='chromium' else {'scripts':['sites.js','input.js','background.js']}
    if browser_name=='chromium':
        manifest['permissions']=['storage','debugger'];manifest['minimum_chrome_version']='118'
    if browser_name=='firefox':manifest['browser_specific_settings']={'gecko':{'id':'adreplacer@local.invalid','strict_min_version':'128.0','data_collection_permissions':{'required':['none']}}}
    (target/'manifest.json').write_text(json.dumps(manifest,indent=2))
print('Built browser/chromium (Chrome, Brave, Edge) and browser/firefox')
