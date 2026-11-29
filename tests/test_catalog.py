import json
import os
from pathlib import Path
import tempfile
import unittest
import catalog

class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.previous = Path.cwd()
        self.temporary = tempfile.TemporaryDirectory()
        os.chdir(self.temporary.name)
    def tearDown(self):
        os.chdir(self.previous)
        self.temporary.cleanup()
    def test_shared_images_publish_separately_and_survive_catalog_updates(self):
        image = 'data:image/png;base64,aGVsbG8='
        first, second = {'name':'One'}, {'name':'Two'}
        catalog.assign_icon(first, image)
        self.assertTrue(Path('icons.json').exists())
        self.assertFalse(Path('payloads.json').exists())
        catalog.assign_icon(second, image)
        self.assertEqual(first['icon_key'], second['icon_key'])
        self.assertEqual(len(catalog.load_icons()), 1)
        first['version'] = '2.0'
        catalog.save_catalog([first, second])
        saved = json.loads(Path('payloads.json').read_text())
        self.assertIsInstance(saved, list)
        self.assertEqual(saved[0]['version'], '2.0')
        self.assertTrue(all('icon' not in entry for entry in saved))
        v2 = json.loads(Path('payloads_v2.json').read_text())
        self.assertEqual(v2['name'], 'PS5 Payloads')
        self.assertEqual(v2['icons_url'], 'icons.json')
        self.assertEqual(v2['payloads'][0]['version'], '2.0')
        self.assertTrue(all('icon' not in entry for entry in v2['payloads']))
        self.assertEqual(catalog.payload_icon(first), image)
        first.pop('icon_key'); catalog.save_catalog([first,second])
        self.assertIsNone(catalog.payload_icon(first))
        self.assertEqual(catalog.payload_icon(second), image)
        self.assertEqual(catalog.load_catalog(), [first, second])
    def test_invalid_images_do_not_change_files_or_entries(self):
        for image in ['https://bad.invalid/image.png', 'data:image/png;base64,', 'data:image/png;base64,!bad', 'data:image/png;base64,'+'A'*13000]:
            entry={'name':'One'}
            with self.assertRaises(ValueError):catalog.assign_icon(entry,image)
            self.assertEqual(entry, {'name':'One'})
            self.assertFalse(Path('icons.json').exists())
    def test_load_catalog_handles_wrapped_and_bare_formats(self):
        Path('payloads.json').write_text(json.dumps([{'name': 'One'}]))
        self.assertEqual(catalog.load_catalog(), [{'name': 'One'}])
        Path('payloads.json').unlink()
        Path('payloads_v2.json').write_text(json.dumps({'payloads': [{'name': 'Two'}]}))
        self.assertEqual(catalog.load_catalog(), [{'name': 'Two'}])
    def test_load_catalog_prefers_v2_which_carries_ids(self):
        catalog.save_catalog([{'name': 'One'}])
        self.assertEqual(catalog.load_catalog(), [{'name': 'One', 'id': 'one'}])
    def test_payload_id_matches_payload_manager_slot_slug(self):
        # Expected values come from Payload Manager's slot_slug() in src/slot.c.
        cases = {
            'ps5-disk-space-analyzer': 'ps5-disk-space-analyzer', 'PrefBar': 'prefbar',
            'ps5debug-NG': 'ps5debug-ng', 'Disk Space Analyzer': 'disk-space-analyzer',
            'a..b': 'a.-b', 'a._b': 'a.-b', 'a-.b': 'a-.b', '_a': 'a', '-x-': 'x',
            'v1.0': 'v1.0', 'ąb': 'b', '': 'payload', '...': 'payload', 'a' * 300: 'a' * 127,
        }
        for name, expected in cases.items():
            self.assertEqual(catalog.payload_id(name), expected, name)
    def test_ids_are_derived_in_v2_only_and_survive_renames(self):
        entries = [{'name': 'PrefBar'}, {'name': 'other', 'id': 'custom-id'}]
        catalog.save_catalog(entries)
        v1 = json.loads(Path('payloads.json').read_text())
        v2 = json.loads(Path('payloads_v2.json').read_text())['payloads']
        self.assertTrue(all('id' not in entry for entry in v1))
        self.assertEqual([e['id'] for e in v2], ['prefbar', 'custom-id'])
        loaded = catalog.load_catalog()
        loaded[0]['name'] = 'PrefBar Renamed'
        catalog.save_catalog(loaded)
        self.assertEqual(catalog.load_catalog()[0]['id'], 'prefbar')
    def test_file_names_do_not_follow_renames(self):
        entry = {'id': 'ps5-disk-space-analyzer', 'name': 'ps5-disk-space-analyzer',
                 'filename': 'ps5-disk-space-analyzer_v1.0.1.elf', 'version': 'v1.0.1'}
        self.assertEqual(catalog.filename_stem(entry), 'ps5-disk-space-analyzer')
        entry['name'] = 'Disk Space Analyzer'
        self.assertEqual(catalog.filename_stem(entry), 'ps5-disk-space-analyzer')
        # Existing mixed-case stems stay as they are.
        self.assertEqual(catalog.filename_stem({'id': 'prefbar', 'name': 'PrefBar',
                         'filename': 'PrefBar_v1.2.elf', 'version': 'v1.2'}), 'PrefBar')
        # Unrecognisable or missing file names fall back to the id.
        self.assertEqual(catalog.filename_stem({'id': 'demo', 'name': 'Demo App',
                         'filename': 'odd.elf', 'version': 'v1'}), 'demo')
        self.assertEqual(catalog.filename_stem({'name': 'Demo App'}), 'demo-app')
    def test_legacy_catalog_never_gets_names_with_spaces(self):
        catalog.save_catalog([{'name': 'Demo App', 'filename': 'demo_v1.elf', 'version': 'v1'}])
        self.assertEqual(json.loads(Path('payloads.json').read_text())[0]['name'], 'demo')
    def test_invalid_or_duplicate_ids_are_rejected_before_writing(self):
        for entries in ([{'name': 'A', 'id': 'Not Normalized'}],
                        [{'name': 'PrefBar'}, {'name': 'prefbar'}],
                        [{'name': 'x', 'id': 'same'}, {'name': 'y', 'id': 'same'}]):
            with self.assertRaises(ValueError):
                catalog.save_catalog(entries)
            self.assertFalse(Path('payloads_v2.json').exists())

if __name__ == '__main__':unittest.main()
