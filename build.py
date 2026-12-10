#!/usr/bin/env python3
"""
Builds the Maybe Panic repository for Kodi 21+.

    python build.py [--una PATH] [--uno PATH]

One feed per Kodi version, as in Don't Panic: the repository add-on's <dir> entries send Kodi 21 to
zips/ and Kodi 22 to piers/zips/. Each feed's skins come from its own source folder (addons/ and
piers/addons/), under the same add-on IDs but their own version lines (Kodi 22's start at 22.0.0).

Zips every add-on in a feed's source folder into its zips/<id>/<id>-<version>.zip, plus Una and Plex Uno
from their git checkouts (--una, --uno: the committed HEAD, not the working tree) into zips/. The
repository add-on, Una and Plex Uno are the same in every feed: their zips in zips/ are copied into the
other feeds as they are. Then each feed's addons.xml and its .md5 are rewritten from every zip there - so older versions
stay listed, and installable, until their zips are deleted.

A version that's already published isn't rebuilt: if the add-on changed, its version has to be
bumped first, or Kodi would never offer the change.
"""
import argparse
import hashlib
import io
import os
import re
import subprocess
import sys
import tarfile
import zipfile
from xml.etree import ElementTree

ROOT = os.path.dirname(os.path.abspath(__file__))
ADDONS = os.path.join(ROOT, 'addons')
ZIPS = os.path.join(ROOT, 'zips')
# (source folder, zips folder) per feed; the first is Kodi 21's, and the one the shared add-ons are built in
FEEDS = [(ADDONS, ZIPS),
         (os.path.join(ROOT, 'piers', 'addons'), os.path.join(ROOT, 'piers', 'zips'))]
# the same in every feed
SHARED = ('repository.maybepanic', 'script.una', 'script.plexmod-uno')

# never shipped, wherever they turn up
SKIP_NAMES = {'.git', '.gitignore', '.gitattributes', '.github', '.idea', '.vscode', '__pycache__',
              '.pytest_cache', 'Thumbs.db', '.DS_Store'}
SKIP_SUFFIXES = ('.pyc', '.pyo')
# Una's and Plex Uno's development-only files
UNO_SKIP_TOP = {'tests', 'docs', 'pytest.ini'}


def shipped(rel_path):
    parts = rel_path.replace('\\', '/').split('/')
    return not any(p in SKIP_NAMES for p in parts) and not rel_path.endswith(SKIP_SUFFIXES)


def folder_files(folder):
    """(path in the add-on, bytes) for an add-on folder in addons/"""
    for parent, dirs, names in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_NAMES)
        for name in sorted(names):
            full = os.path.join(parent, name)
            rel = os.path.relpath(full, folder).replace('\\', '/')
            if shipped(rel):
                with open(full, 'rb') as f:
                    yield rel, f.read()


def git_files(checkout):
    """(path in the add-on, bytes) for a git checkout's HEAD"""
    dirty = subprocess.run(['git', '-C', checkout, 'status', '--porcelain', '--untracked-files=no'],
                           capture_output=True, text=True, check=True).stdout.strip()
    if dirty:
        print('  note: {} has uncommitted changes; building its HEAD without them'.format(checkout))
    head = subprocess.run(['git', '-C', checkout, 'log', '-1', '--format=%h %s'],
                          capture_output=True, text=True, check=True).stdout.strip()
    print('  from {}'.format(head))
    # the files as committed: core.autocrlf=true (Git for Windows' default) would give them CRLF
    tar = subprocess.run(['git', '-c', 'core.autocrlf=false', '-C', checkout, 'archive', '--format=tar', 'HEAD'],
                         capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        for member in t.getmembers():
            if not member.isfile():
                continue
            if member.name.split('/')[0] in UNO_SKIP_TOP or not shipped(member.name):
                continue
            yield member.name, t.extractfile(member).read()


def addon_info(addon_xml):
    root = ElementTree.fromstring(addon_xml)
    return root.get('id'), root.get('version')


def build(files, zips, require_id=None):
    files = sorted(files)
    addon_xml = dict(files).get('addon.xml')
    if addon_xml is None:
        raise SystemExit('  no addon.xml')
    addon_id, version = addon_info(addon_xml)
    if require_id and addon_id != require_id:
        # e.g. a commit from before the rename: published here, it would shadow the stock add-on
        raise SystemExit('  addon.xml says {}, not {}'.format(addon_id, require_id))
    target = os.path.join(zips, addon_id, '{}-{}.zip'.format(addon_id, version))

    if os.path.exists(target):
        with zipfile.ZipFile(target) as z:
            published = {i.filename: i.CRC for i in z.infolist() if not i.is_dir()}
        current = {'{}/{}'.format(addon_id, rel): zipfile.crc32(data) for rel, data in files}
        if published == current:
            print('  {} {}: unchanged'.format(addon_id, version))
            return
        raise SystemExit('  {} {} is already published with different contents: bump its version in '
                         'addon.xml first'.format(addon_id, version))

    os.makedirs(os.path.dirname(target), exist_ok=True)
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
        for rel, data in files:
            z.writestr('{}/{}'.format(addon_id, rel), data)
    print('  {} {}: built ({} files)'.format(addon_id, version, len(files)))


def version_key(version):
    # good enough to put the newest of one add-on's versions first in addons.xml; Kodi sorts for itself
    return [(0, int(p), '') if p.isdigit() else (1, 0, p) for p in re.split(r'[.\-~+]', version)]


def mirror_shared(src, dst):
    """copy the shared add-ons' zips from one feed's zips folder into another's"""
    for addon_id in SHARED:
        folder = os.path.join(src, addon_id)
        if not os.path.isdir(folder):
            # not built yet
            continue
        for name in sorted(os.listdir(folder)):
            if not name.endswith('.zip'):
                continue
            with open(os.path.join(folder, name), 'rb') as f:
                data = f.read()
            target = os.path.join(dst, addon_id, name)
            if os.path.exists(target):
                with open(target, 'rb') as f:
                    if f.read() != data:
                        raise SystemExit('  {} differs between {} and {}'.format(name, src, dst))
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, 'wb') as f:
                f.write(data)
            print('  {}: copied'.format(name))


