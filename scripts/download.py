"""Explicitly download the reviewed catalog; never runs when the app starts."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen, Request
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(); p.add_argument('--limit',type=int,default=40); p.add_argument('--max-gb',type=float,default=6)
    args=p.parse_args(); media=ROOT/'media'; media.mkdir(exist_ok=True)
    catalog=json.loads((ROOT/'catalog'/'hubble.json').read_text())[:max(0,args.limit)]
    completed=[]; used=0
    for e in catalog:
        url=e['download']; parts=urlsplit(url)
        if parts.scheme!='https' or parts.hostname!='cdn.esahubble.org': raise ValueError('Unexpected download host')
        name=e['file']
        if Path(name).name!=name: raise ValueError('Unsafe media filename')
        dest=media/name; partial=dest.with_suffix('.part')
        try:
            if not dest.exists():
                with urlopen(Request(url,headers={'User-Agent':'Adreplacer/0.1'}),timeout=60) as response, partial.open('wb') as out:
                    if urlsplit(response.url).hostname!='cdn.esahubble.org': raise ValueError('Unexpected redirect')
                    while chunk:=response.read(1024*1024):
                        used+=len(chunk)
                        if used>args.max_gb*1_000_000_000: raise RuntimeError('Download budget reached')
                        out.write(chunk)
                partial.replace(dest)
            with dest.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
            completed.append({**e,'sha256':digest})
            tmp=media/'library.tmp'; tmp.write_text(json.dumps(completed,indent=2,ensure_ascii=False)); tmp.replace(media/'library.json')
            print(f"{len(completed)}/{len(catalog)}: {e['title']} ({dest.stat().st_size//1_000_000} MB)",flush=True)
        except Exception as error:
            partial.unlink(missing_ok=True)
            print(f"Stopped: {error}",flush=True); raise
if __name__=='__main__': main()
