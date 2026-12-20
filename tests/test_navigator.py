# -*- coding: utf-8 -*-

import sys
import types
import unittest
from unittest.mock import patch

from tests.kodi_stubs import install


install()

from resources.lib import navigator


class NavigatorTests(unittest.TestCase):
    def test_root_falls_back_when_template_discovery_fails(self):
        with patch.object(
            navigator.api,
            'guest_templates',
            side_effect=OSError('temporary failure'),
        ):
            folder = navigator.root()

        self.assertEqual(len(folder.items), 11)
        self.assertIn('template_id=', folder.items[1].path)

    def test_widevine_check_returns_true(self):
        helper_module = types.ModuleType('inputstreamhelper')

        class Helper:
            def __init__(self, manifest_type, drm):
                self.manifest_type = manifest_type
                self.drm = drm

            def check_inputstream(self):
                return True

        helper_module.Helper = Helper
        with patch.dict(sys.modules, {'inputstreamhelper': helper_module}):
            self.assertTrue(navigator._ensure_widevine('mpd'))


if __name__ == '__main__':
    unittest.main()
