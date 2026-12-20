# -*- coding: utf-8 -*-

import os
import sys
import tempfile
import types


PROFILE = tempfile.mkdtemp(prefix='ertflix-tests-')


class FakeAddon:
    def getAddonInfo(self, key):
        values = {
            'id': 'plugin.video.ert.gr',
            'path': '/tmp/plugin.video.ert.gr',
            'profile': 'special://profile',
        }
        return values[key]

    def getLocalizedString(self, value):
        return str(value)

    def getSetting(self, key):
        return {
            'content_lang': '0',
            'show_exit': 'false',
        }.get(key, '')

    def openSettings(self):
        return None


class FakeListItem:
    def __init__(self, *args, **kwargs):
        self.info = {}
        self.art = {}
        self.props = {}
        self.context = []
        self.path = None

    def setInfo(self, *args):
        self.info = args[1]

    def setArt(self, art):
        self.art = art

    def setPath(self, path):
        self.path = path

    def setProperty(self, key, value):
        self.props[key] = value

    def addContextMenuItems(self, context):
        self.context = context

    def setMimeType(self, mimetype):
        self.mimetype = mimetype


class FakeDialog:
    def input(self, heading=None):
        return 'test'

    def ok(self, heading=None, message=None):
        return None


def install():
    xbmc = types.ModuleType('xbmc')
    xbmc.translatePath = lambda path: path.replace('special://profile', PROFILE)
    xbmc.getInfoLabel = lambda label: 'Greek'
    xbmc.executebuiltin = lambda command: None
    xbmc.log = lambda message, level=None: None
    xbmc.LOGWARNING = 2

    xbmcaddon = types.ModuleType('xbmcaddon')
    xbmcaddon.Addon = FakeAddon

    xbmcgui = types.ModuleType('xbmcgui')
    xbmcgui.ListItem = FakeListItem
    xbmcgui.Dialog = FakeDialog

    xbmcplugin = types.ModuleType('xbmcplugin')
    xbmcplugin.SORT_METHOD_UNSORTED = 0
    xbmcplugin.SORT_METHOD_LABEL = 1
    xbmcplugin.SORT_METHOD_VIDEO_YEAR = 2
    xbmcplugin.setPluginCategory = lambda *args, **kwargs: None
    xbmcplugin.setContent = lambda *args, **kwargs: None
    xbmcplugin.addDirectoryItem = lambda *args, **kwargs: None
    xbmcplugin.addSortMethod = lambda *args, **kwargs: None
    xbmcplugin.endOfDirectory = lambda *args, **kwargs: None
    xbmcplugin.setResolvedUrl = lambda *args, **kwargs: None

    sys.modules['xbmc'] = xbmc

    xbmcvfs = types.ModuleType('xbmcvfs')
    xbmcvfs.translatePath = xbmc.translatePath
    sys.modules['xbmcvfs'] = xbmcvfs
    sys.modules['xbmcaddon'] = xbmcaddon
    sys.modules['xbmcgui'] = xbmcgui
    sys.modules['xbmcplugin'] = xbmcplugin

    os.makedirs(PROFILE, exist_ok=True)
