# -*- coding: utf-8 -*-

'''
    ERTflix Addon
    Author Twilight0

    SPDX-License-Identifier: GPL-3.0-only
    See LICENSES/GPL-3.0-only for more information.
'''

import datetime
import os

import xbmc
import xbmcaddon
import xbmcgui

from . import api
from .constants import TEMPLATES, WIDEVINE_URL
from .framework import plugin
from .language import _
from .settings import settings


_CATEGORY_LABELS = {
    'movies': _.MOVIES,
    'series': _.TV_SERIES,
    'shows': _.TV_SHOWS,
    'documentaries': _.DOCUMENTARIES,
    'sports': _.SPORTS,
    'news': _.NEWS,
    'kids': _.FOR_KIDS,
}

_CATEGORY_IMAGES = {
    'movies': 'movies.jpg',
    'series': 'series.jpg',
    'shows': 'shows.jpg',
    'documentaries': 'documentaries.jpg',
    'sports': 'sports.jpg',
    'news': 'news.jpg',
    'kids': 'kids.jpg',
}

_GUEST_TEMPLATE_NAMES = {
    'movies': 'Movies Guest',
    'series': 'Series Guest',
    'shows': 'ShowsGuest',
    'documentaries': 'Documentaries Guest',
    'sports': 'Sports Guest',
    'news': 'News Guest',
    'kids': 'KidsGuest',
}


def _media(name):
    addon_path = xbmcaddon.Addon().getAddonInfo('path')
    return os.path.join(addon_path, 'resources', 'media', name)


def _art(image):
    return {'thumb': image, 'fanart': image}


def _vod_image(item, width=400):
    cid = item.get('contentRef') or item.get('id') or ''
    kind = 'tvshow' if (item.get('seriesRef') or cid.endswith('_E0')) else 'movie'
    if not cid:
        return ''
    return api.image_url(kind, cid, 'HorizontalPoster', aspect='16x9', width=width)


@plugin.before_dispatch
def _before_dispatch():
    api.new_session()


@plugin.route('')
def root(**kwargs):
    folder = plugin.Folder(cacheToDisc=False)
    try:
        guest_templates = api.guest_templates()
    except (OSError, RuntimeError, ValueError) as error:
        xbmc.log(
            'ERTflix: guest template discovery failed, using current defaults: {0}'.format(
                error
            ),
            xbmc.LOGWARNING,
        )
        guest_templates = {}

    folder.add_item(
        label=_.LIVE,
        path=plugin.url_for(live),
        art=_art(_media('channels.jpg')),
        bookmark=False,
    )

    for key in ('movies', 'series', 'shows', 'documentaries', 'sports', 'news', 'kids'):
        template_id = guest_templates.get(
            _GUEST_TEMPLATE_NAMES[key],
            TEMPLATES[key],
        )
        folder.add_item(
            label=_CATEGORY_LABELS[key],
            path=plugin.url_for(
                categories,
                template_id=template_id,
                title=_CATEGORY_LABELS[key],
            ),
            art=_art(_media(_CATEGORY_IMAGES[key])),
            bookmark=False,
        )

    folder.add_item(
        label=_.SEARCH,
        path=plugin.url_for(search),
        art=_art(_media('search.jpg')),
        bookmark=False,
    )
    folder.add_item(
        label=_.BOOKMARKS,
        path=plugin.url_for(plugin.ROUTE_BOOKMARKS),
        art=_art(_media('bookmarks.jpg')),
        bookmark=False,
    )
    folder.add_item(
        label=_.SETTINGS,
        path=plugin.url_for(plugin.ROUTE_SETTINGS),
        art=_art(_media('settings.jpg')),
        bookmark=False,
    )

    if settings.SHOW_EXIT.value:
        folder.add_item(
            label=_.EXIT,
            path=plugin.url_for(exit_kodi),
            art=_art(_media('exit.jpg')),
            bookmark=False,
        )

    return folder


@plugin.route()
def exit_kodi(**kwargs):
    xbmc.executebuiltin('Quit')


