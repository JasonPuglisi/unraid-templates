"""Check that each template still matches the project it installs.

A volume the image declares but the template leaves out becomes an anonymous
one, which Unraid throws away on every update.

Usage: python3 scripts/check_templates.py [path to a local e-note-ion checkout]
"""

import json
import re
import sys
import urllib.request
from urllib.parse import quote
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).parent.parent
REPO = 'JasonPuglisi/e-note-ion'


def fetch(url: str) -> str:
  with urllib.request.urlopen(url, timeout=30) as response:
    return response.read().decode()


def read_sources(local=None):
  files = ('Dockerfile', 'config.example.toml')
  if local:
    return [(Path(local) / name).read_text() for name in files]
  # Resolve once so both files describe the same published image.
  release = json.loads(fetch(f'https://api.github.com/repos/{REPO}/releases/latest'))
  tag = quote(release['tag_name'], safe='')
  print(f'Checking {REPO} release {tag}')
  return [fetch(f'https://raw.githubusercontent.com/{REPO}/refs/tags/{tag}/{name}') for name in files]


def check(template, dockerfile: str, example: str):
  problems = []
  for field, expected in {
    'Privileged': 'false',
    'Repository': f'ghcr.io/{REPO.lower()}',
    'TemplateURL': 'https://raw.githubusercontent.com/JasonPuglisi/unraid-templates/main/e-note-ion.xml',
  }.items():
    if template.findtext(field) != expected:
      problems.append(f'{field} must be {expected}')

  configs = {}
  for c in template.iter('Config'):
    target = c.get('Target')
    if not target:
      problems.append('missing Target')
      continue
    if target in configs:
      problems.append(f'duplicate Target: {target}')
    configs[target] = c
    if c.get('Type') == 'Port' and c.get('Mode') != 'tcp':
      problems.append(f'port {target} must use tcp')
    if target in ('/app/data', '/app/config.toml') and c.get('Mode') != 'rw':
      problems.append(f'{target} must be rw')

  paths = {target for target, c in configs.items() if c.get('Type') == 'Path'}
  ports = {target for target, c in configs.items() if c.get('Type') == 'Port'}

  volumes = re.search(r'^VOLUME (\[.*\])$', dockerfile, re.MULTILINE)
  if volumes is None:
    problems.append('no VOLUME line found in the Dockerfile: update this check')
  else:
    # The config file is a mount too, but a single file can't be a VOLUME
    expected = {*json.loads(volumes[1]), '/app/config.toml'}
    problems += [f'missing path: {p}' for p in sorted(expected - paths)]
    problems += [f'path not in the image: {p}' for p in sorted(paths - expected)]

  port = re.search(r'^\s*#?\s*port\s*=\s*(\d+)', example.partition('[webhook]')[2], re.MULTILINE)
  if port is None:
    problems.append('no webhook port found in config.example.toml: update this check')
  elif ports != {port[1]}:
    problems.append(f'ports are {sorted(ports)}, but the webhook listens on {port[1]}')

  return problems


def main() -> int:
  for path in sorted(ROOT.glob('*.xml')):
    ET.parse(path)  # raises if it isn't valid XML
  template = ET.parse(ROOT / 'e-note-ion.xml').getroot()
  problems = check(template, *read_sources(sys.argv[1] if len(sys.argv) > 1 else None))
  for problem in problems:
    print(f'e-note-ion.xml: {problem}')
  if not problems:
    print('Templates match.')
  return bool(problems)


if __name__ == '__main__':
  sys.exit(main())
