# -*- coding: utf-8 -*-

import sys
from functools import wraps
from urllib.parse import parse_qsl, urlencode, urlparse

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin

from .cache import cache
from .language import _
from .storage import userdata


class Item:
    def __init__(
        self,
        label='',
        path=None,
        playable=False,
        info=None,
        art=None,
        headers=None,
        context=None,
        inputstream=None,
        is_folder=None,
        bookmark=True,
        mimetype=None,
    ):
        self.label = label
        self.path = path
        self.playable = playable
        self.info = dict(info or {})
        self.art = dict(art or {})
        self.headers = dict(headers or {})
        self.context = list(context or [])
        self.inputstream = inputstream
        self._is_folder = is_folder
        self.bookmark = bookmark
        self.mimetype = mimetype

    @property
    def is_folder(self):
        if self._is_folder is not None:
            return self._is_folder
        return not self.playable

    def get_list_item(self):
        item = xbmcgui.ListItem(label=self.label, offscreen=True)
        if self.info:
            item.setInfo(
                'video',
                {key: value for key, value in self.info.items() if value is not None},
            )
        if self.art:
            item.setArt(self.art)
        if self.path:
            item.setPath(self.path)
        if self.playable:
            item.setProperty('IsPlayable', 'true')
        else:
            item.setProperty('IsPlayable', 'false')

        context = list(self.context)
        if self.bookmark and self.path:
            context.append(
                (
                    _.ADD_BOOKMARK,
                    'RunPlugin({0})'.format(
                        plugin.url_for(
                            plugin.ROUTE_ADD_BOOKMARK,
                            path=self.path,
                            label=self.label,
                            thumb=self.art.get('thumb', ''),
                            folder=int(self.is_folder),
                            playable=int(self.playable),
                        )
                    ),
                )
            )
        if context:
            item.addContextMenuItems(context)

        if self.mimetype:
            item.setMimeType(self.mimetype)

        if self.inputstream:
            item.setProperty('inputstream', 'inputstream.adaptive')
            item.setProperty(
                'inputstream.adaptive.manifest_type',
                self.inputstream['manifest_type'],
            )
            item.setProperty(
                'inputstream.adaptive.license_type',
                self.inputstream['license_type'],
            )
            item.setProperty(
                'inputstream.adaptive.license_key',
                self.inputstream['license_key'],
            )
            item.setProperty(
                'inputstream.adaptive.stream_headers',
                self.inputstream['stream_headers'],
            )
            item.setProperty(
                'inputstream.adaptive.manifest_headers',
                self.inputstream['manifest_headers'],
            )
            item.setProperty(
                'inputstream.adaptive.common_headers',
                self.inputstream['common_headers'],
            )
        elif self.headers and self.path:
            item.setPath(self.path + '|' + urlencode(self.headers))

        return item

    def play(self):
        handle = int(sys.argv[1])
        xbmcplugin.setResolvedUrl(handle, True, self.get_list_item())


class Folder:
    def __init__(
        self,
        title=None,
        items=None,
        content='videos',
        cacheToDisc=True,
        updateListing=False,
        no_items_label=None,
    ):
        self.title = title
        self.items = list(items or [])
        self.content = content
        self.cacheToDisc = cacheToDisc
        self.updateListing = updateListing
        self.no_items_label = no_items_label

    def add_item(self, *args, **kwargs):
        item = Item(*args, **kwargs)
        self.items.append(item)
        return item

    def add_items(self, items):
        if isinstance(items, Item):
            self.items.append(items)
        else:
            self.items.extend(items)

    def display(self):
        handle = int(sys.argv[1])
        if self.title:
            xbmcplugin.setPluginCategory(handle, self.title)
        xbmcplugin.setContent(handle, self.content)

        items = self.items
        if not items and self.no_items_label:
            items = [
                Item(
                    label=self.no_items_label,
                    bookmark=False,
                    is_folder=False,
                )
            ]

        for item in items:
            xbmcplugin.addDirectoryItem(
                handle,
                item.path or '',
                item.get_list_item(),
                item.is_folder,
            )

        xbmcplugin.addSortMethod(handle, xbmcplugin.SORT_METHOD_UNSORTED)
        xbmcplugin.addSortMethod(handle, xbmcplugin.SORT_METHOD_LABEL)
        xbmcplugin.addSortMethod(handle, xbmcplugin.SORT_METHOD_VIDEO_YEAR)
        xbmcplugin.endOfDirectory(
            handle,
            succeeded=True,
            updateListing=self.updateListing,
            cacheToDisc=self.cacheToDisc,
        )


