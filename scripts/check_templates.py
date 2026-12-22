"""Check that each template still matches the project it installs.

A volume the image declares but the template leaves out becomes an anonymous
one, which Unraid throws away on every update.

Usage: python3 scripts/check_templates.py [path to a local e-note-ion checkout]
"""

import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).parent.parent
SOURCE = 'https://raw.githubusercontent.com/JasonPuglisi/e-note-ion/main/'


def read(name: str) -> str:
  if len(sys.argv) > 1:
    return (Path(sys.argv[1]) / name).read_text()
  with urllib.request.urlopen(SOURCE + name, timeout=30) as response:
    return response.read().decode()


def main() -> int:
  problems = []
  for path in sorted(ROOT.glob('*.xml')):
    ET.parse(path)  # raises if it isn't valid XML

  configs = {c.get('Target'): c for c in ET.parse(ROOT / 'e-note-ion.xml').getroot().iter('Config')}
  paths = {target for target, c in configs.items() if c.get('Type') == 'Path'}
  ports = {target for target, c in configs.items() if c.get('Type') == 'Port'}

  volumes = re.search(r'^VOLUME (\[.*\])$', read('Dockerfile'), re.MULTILINE)
  if volumes is None:
    problems.append('no VOLUME line found in the Dockerfile: update this check')
  else:
    # The config file is a mount too, but a single file can't be a VOLUME
    expected = {*json.loads(volumes[1]), '/app/config.toml'}
    problems += [f'missing path: {p}' for p in sorted(expected - paths)]
    problems += [f'path not in the image: {p}' for p in sorted(paths - expected)]

  config = configs.get('/app/config.toml')
  if config is not None and config.get('Mode') != 'rw':
    problems.append('/app/config.toml must be rw: the scheduler saves login tokens to it')

  port = re.search(r'^\s*#?\s*port\s*=\s*(\d+)', read('config.example.toml').split('[webhook]', 1)[-1], re.MULTILINE)
  if port is None:
    problems.append('no webhook port found in config.example.toml: update this check')
  elif ports != {port[1]}:
    problems.append(f'ports are {sorted(ports)}, but the webhook listens on {port[1]}')

  for problem in problems:
    print(f'e-note-ion.xml: {problem}')
  if not problems:
    print('Templates match.')
  return bool(problems)


if __name__ == '__main__':
  sys.exit(main())
