# -*- coding: utf-8 -*-

import os
import unittest


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class RepositoryTests(unittest.TestCase):
    def test_no_removed_framework_imports_in_python(self):
        forbidden = (
            'sly' + 'guy',
            'script.module.' + 'sly' + 'guy',
            'tulip',
            'urldispatcher',
            'netclient',
            'unicache',
        )
        for directory, _, filenames in os.walk(ROOT):
            if '.git' in directory or 'tests' in directory:
                continue
            for filename in filenames:
                if not filename.endswith('.py'):
                    continue
                path = os.path.join(directory, filename)
                with open(path, 'r', encoding='utf-8', errors='ignore') as source:
                    content = source.read().lower()
                for term in forbidden:
                    self.assertNotIn(
                        term,
                        content,
                        '{0} contains removed framework reference: {1}'.format(
                            path,
                            term,
                        ),
                    )

    def test_addon_has_no_removed_dependencies(self):
        addon_path = os.path.join(ROOT, 'addon.xml')
        with open(addon_path, 'r', encoding='utf-8') as addon_file:
            content = addon_file.read().lower()
        for dependency in (
            'script.module.' + 'sly' + 'guy',
            'script.module.tulip',
            'script.module.urldispatcher',
            'script.module.netclient',
            'script.module.unicache',
        ):
            self.assertNotIn(dependency, content)

    def test_inputstream_adaptive_is_required(self):
        addon_path = os.path.join(ROOT, 'addon.xml')
        with open(addon_path, 'r', encoding='utf-8') as addon_file:
            content = addon_file.read()
        self.assertIn(
            'addon="inputstream.adaptive" version="2.6.0"',
            content,
        )
        dependency = content.split(
            'addon="inputstream.adaptive"',
            1,
        )[1].split('/>', 1)[0]
        self.assertNotIn('optional=', dependency)

    def test_inputstreamhelper_is_declared(self):
        addon_path = os.path.join(ROOT, 'addon.xml')
        with open(addon_path, 'r', encoding='utf-8') as addon_file:
            content = addon_file.read()
        self.assertIn(
            'addon="script.module.inputstreamhelper" version="0.5.0"',
            content,
        )


if __name__ == '__main__':
    unittest.main()
