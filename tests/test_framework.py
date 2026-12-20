# -*- coding: utf-8 -*-

import sys
import unittest

from tests.kodi_stubs import install


install()

from resources.lib.framework import Item, Folder, plugin


class FrameworkTests(unittest.TestCase):
    def test_route_and_url_generation(self):
        @plugin.route()
        def test_route(value=None, **kwargs):
            return Folder()

        self.assertEqual(
            plugin.url_for(test_route, value='x'),
            'plugin://plugin.video.ert.gr/?action=test_route&value=x',
        )

    def test_pagination_adds_next_page(self):
        @plugin.route()
        @plugin.pagination
        def test_page(page=1, **kwargs):
            return Folder(), page < 2

        folder = test_page(
            page=1,
            _route_url='plugin://plugin.video.ert.gr/?action=test_page',
        )
        self.assertEqual(len(folder.items), 1)
        self.assertIn('page=2', folder.items[0].path)

    def test_widevine_properties(self):
        value = plugin.Widevine(
            'https://license.example',
            {'nv-authorizations': 'token', 'nv-tenant-id': 'nagra'},
            'mpd',
            'application/dash+xml',
        )
        self.assertEqual(value['manifest_type'], 'mpd')
        self.assertIn('nv-authorizations=token', value['license_key'])
        self.assertIn('nv-tenant-id=nagra', value['license_key'])

    def test_item_sets_inputstream_properties(self):
        value = plugin.Widevine(
            'https://license.example',
            {'nv-authorizations': 'token'},
            'mpd',
            'application/dash+xml',
        )
        item = Item(
            label='Test',
            path='https://example.com/video.mpd',
            playable=True,
            inputstream=value,
            bookmark=False,
        )
        list_item = item.get_list_item()
        self.assertEqual(
            list_item.props['inputstream.adaptive.manifest_type'],
            'mpd',
        )
        self.assertEqual(
            list_item.props['inputstream.adaptive.license_type'],
            'com.widevine.alpha',
        )


if __name__ == '__main__':
    unittest.main()