def _live_channels():
    data = api.btv_services()
    channels = []
    for service in data.get('services', []):
        editorial = service.get('editorial', {}) or {}
        technical = service.get('technical', {}) or {}
        if 'SmartTV' not in (service.get('deviceType') or technical.get('deviceType') or []):
            continue
        if editorial.get('isHidden') in ('true', True):
            continue
        if (editorial.get('serviceType') or service.get('serviceType')) == 'radio':
            continue
        url = technical.get('NetworkLocation')
        if not url:
            continue
        cid = service.get('e') or editorial.get('id')
        try:
            stcu_template = (technical.get('shortTermCatchUpParameters') or {}).get('sourceId')
        except AttributeError:
            stcu_template = None
        channels.append(
            {
                'name': editorial.get('ShortName') or editorial.get('longName') or cid,
                'id': cid,
                'station': editorial.get('stationId'),
                'url': url,
                'drm': technical.get('drmId'),
                'plot': editorial.get('Description') or '',
                'stcu': stcu_template,
            }
        )

    seen = {}
    for channel in channels:
        key = channel['station'] or channel['id']
        if key not in seen or '.mpd' in (channel['url'] or ''):
            seen[key] = channel
    return list(seen.values())


@plugin.route()
def live(**kwargs):
    folder = plugin.Folder(_.LIVE)
    for channel in _live_channels():
        channel_id = channel['id']
        folder.add_item(
            label=channel['name'],
            path=plugin.url_for(
                play_live,
                stream_url=channel['url'],
                drm=channel['drm'],
                title=channel['name'],
            ),
            art={
                'thumb': api.channel_logo(channel_id),
                'fanart': api.channel_logo(channel_id, width=1280),
            },
            info={'plot': channel['plot'] or channel['name'], 'mediatype': 'video'},
            playable=True,
        )
    return folder


def _template_rails(template_id):
    rails = []
    for rail in api.template_summary(template_id).get('rails', []):
        props = rail.get('configurationProperties') or {}
        if props.get('instance') == 'ad-banner':
            continue
        title = rail.get('title') or rail.get('name') or rail.get('id')
        if not rail.get('title') and props.get('style') == 'promotion':
            title = _.FEATURED
        rails.append({'title': title, 'id': rail.get('id')})
    return rails


@plugin.route()
def categories(template_id, title=None, **kwargs):
    folder = plugin.Folder(title)
    for rail in _template_rails(template_id):
        folder.add_item(
            label=rail['title'],
            path=plugin.url_for(
                listing,
                template_id=template_id,
                rail_id=rail['id'],
                title=rail['title'],
            ),
        )
    return folder


@plugin.route()
@plugin.pagination
def listing(template_id, rail_id, title=None, page=1, **kwargs):
    data = api.rail_contents(template_id, rail_id, page=page, limit=36)
    folder = plugin.Folder(title)
    for item in _rail_items(data):
        folder.add_items(item)
    return folder, bool(data.get('hasNext'))


def _rail_items(data):
    items = []
    for section in data.get('sections', []):
        for content in section.get('contents', []):
            cid = content.get('contentRef') or content.get('id')
            if not cid:
                continue
            title = content.get('Title') or content.get('title') or cid
            kind, ref = api.rail_item_kind(content)
            plot = content.get('Description') or content.get('Synopsis') or ''
            year = content.get('Year')
            image = _vod_image(content)
            art = _art(image) if image else {}
            info = {'plot': plot, 'year': year}

            if kind == 'series':
                items.append(
                    plugin.Item(
                        label=title,
                        path=plugin.url_for(seasons, series_ref=ref, title=title),
                        art=art,
                        info=dict(info, mediatype='tvshow'),
                    )
                )
            else:
                items.append(
                    plugin.Item(
                        label=title,
                        path=plugin.url_for(play_vod, vod_id=cid, title=title),
                        art=art,
                        info=dict(info, mediatype='movie'),
                        playable=True,
                    )
                )
    return items


