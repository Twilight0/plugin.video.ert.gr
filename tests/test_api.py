# -*- coding: utf-8 -*-

import unittest

from tests.kodi_stubs import install


install()

from resources.lib import api


class ApiTests(unittest.TestCase):
    def test_guest_template_mapping(self):
        api.hierarchy = lambda parental=18: {
            'templates': [
                {
                    'name': 'Guest',
                    'children': [
                        {'name': 'KidsGuest', 'id': 'kids-id'},
                        {'name': 'Movies Guest', 'id': 'movies-id'},
                    ],
                }
            ]
        }
        self.assertEqual(
            api.guest_templates(),
            {'KidsGuest': 'kids-id', 'Movies Guest': 'movies-id'},
        )

    def test_resolve_stream_returns_content_token(self):
        api.playout_token = lambda drm_id, stream_url: {
            'playbackUrl': 'https://example.com/video.mpd',
            'contentAuthToken': {'content_token': 'token'},
        }
        url, token = api.resolve_stream('https://example.com/source.mpd', 'drm')
        self.assertEqual(url, 'https://example.com/video.mpd')
        self.assertEqual(token, 'token')

    def test_rail_item_kind_detects_series(self):
        kind, ref = api.rail_item_kind(
            {'id': 'ERT_KS000001_E0', 'type': 'editorial'}
        )
        self.assertEqual(kind, 'series')
        self.assertEqual(ref, 'ERT_KS000001')


if __name__ == '__main__':
    unittest.main()
