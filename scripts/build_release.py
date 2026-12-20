#!/usr/bin/env python3
"""Build a reproducible, allowlisted VPM archive and update a versioned listing."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parent.parent
REPO = '3louRolTon/vrchat-sdk-shared-login'
LISTING_URL = f'https://raw.githubusercontent.com/{REPO}/main/index.json'
PACKAGE_FILES = ('package.json', 'README.md', 'LICENSE', 'CHANGELOG.md')


def package_paths():
    result = []
    for name in PACKAGE_FILES:
        path = ROOT / name
        if not path.is_file():
            raise ValueError(f'Missing package file: {name}')
        result.append(path)
        if Path(str(path) + '.meta').is_file():
            result.append(Path(str(path) + '.meta'))
    result.append(ROOT / 'Editor.meta')
    result.extend(sorted((ROOT / 'Editor').rglob('*')))
    for path in result:
        if path.is_symlink():
            raise ValueError(f'Symlink not allowed: {path.name}')
        if path.is_file():
            yield path


def build(output, listing, tag=None):
    manifest = json.loads((ROOT / 'package.json').read_text())
    name, version = manifest['name'], manifest['version']
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', version):
        raise ValueError('Expected a stable semantic version')
    if tag is not None and tag != f'v{version}':
        raise ValueError(f'Tag {tag} does not match package version {version}')
    archive_name = f'{name}-{version}.zip'
    release_url = f'https://github.com/{REPO}/releases/download/v{version}/{archive_name}'
    if manifest.get('url') != release_url:
        raise ValueError('package.json url does not match the release asset URL')
    output.mkdir(parents=True, exist_ok=True)
    archive = output / archive_name
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as target:
        for path in sorted(package_paths()):
            relative = path.relative_to(ROOT).as_posix()
            info = zipfile.ZipInfo(relative, date_time=(2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            target.writestr(info, path.read_bytes(), compresslevel=9)
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    release_manifest = dict(manifest, zipSHA256=checksum)
    (output / 'package.json').write_text(json.dumps(manifest, indent=2) + '\n')
    (output / 'SHA256SUMS').write_text(f'{checksum}  {archive_name}\n')
    data = json.loads(listing.read_text()) if listing.exists() else {
        'name': 'VRChat SDK Shared Login',
        'id': 'dev.veole.shared-vrc-session.listing',
        'url': LISTING_URL,
        'author': '3louRolTon',
        'packages': {},
    }
    if data['url'] != LISTING_URL:
        raise ValueError('Unexpected listing URL')
    versions = data['packages'].setdefault(name, {'versions': {}})['versions']
    if version in versions and versions[version] != release_manifest:
        raise ValueError('Refusing to replace an already listed version with different content')
    versions[version] = release_manifest
    listing.write_text(json.dumps(data, indent=2) + '\n')
    print(f'Built {archive_name}; listing includes {len(versions)} version(s).')
    return archive


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    parser.add_argument('--listing', type=Path, default=ROOT / 'index.json')
    parser.add_argument('--tag')
    args = parser.parse_args()
    build(args.output, args.listing, args.tag)