@plugin.route()
def seasons(series_ref, title=None, **kwargs):
    folder = plugin.Folder(title)
    data = api.series_seasons(series_ref)
    seasons_data = data.get('series', [])
    seasons_data.sort(
        key=lambda row: str(
            row.get('SeasonNumberNumeric') or row.get('SeasonNumber') or ''
        )
    )
    for season_data in seasons_data:
        season_title = season_data.get('Title') or 'Season {0}'.format(
            season_data.get('SeasonNumber', '')
        )
        image = api.image_url(
            'series',
            season_data.get('seriesRef') or series_ref,
            'VerticalPoster',
            aspect='2x3',
            width=320,
        )
        folder.add_item(
            label=season_title,
            path=plugin.url_for(
                episodes,
                season_ref=season_data.get('id'),
                title=season_title,
                series_title=title,
            ),
            art=_art(image),
            info={
                'plot': season_data.get('Description') or season_data.get('Synopsis') or '',
                'tvshowtitle': title or '',
                'mediatype': 'season',
            },
        )
    return folder


@plugin.route()
def episodes(season_ref, title=None, series_title=None, **kwargs):
    folder = plugin.Folder(title)
    for episode in api.season_episodes(season_ref).get('editorials', []):
        stream_url, drm = api.episode_to_stream(episode)
        if not stream_url:
            continue
        episode_number = episode.get('EpisodeNumber') or episode.get('episodeNumber')
        episode_title = episode.get('Title') or episode.get('title') or episode.get('id')
        label = 'E{0} - {1}'.format(episode_number, episode_title) if episode_number else episode_title
        folder.add_item(
            label=label,
            path=plugin.url_for(
                play_live,
                stream_url=stream_url,
                drm=drm,
                title=label,
            ),
            art=_art(
                api.image_url(
                    'tvshow',
                    episode.get('id'),
                    'HorizontalPoster',
                    aspect='16x9',
                    width=400,
                )
            ),
            info={
                'plot': episode.get('Description') or episode.get('Synopsis') or '',
                'episode': episode_number,
                'season': episode.get('SeasonNumber'),
                'tvshowtitle': series_title or '',
                'mediatype': 'episode',
            },
            playable=True,
        )
    return folder


@plugin.route()
@plugin.search
def search(query, page=1, **kwargs):
    data = api.search(query, page=page, limit=18)
    return _search_items(data), False


def _search_items(data):
    items = []
    rails = data.get('rails') or (data.get('data') or {}).get('rails') or []
    for rail in rails:
        for section in rail.get('sections', []):
            for content in section.get('contents', []):
                item = _search_item(content)
                if item is not None:
                    items.append(item)
    return items


def _search_item(content):
    cid = content.get('contentRef') or content.get('id')
    if not cid:
        return None
    title = content.get('Title') or content.get('title') or cid
    plot = (
        content.get('Description')
        or content.get('description')
        or content.get('Synopsis')
        or content.get('synopsis')
        or ''
    )
    content_type = (content.get('contentType') or '').lower()
    item_type = (content.get('type') or '').lower()
    image = _vod_image(content)
    art = _art(image) if image else {}

    if item_type == 'stcu':
        channel = content.get('channel')
        start = content.get('start')
        end = content.get('end')
        try:
            when = datetime.datetime.fromtimestamp(
                int(start),
                datetime.timezone.utc,
            ).strftime('%d/%m %H:%M')
        except (TypeError, ValueError):
            when = ''
        label = '{0} ({1})'.format(title, when) if when else title
        return plugin.Item(
            label=label,
            path=plugin.url_for(
                play_catchup,
                channel=channel,
                start=start,
                end=end,
                title=label,
            ),
            art=art,
            info={'plot': plot, 'mediatype': 'video'},
            playable=True,
        )

    if cid.endswith('_E0') or content_type in ('series', 'season'):
        ref = content.get('seriesRef') or (cid[:-3] if cid.endswith('_E0') else cid)
        return plugin.Item(
            label=title,
            path=plugin.url_for(seasons, series_ref=ref, title=title),
            art=art,
            info={'plot': plot, 'mediatype': 'tvshow'},
        )

    return plugin.Item(
        label=title,
        path=plugin.url_for(play_vod, vod_id=cid, title=title),
        art=art,
        info={'plot': plot, 'mediatype': 'movie'},
        playable=True,
    )


