"""Build a 40-film catalog from official pages. Network use is explicit."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
from urllib.request import urlopen, Request
from bs4 import BeautifulSoup
ROOT = Path(__file__).resolve().parents[1]

def get(url):
    with urlopen(Request(url, headers={'User-Agent':'Adreplacer/0.1 (local documentary catalog)'}), timeout=45) as r:
        return r.read()

def entry(pair):
    url, title = pair
    soup = BeautifulSoup(get(url), 'html.parser')
    links = [a['href'] for a in soup.select('a[href]') if '/medium_podcast/' in a['href'] and a['href'].endswith(('.mp4', '.m4v'))]
    if not links: return None
    text=soup.get_text(' ', strip=True)
    credit=text.split('Credit:',1)[1].split('Usage of ESA/Hubble',1)[0].strip()
    if not credit: raise ValueError('Missing credit: '+url)
    ident=url.rstrip('/').rsplit('/',1)[1]
    return dict(id=ident, title=title, source=url, download=links[0], file=links[0].rsplit('/',1)[1],
                license='CC BY 4.0', license_url='https://creativecommons.org/licenses/by/4.0/',
                rights_source='https://esahubble.org/copyright/', credit=credit, topic='Space & discovery',
                format='Short documentary', checked='2026-11-25')

def main():
    candidates={}
    for page in (1,2,3):
        url='https://esahubble.org/videos/archive/category/hubblecast/' + (f'page/{page}/' if page>1 else '')
        soup=BeautifulSoup(get(url),'html.parser')
        for a in soup.select('a[href]'):
            title=a.get_text(' ',strip=True); href=a['href']
            if title.startswith('Hubblecast ') and 'Light' not in title and 'Artistic' not in title and href.startswith('/videos/'):
                candidates['https://esahubble.org'+href]=title
        if len(candidates)>=65: break
    with ThreadPoolExecutor(max_workers=4) as pool:
        entries=[e for e in pool.map(entry,list(candidates.items())) if e]
    existing_path = ROOT/'catalog'/'hubble.json'
    existing = json.loads(existing_path.read_text()) if existing_path.exists() else []
    known = {e['id'] for e in existing}
    entries = (existing + [e for e in entries if e['id'] not in known])[:40]
    (ROOT/'catalog'/'hubble.json').write_text(json.dumps(entries,indent=2,ensure_ascii=False))
    print(f'Saved {len(entries)} officially sourced short documentaries', flush=True)
if __name__=='__main__': main()
