#!/usr/bin/env python3
"""Attach this local package to one or more Unity projects; never reads session data."""
import json, shutil, sys
from pathlib import Path
package = Path(__file__).resolve().parent
for arg in sys.argv[1:]:
    manifest = Path(arg).resolve() / 'Packages/manifest.json'
    data = json.loads(manifest.read_text())
    backup = manifest.with_name('manifest.before-shared-session.json')
    if not backup.exists(): shutil.copy2(manifest, backup)
    data.setdefault('dependencies', {})['dev.veole.shared-vrc-session'] = 'file:' + str(package)
    manifest.write_text(json.dumps(data, indent=2) + '\n')
    print('Attached shared session:', manifest.parent.parent.name)
