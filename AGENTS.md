# Unraid templates

Templates that Unraid's Community Applications store reads straight from `main`, so **merging publishes them.**

- `e-note-ion.xml` mirrors the volumes, port and mount paths of [e-note-ion](https://github.com/JasonPuglisi/e-note-ion)'s
  Docker image. Any change to those needs one here too.
- Run `python3 -B -m unittest discover -s scripts` and check against the latest release with
  `python3 scripts/check_templates.py`. Pass the path to a local e-note-ion checkout to test unreleased
  changes. CI runs it weekly as well, to catch changes on that side.
- **Never change a published `Target`.** Existing installs keep their old mapping and lose sight of their data. Change
  `Default` with care too: it only affects new installs.
- Descriptions are what people see in the Unraid UI. Say what the setting does and what happens if it's left blank.
- Dependabot's patch and minor updates to the workflows merge themselves once a month.
- Open work is in [GitHub Issues](https://github.com/JasonPuglisi/unraid-templates/issues).
