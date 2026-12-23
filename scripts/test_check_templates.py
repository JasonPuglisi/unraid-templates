import unittest
from unittest.mock import call, patch
import xml.etree.ElementTree as ET

import check_templates as checker

DOCKERFILE = 'VOLUME ["/app/content/user", "/app/data"]'
EXAMPLE = '[webhook]\n# port = 8080'


class CheckTemplate(unittest.TestCase):
  def setUp(self):
    self.template = ET.parse(checker.ROOT / 'e-note-ion.xml').getroot()

  def problems(self):
    return checker.check(self.template, DOCKERFILE, EXAMPLE)

  def test_valid(self):
    self.assertEqual([], self.problems())

  def test_required_fields(self):
    for field, value in [('Privileged', 'true'), ('Repository', 'wrong'), ('TemplateURL', 'wrong')]:
      with self.subTest(field=field):
        element = self.template.find(field)
        old = element.text
        element.text = value
        self.assertIn(field, self.problems()[0])
        element.text = old

  def test_mount_and_port_modes(self):
    for target, mode in [('8080', 'udp'), ('/app/data', 'ro'), ('/app/config.toml', 'ro')]:
      with self.subTest(target=target):
        config = self.template.find(f"Config[@Target='{target}']")
        old = config.get('Mode')
        config.set('Mode', mode)
        self.assertIn(target, self.problems()[0])
        config.set('Mode', old)

  def test_duplicate_target(self):
    self.template.append(self.template.find('Config'))
    self.assertIn('duplicate Target', self.problems()[0])

  @patch.object(checker, 'fetch', side_effect=['{"tag_name":"v1.2.3"}', DOCKERFILE, EXAMPLE])
  def test_both_files_from_one_release(self, fetch):
    self.assertEqual(checker.read_sources(), [DOCKERFILE, EXAMPLE])
    base = 'https://raw.githubusercontent.com/JasonPuglisi/e-note-ion/refs/tags/v1.2.3/'
    self.assertEqual(fetch.call_args_list, [
      call('https://api.github.com/repos/JasonPuglisi/e-note-ion/releases/latest'),
      call(base + 'Dockerfile'),
      call(base + 'config.example.toml'),
    ])
