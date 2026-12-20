# -*- coding: utf-8 -*-

import xbmcaddon


class Setting:
    def __init__(self, setting_id, default):
        self.setting_id = setting_id
        self.default = default
        self.addon = xbmcaddon.Addon()

    @property
    def value(self):
        value = self.addon.getSetting(self.setting_id)
        return self.default if value == '' else value


class BoolSetting(Setting):
    @property
    def value(self):
        return super().value.lower() == 'true'


class Settings:
    CONTENT_LANG = Setting('content_lang', '0')
    SHOW_EXIT = BoolSetting('show_exit', 'false')


settings = Settings()