def _catchup_stream(channel_id, start, end):
    try:
        begin = datetime.datetime.fromtimestamp(
            int(start),
            datetime.timezone.utc,
        ).strftime('%Y%m%dT%H%M%S')
        finish = datetime.datetime.fromtimestamp(
            int(end),
            datetime.timezone.utc,
        ).strftime('%Y%m%dT%H%M%S')
    except (TypeError, ValueError):
        return None, None
    for channel in _live_channels():
        if channel['id'] == channel_id and channel.get('stcu'):
            url = channel['stcu'].replace('{startTime}', begin).replace('{endTime}', finish)
            return url, channel.get('drm')
    for channel in _live_channels():
        if channel['id'] == channel_id:
            return channel.get('url'), channel.get('drm')
    return None, None


@plugin.route()
def play_catchup(channel, start, end, title=None, **kwargs):
    stream_url, drm = _catchup_stream(channel, start, end)
    if not stream_url:
        raise RuntimeError(_.NO_VIDEOS)
    playback_url, content_token = api.resolve_stream(stream_url, drm)
    return _play_item(title or channel, playback_url, content_token)


@plugin.route()
def play_live(stream_url, drm=None, title=None, **kwargs):
    playback_url, content_token = api.resolve_stream(stream_url, drm)
    return _play_item(title or _.LIVE, playback_url, content_token)


@plugin.route()
def play_vod(vod_id, title=None, **kwargs):
    card = api.vod_mediacard(vod_id)
    if isinstance(card, dict) and isinstance(card.get('data'), dict):
        card = card['data']
    stream_url, drm = None, None
    media = card.get('media')
    if isinstance(media, list) and media:
        stream_url, drm = media[0].get('uri'), media[0].get('drmId')
    if not stream_url or 'example.com' in stream_url:
        raise RuntimeError(_.NO_VIDEOS)
    playback_url, content_token = api.resolve_stream(stream_url, drm)
    return _play_item(title or vod_id, playback_url, content_token)


def _play_item(title, playback_url, content_token=None):
    if not playback_url:
        raise RuntimeError(_.NO_VIDEOS)

    ia = None
    headers = {}
    if content_token:
        manifest_type = 'mpd' if '.mpd' in playback_url else 'hls'
        if not _ensure_widevine(manifest_type):
            raise RuntimeError(_.WIDEVINE_REQUIRED)
        headers = {
            'nv-authorizations': content_token,
            'nv-tenant-id': 'nagra',
        }
        ia = plugin.Widevine(
            license_key=WIDEVINE_URL,
            license_headers=headers,
            manifest_type=manifest_type,
            mimetype=(
                'application/dash+xml'
                if '.mpd' in playback_url
                else 'application/vnd.apple.mpegurl'
            ),
        )

    return plugin.Item(
        label=title,
        path=playback_url,
        playable=True,
        headers=headers,
        inputstream=ia,
        mimetype=(
            'application/dash+xml'
            if '.mpd' in playback_url
            else 'application/vnd.apple.mpegurl'
        ),
        info={'mediatype': 'video'},
    )


def _ensure_widevine(manifest_type):
    try:
        import inputstreamhelper
    except ImportError as error:
        xbmc.log(
            'ERTflix: inputstreamhelper is unavailable: {0}'.format(error),
            xbmc.LOGWARNING,
        )
        xbmcgui.Dialog().ok(_.WIDEVINE_REQUIRED, _.WIDEVINE_MISSING)
        return False

    try:
        available = inputstreamhelper.Helper(
            manifest_type,
            drm='com.widevine.alpha',
        ).check_inputstream()
    except (OSError, RuntimeError, ValueError) as error:
        xbmc.log(
            'ERTflix: Widevine availability check failed: {0}'.format(error),
            xbmc.LOGWARNING,
        )
        available = False

    if not available:
        xbmcgui.Dialog().ok(_.WIDEVINE_REQUIRED, _.WIDEVINE_MISSING)
    return bool(available)
