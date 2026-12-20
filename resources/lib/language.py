# -*- coding: utf-8 -*-

import xbmcaddon


class Language:
    LIVE = 30001
    SPORTS = 30003
    NEWS = 30004
    DOCUMENTARIES = 30017
    BOOKMARKS = 30012
    SEARCH = 30013
    NO_VIDEOS = 30022
    TV_SHOWS = 30020
    FOR_KIDS = 30060
    SETTINGS = 30044
    EXIT = 30048
    MOVIES = 30049
    TV_SERIES = 30038
    FEATURED = 30067
    CONTENT_LANG = 30068
    SAME_AS_KODI = 30069
    GREEK = 30070
    ENGLISH = 30071
    NEXT_PAGE = 30072
    NEW_SEARCH = 30073
    SEARCH_FOR = 30074
    NO_ITEMS = 30075
    REMOVE_SEARCH = 30076
    CLEAR_CACHE = 30036
    NO_BOOKMARKS = 30058
    CLEAR_BOOKMARKS = 30059
    ADD_BOOKMARK = 30501
    DELETE_BOOKMARK = 30502

    def __init__(self):
        self.addon = xbmcaddon.Addon()

    def __getattribute__(self, name):
        if name.startswith('_'):
            return object.__getattribute__(self, name)
        value = object.__getattribute__(self, name)
        if isinstance(value, int):
            localized = self.addon.getLocalizedString(value)
            return localized or str(value)
        return value


_ = Language()
