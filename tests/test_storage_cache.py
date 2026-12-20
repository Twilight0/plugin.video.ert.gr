# -*- coding: utf-8 -*-

import json
import os
import tempfile
import unittest

from tests.kodi_stubs import install


install()

from resources.lib.cache import Cache
from resources.lib.storage import Storage


class StorageCacheTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix='ertflix-storage-')

    def test_storage_recovers_from_corrupt_json(self):
        path = os.path.join(self.directory, 'userdata.json')
        with open(path, 'w', encoding='utf-8') as storage_file:
            storage_file.write('{invalid')

        storage = Storage(path)
        self.assertEqual(storage.get('missing', 'default'), 'default')
        storage.set('key', 'value')
        self.assertEqual(storage.get('key'), 'value')

    def test_cache_recovers_from_corrupt_json(self):
        cache = Cache()
        cache.path = os.path.join(self.directory, 'cache.json')
        with open(cache.path, 'w', encoding='utf-8') as cache_file:
            cache_file.write('{invalid')

        self.assertIsNone(cache.get('missing'))
        cache.set('key', {'value': 1}, expires=60)
        self.assertEqual(cache.get('key'), {'value': 1})

    def test_storage_recovers_from_wrong_json_shape(self):
        path = os.path.join(self.directory, 'wrong.json')
        with open(path, 'w', encoding='utf-8') as storage_file:
            json.dump([], storage_file)

        storage = Storage(path)
        self.assertEqual(storage.get('missing'), None)

    def test_cache_expiry(self):
        cache = Cache()
        cache.path = os.path.join(self.directory, 'expiry.json')
        cache.set('key', 'value', expires=-1)
        self.assertIsNone(cache.get('key'))

    def test_cache_recovers_from_malformed_row(self):
        cache = Cache()
        cache.path = os.path.join(self.directory, 'malformed.json')
        cache.set('key', 'value', expires=60)
        cache.data['key'] = 'not-a-cache-row'
        self.assertIsNone(cache.get('key'))


if __name__ == '__main__':
    unittest.main()