class Plugin:
    Folder = Folder
    Item = Item
    ROUTE_SETTINGS = '_settings'
    ROUTE_BOOKMARKS = '_bookmarks'
    ROUTE_ADD_BOOKMARK = '_add_bookmark'
    ROUTE_DELETE_BOOKMARK = '_delete_bookmark'
    ROUTE_CLEAR_BOOKMARKS = '_clear_bookmarks'
    ROUTE_CLEAR_CACHE = '_clear_cache'

    def __init__(self):
        self._routes = {}
        self._before_dispatch = []
        self._addon = xbmcaddon.Addon()
        self._addon_id = self._addon.getAddonInfo('id')
        self._register_builtin_routes()

    def before_dispatch(self, func):
        self._before_dispatch.append(func)
        return func

    def route(self, url=None):
        def decorator(func):
            route_name = url if url is not None else func.__name__
            if route_name == '':
                route_name = 'root'
            func._plugin_route = route_name
            self._routes[route_name] = func
            return func

        return decorator

    def url_for(self, func_or_url, **kwargs):
        route_name = func_or_url
        if callable(func_or_url):
            route_name = getattr(func_or_url, '_plugin_route', None)
            if route_name is None:
                for name, function in self._routes.items():
                    if function.__name__ == func_or_url.__name__:
                        route_name = name
                        break
            if route_name is None:
                raise RuntimeError('Route not registered: {0}'.format(func_or_url.__name__))

        params = {'action': route_name or 'root'}
        params.update(kwargs)
        params = {key: value for key, value in params.items() if value is not None}
        return 'plugin://{0}/?{1}'.format(self._addon_id, urlencode(params))

    def add_url_args(self, url, **kwargs):
        parsed = urlparse(url)
        params = dict(parse_qsl(parsed.query, keep_blank_values=True))
        params.update(kwargs)
        params = {key: value for key, value in params.items() if value is not None}
        return 'plugin://{0}/?{1}'.format(self._addon_id, urlencode(params))

    def pagination(self, func):
        @wraps(func)
        def decorated(**kwargs):
            page = int(kwargs.get('page', 1))
            kwargs.pop('page', None)
            folder, more = func(page=page, **kwargs)
            if more:
                folder.add_item(
                    label=_.NEXT_PAGE,
                    path=self.add_url_args(
                        kwargs['_route_url'],
                        page=page + 1,
                    ),
                    bookmark=False,
                )
            return folder

        return decorated

    def search(self, func):
        @wraps(func)
        def decorated(query=None, new=None, remove=None, **kwargs):
            history = userdata.get('search_history', [])

            if remove:
                if remove in history:
                    history.remove(remove)
                    userdata.set('search_history', history)
                xbmc.executebuiltin('Container.Refresh')
                return

            if new:
                query = xbmcgui.Dialog().input(heading=_.SEARCH)
                if not query:
                    return

            if query is None:
                folder = Folder(_.SEARCH)
                folder.add_item(
                    label=_.NEW_SEARCH,
                    path=self.url_for(func, new=1),
                    bookmark=False,
                )
                for old_query in history:
                    folder.add_item(
                        label=old_query,
                        path=self.url_for(func, query=old_query),
                        context=[
                            (
                                _.REMOVE_SEARCH,
                                'RunPlugin({0})'.format(
                                    self.url_for(func, remove=old_query)
                                ),
                            )
                        ],
                        bookmark=False,
                    )
                return folder

            if query in history:
                history.remove(query)
            history.insert(0, query)
            userdata.set('search_history', history[:20])

            page = int(kwargs.get('page', 1))
            kwargs.pop('page', None)
            items, more = func(query=query, page=page, **kwargs)
            folder = Folder(_.SEARCH_FOR.format(query))
            folder.add_items(items)
            if more:
                folder.add_item(
                    label=_.NEXT_PAGE,
                    path=self.add_url_args(
                        kwargs['_route_url'],
                        query=query,
                        page=page + 1,
                    ),
                    bookmark=False,
                )
            return folder

        return decorated

    def Widevine(
        self,
        license_key,
        license_headers,
        manifest_type,
        mimetype,
    ):
        header_query = '&'.join(
            '{0}={1}'.format(key, value)
            for key, value in license_headers.items()
        )
        license_key = '{0}|{1}&Content-Type=application/octet-stream|R{{SSM}}|'.format(
            license_key,
            header_query,
        )
        return {
            'manifest_type': manifest_type,
            'mimetype': mimetype,
            'license_type': 'com.widevine.alpha',
            'license_key': license_key,
            'stream_headers': header_query,
            'manifest_headers': header_query,
            'common_headers': header_query,
        }

    def dispatch(self):
        url = sys.argv[2] if len(sys.argv) > 2 else ''
        parsed = urlparse(url)
        params = dict(parse_qsl(parsed.query, keep_blank_values=True))
        route_name = params.pop('action', 'root')
        params['_route_url'] = url

        function = self._routes.get(route_name)
        if function is None:
            raise RuntimeError('Route not registered: {0}'.format(route_name))

        for hook in self._before_dispatch:
            hook()

        result = function(**params)
        if isinstance(result, Folder):
            result.display()
        elif isinstance(result, Item):
            result.play()
        elif isinstance(result, str) and result.startswith('plugin://'):
            xbmc.executebuiltin('Container.Update({0})'.format(result))

    def _register_builtin_routes(self):
        self._routes[self.ROUTE_SETTINGS] = self._settings
        self._routes[self.ROUTE_BOOKMARKS] = self._bookmarks
        self._routes[self.ROUTE_ADD_BOOKMARK] = self._add_bookmark
        self._routes[self.ROUTE_DELETE_BOOKMARK] = self._delete_bookmark
        self._routes[self.ROUTE_CLEAR_BOOKMARKS] = self._clear_bookmarks
        self._routes[self.ROUTE_CLEAR_CACHE] = self._clear_cache

    def _settings(self, **kwargs):
        self._addon.openSettings()

    def _clear_cache(self, **kwargs):
        cache.clear()
        xbmc.executebuiltin('Container.Refresh')

    def _bookmarks(self, **kwargs):
        folder = Folder(_.BOOKMARKS, no_items_label=_.NO_BOOKMARKS)
        for bookmark in userdata.get('bookmarks', []):
            folder.add_item(
                label=bookmark['label'],
                path=bookmark['path'],
                art={'thumb': bookmark.get('thumb', '')},
                playable=bookmark.get('playable', False),
                is_folder=bookmark.get('folder', False),
                bookmark=False,
                context=[
                    (
                        _.DELETE_BOOKMARK,
                        'RunPlugin({0})'.format(
                            self.url_for(
                                self.ROUTE_DELETE_BOOKMARK,
                                path=bookmark['path'],
                            )
                        ),
                    )
                ],
            )
        if userdata.get('bookmarks', []):
            folder.add_item(
                label=_.CLEAR_BOOKMARKS,
                path=self.url_for(self.ROUTE_CLEAR_BOOKMARKS),
                bookmark=False,
                is_folder=False,
            )
        return folder

    def _add_bookmark(
        self,
        path,
        label,
        thumb='',
        folder='0',
        playable='0',
        **kwargs,
    ):
        bookmarks = userdata.get('bookmarks', [])
        if not any(row.get('path') == path for row in bookmarks):
            bookmarks.append(
                {
                    'path': path,
                    'label': label,
                    'thumb': thumb,
                    'folder': bool(int(folder)),
                    'playable': bool(int(playable)),
                }
            )
            userdata.set('bookmarks', bookmarks)
        xbmc.executebuiltin('Container.Refresh')

    def _delete_bookmark(self, path, **kwargs):
        bookmarks = [
            row for row in userdata.get('bookmarks', []) if row.get('path') != path
        ]
        userdata.set('bookmarks', bookmarks)
        xbmc.executebuiltin('Container.Refresh')

    def _clear_bookmarks(self, **kwargs):
        userdata.set('bookmarks', [])
        xbmc.executebuiltin('Container.Refresh')


plugin = Plugin()
