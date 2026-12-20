"""Check release layout, reproducibility, listing hashes and version immutability."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import zipfile

root = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('build_release', root / 'scripts/build_release.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
manifest = json.loads((root / 'package.json').read_text())

with tempfile.TemporaryDirectory(prefix='shared-login-release-') as folder:
    folder = Path(folder)
    listing = folder / 'index.json'
    first = builder.build(folder / 'one', listing, 'v' + manifest['version'])
    second = builder.build(folder / 'two', listing, 'v' + manifest['version'])
    assert first.read_bytes() == second.read_bytes(), 'Archive is not reproducible'
    with zipfile.ZipFile(first) as archive:
        assert json.loads(archive.read('package.json')) == manifest
        assert any(n.endswith('SharedSession.cs') for n in archive.namelist())
        for name in archive.namelist():
            assert name.startswith('Editor/') or name == 'Editor.meta' or name.removesuffix('.meta') in builder.PACKAGE_FILES, name
            assert not name.startswith('/') and '..' not in Path(name).parts
    data = json.loads(listing.read_text())
    versions = data['packages'][manifest['name']]['versions']
    assert versions[manifest['version']]['zipSHA256'] == hashlib.sha256(first.read_bytes()).hexdigest()
    versions['0.0.1'] = {'name': manifest['name'], 'version': '0.0.1'}
    listing.write_text(json.dumps(data))
    builder.build(folder / 'three', listing)
    assert '0.0.1' in json.loads(listing.read_text())['packages'][manifest['name']]['versions']
    versions[manifest['version']]['zipSHA256'] = 'incorrect'
    listing.write_text(json.dumps(data))
    try:
        builder.build(folder / 'four', listing)
        raise AssertionError('Changed version was silently replaced')
    except ValueError:
        pass
    try:
        builder.build(folder / 'five', listing, 'v999.0.0')
        raise AssertionError('Incorrect tag was accepted')
    except ValueError:
        pass
print('PASS: archive layout, reproducibility, hashes, version preservation, immutable versions, tag validation')