def write_index(zips):
    """addons.xml and .md5 from every zip in a zips folder, plus each add-on's metadata beside its zips"""
    entries = []
    for addon_id in sorted(os.listdir(zips)):
        folder = os.path.join(zips, addon_id)
        if not os.path.isdir(folder):
            continue
        versions = []
        for name in os.listdir(folder):
            if not name.endswith('.zip'):
                continue
            with zipfile.ZipFile(os.path.join(folder, name)) as z:
                xml = z.read('{}/addon.xml'.format(addon_id)).decode('utf-8')
            versions.append((addon_info(xml.encode('utf-8'))[1], name, xml))
        versions.sort(key=lambda v: version_key(v[0]), reverse=True)

        # Kodi shows the newest version's icon and fanart from here, before anything is installed
        newest = os.path.join(folder, versions[0][1])
        with zipfile.ZipFile(newest) as z:
            assets = ['addon.xml'] + [el.text for el in ElementTree.fromstring(
                z.read('{}/addon.xml'.format(addon_id))).iter() if el.tag in ('icon', 'fanart') and el.text]
            for asset in assets:
                data = z.read('{}/{}'.format(addon_id, asset))
                out = os.path.join(folder, asset)
                os.makedirs(os.path.dirname(out), exist_ok=True)
                with open(out, 'wb') as f:
                    f.write(data)

        for _, _, xml in versions:
            xml = re.sub(r'^\s*<\?xml[^>]*\?>\s*', '', xml).replace('\r\n', '\n').strip()
            entries.append(xml)

    text = '<?xml version="1.0" encoding="UTF-8"?>\n<addons>\n' + '\n\n'.join(entries) + '\n</addons>\n'
    data = text.encode('utf-8')
    with open(os.path.join(zips, 'addons.xml'), 'wb') as f:
        f.write(data)
    with open(os.path.join(zips, 'addons.xml.md5'), 'wb') as f:
        f.write(hashlib.md5(data).hexdigest().encode('ascii'))
    print('{}: {} entries'.format(os.path.relpath(os.path.join(zips, 'addons.xml'), ROOT), len(entries)))


REPO_ID = 'repository.maybepanic'
PAGE = '''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Maybe Panic</title>
<style>
body {{ margin: 0; padding: 48px 16px; background: #1a232d; color: #e6e9ec; font: 16px/1.5 sans-serif; text-align: center; }}
a {{ display: inline-block; margin-top: 16px; padding: 12px 20px; border-radius: 6px; background: #e5a00d; color: #1a232d; font-weight: bold; text-decoration: none; }}
</style>
</head>
<body>
<h1>Maybe Panic</h1>
<p>Kodi 21+ repository for Una and its skins, and Plex Uno</p>
<a href="{zip}">{zip}</a>
</body>
</html>
'''


def write_site():
    """
    The GitHub Pages root: the newest repository zip, and a page linking it. Added as a file source in Kodi,
    the page lists the zip for "Install from zip file", as pm4k.eu does for Don't Panic.
    """
    folder = os.path.join(ZIPS, REPO_ID)
    newest = max((n for n in os.listdir(folder) if n.endswith('.zip')),
                 key=lambda n: version_key(n[len(REPO_ID) + 1:-4]))
    for name in os.listdir(ROOT):
        if name.startswith(REPO_ID + '-') and name.endswith('.zip') and name != newest:
            os.remove(os.path.join(ROOT, name))
    with open(os.path.join(folder, newest), 'rb') as src, open(os.path.join(ROOT, newest), 'wb') as dst:
        dst.write(src.read())
    with open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(PAGE.format(zip=newest))
    print('index.html: {}'.format(newest))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--una', metavar='PATH', help="Una's git checkout (script.una)")
    parser.add_argument('--uno', metavar='PATH', help="Plex Uno's git checkout (script.plexmod-uno)")
    args = parser.parse_args()

    for i, (addons, zips) in enumerate(FEEDS):
        print('== {}'.format(os.path.relpath(zips, ROOT)))
        os.makedirs(zips, exist_ok=True)
        for name in sorted(os.listdir(addons)):
            folder = os.path.join(addons, name)
            if os.path.isfile(os.path.join(folder, 'addon.xml')):
                if i and name in SHARED:
                    raise SystemExit('  {} is shared: its source belongs in {} only'.format(name, ADDONS))
                print(name)
                build(folder_files(folder), zips)
        if i == 0 and args.una:
            print(os.path.basename(os.path.normpath(args.una)))
            build(git_files(args.una), zips, require_id='script.una')
        if i == 0 and args.uno:
            print(os.path.basename(os.path.normpath(args.uno)))
            build(git_files(args.uno), zips, require_id='script.plexmod-uno')
        if i:
            mirror_shared(ZIPS, zips)
        write_index(zips)
    write_site()


if __name__ == '__main__':
    sys.exit(main())
