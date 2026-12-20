# -*- coding: utf-8 -*-

import json
import os

import xbmcaddon
import xbmcvfs


class Storage:
    def __init__(self, filename):
        addon = xbmcaddon.Addon()
        profile = xbmcvfs.translatePath(addon.getAddonInfo('profile'))
        self.path = os.path.join(profile, filename)
        self.data = None

    def _load(self):
        if self.data is not None:
            return
        if not os.path.exists(self.path):
            self.data = {}
            return
        try:
            with open(self.path, 'r', encoding='utf-8') as storage_file:
                loaded = json.load(storage_file)
            if not isinstance(loaded, dict):
                raise ValueError('Storage root is not an object')
            self.data = loaded
        except (json.JSONDecodeError, ValueError):
            self.data = {}
            os.remove(self.path)

    def _save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        temp_path = self.path + '.tmp'
        with open(temp_path, 'w', encoding='utf-8') as storage_file:
            json.dump(self.data, storage_file, ensure_ascii=False)
        os.replace(temp_path, self.path)

    def get(self, key, default=None):
        self._load()
        return self.data.get(key, default)

    def set(self, key, value):
        self._load()
        self.data[key] = value
        self._save()

    def delete(self, key):
        self._load()
        if key in self.data:
            self.data.pop(key)
            self._save()


userdata = Storage('userdata.json')
