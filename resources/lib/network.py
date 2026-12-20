# -*- coding: utf-8 -*-

import json as json_module
from urllib.parse import urlencode
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class Response:
    def __init__(self, response):
        self.status_code = response.getcode()
        self.headers = dict(response.headers.items())
        self.content = response.read()

    def raise_for_status(self):
        if self.status_code < 200 or self.status_code >= 300:
            raise RuntimeError('HTTP {0}'.format(self.status_code))

    def json(self):
        return json_module.loads(self.content.decode('utf-8'))


class Session:
    def __init__(self, headers=None, timeout=20):
        self.headers = dict(headers or {})
        self.timeout = timeout

    def _request(self, method, url, headers=None, timeout=None, data=None):
        request_headers = dict(self.headers)
        request_headers.update(headers or {})
        request = Request(
            url,
            data=data,
            headers=request_headers,
            method=method,
        )
        for attempt in range(2):
            try:
                with urlopen(request, timeout=timeout or self.timeout) as response:
                    return Response(response)
            except HTTPError:
                raise
            except URLError:
                if attempt:
                    raise

    def get(self, url, params=None, headers=None, timeout=None):
        if params:
            url = url + ('&' if '?' in url else '?') + urlencode(params)
        return self._request('GET', url, headers=headers, timeout=timeout)

    def post(self, url, json=None, headers=None, timeout=None):
        body = json_module.dumps(json).encode('utf-8') if json is not None else b''
        return self._request(
            'POST',
            url,
            headers=headers,
            timeout=timeout,
            data=body,
        )
