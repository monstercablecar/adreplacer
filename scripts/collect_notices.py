"""Inventory build-environment packages and retain available upstream license files."""
import importlib.metadata
import json
from pathlib import Path

def collect(target):
    target=Path(target);target.mkdir(parents=True,exist_ok=True)
    inventory=[]
    for dist in sorted(importlib.metadata.distributions(),key=lambda d:d.metadata['Name'].lower()):
        name=dist.metadata['Name'];files=[]
        for path in dist.files or []:
            if not any(word in path.name.lower() for word in ('license','copying','notice')):continue
            source=Path(dist.locate_file(path))
            if not source.is_file() or source.stat().st_size>1024*1024:continue
            dest=target/name/str(path).replace('..','_').replace('\\','/').lstrip('/')
            dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(source.read_bytes());files.append(str(dest.relative_to(target)))
        inventory.append({'name':name,'version':dist.version,'license':dist.metadata.get('License-Expression') or dist.metadata.get('License'),'files':files})
    (target/'inventory.json').write_text(json.dumps(inventory,indent=2))
    return inventory
