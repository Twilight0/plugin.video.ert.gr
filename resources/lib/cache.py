# -*- coding: utf-8 -*-

import json
import os
import time
from functools import wraps

import xbmcaddon
import xbmcvfs


class Cache:
    def __init__(self):
        addon = xbmcaddon.Addon()
        profile = xbmcvfs.translatePath(addon.getAddonInfo('profile'))
        self.path = os.path.join(profile, 'cache.json')
        self.data = {}
        self._loaded = False

    def _load(self):
        if self._loaded:
            return
        self._loaded = True
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path, 'r', encoding='utf-8') as cache_file:
                loaded = json.load(cache_file)
            if not isinstance(loaded, dict):
                raise ValueError('Cache root is not an object')
            self.data = loaded
        except (json.JSONDecodeError, ValueError):
            self.data = {}
            os.remove(self.path)

    def _save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        temp_path = self.path + '.tmp'
        with open(temp_path, 'w', encoding='utf-8') as cache_file:
            json.dump(self.data, cache_file, ensure_ascii=False)
        os.replace(temp_path, self.path)

    def get(self, key, default=None):
        self._load()
        row = self.data.get(key)
        if row is None:
            return default
        try:
            value, expiry = row
        except (TypeError, ValueError):
            self.data.pop(key, None)
            self._save()
            return default
        if expiry and expiry < time.time():
            self.data.pop(key, None)
            self._save()
            return default
        return value

    def set(self, key, value, expires=300):
        self._load()
        expiry = time.time() + expires if expires else None
        self.data[key] = [value, expiry]
        self._save()

    def clear(self):
        self.data = {}
        self._loaded = True
        if os.path.exists(self.path):
            os.remove(self.path)

    def cached(self, expires=300):
        def decorator(func):
            @wraps(func)
            def wrapped(*args, **kwargs):
                key_data = {
                    'function': func.__name__,
                    'args': args,
                    'kwargs': kwargs,
                }
                key = json.dumps(key_data, sort_keys=True, default=str)
                value = self.get(key)
                if value is not None:
                    return value
                value = func(*args, **kwargs)
                self.set(key, value, expires)
                return value

            return wrapped

        return decorator


cache = Cache()
