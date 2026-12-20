# -*- coding: utf-8 -*-

import unittest
from urllib.error import URLError

from tests.kodi_stubs import install


install()

from resources.lib import network


class NetworkTests(unittest.TestCase):
    def test_transient_url_error_is_retried(self):
        attempts = []

        class FakeResponse:
            headers = {}

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def getcode(self):
                return 200

            def read(self):
                return b'{}'

        def fake_urlopen(*args, **kwargs):
            attempts.append(1)
            if len(attempts) == 1:
                raise URLError('temporary failure')
            return FakeResponse()

        original = network.urlopen
        network.urlopen = fake_urlopen
        try:
            response = network.Session().get('https://example.com')
        finally:
            network.urlopen = original

        self.assertEqual(len(attempts), 2)
        self.assertEqual(response.json(), {})


if __name__ == '__main__':
    unittest.main()
