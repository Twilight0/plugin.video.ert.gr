# -*- coding: utf-8 -*-

'''
    ERTflix Addon
    Author Twilight0

    SPDX-License-Identifier: GPL-3.0-only
    See LICENSES/GPL-3.0-only for more information.
'''

import json
import time

import xbmc

from .cache import cache
from .constants import API_BASE, IMAGE_BASE, TENANT_HEADERS, DEVICE_HEADERS
from .network import Session
from .settings import settings
from .storage import userdata


_session = None


def new_session():
    global _session
    _session = Session(headers=TENANT_HEADERS, timeout=20)


def _get_session():
    if _session is None:
        new_session()
    return _session


def _lang_code():
    choice = settings.CONTENT_LANG.value
    if choice == '1':
        return 'el_GR'
    if choice == '2':
        return 'en_GB'
    try:
        return 'el_GR' if 'Greek' in xbmc.getInfoLabel('System.Language') else 'en_GB'
    except Exception:
        return 'el_GR'


def content_lang():
    return _lang_code()


def _base_headers(token=None):
    headers = dict(TENANT_HEADERS)
    headers['Accept-Language'] = _lang_code()
    if token:
        headers['Authorization'] = 'Bearer ' + token
    headers.update(DEVICE_HEADERS)
    return headers


def _get_json(url, headers, params=None, timeout=20):
    response = _get_session().get(url, params=params, headers=headers, timeout=timeout)
    response.raise_for_status()
    return response.json()


def _post_json(url, payload, headers, timeout=20):
    response = _get_session().post(
        url,
        json=payload,
        headers=headers,
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def session_token():
    now = time.time()
    token = userdata.get('ertflix_access_token')
    expiry = userdata.get('ertflix_token_expiry', 0)
    if token and now < expiry - 600:
        return token

    data = _post_json(
        API_BASE + 'ias/v2/anonymoustoken',
        {},
        {'Content-Type': 'application/json', 'Accept': '*/*', **TENANT_HEADERS},
    )
    token = data['access_token']
    expiry = now + int(data.get('expires_in', 3888000))
    userdata.set('ertflix_access_token', token)
    userdata.set('ertflix_token_expiry', expiry)
    return token


def api_get(path, params=None):
    return _get_json(API_BASE + path, _base_headers(session_token()), params=params)


def image_url(kind, ref, role, aspect='16x9', width=400):
    return '{0}{1}/{2}/{3}?aspect={4}&width={5}&imageFormat=webp'.format(
        IMAGE_BASE,
        kind,
        ref,
        role,
        aspect,
        width,
    )


def channel_logo(channel_id, width=400):
    return image_url('Channel', channel_id, 'Logo', aspect='1x1', width=width)


@cache.cached(60 * 5)
def hierarchy(parental=18):
    return api_get(
        'contentdelivery/v1/templateviews/hierarchy',
        {'lang': _lang_code(), 'parental': parental},
    )


@cache.cached(60 * 5)
def guest_templates(parental=18):
    data = hierarchy(parental=parental)
    for template in data.get('templates', []):
        if template.get('name') == 'Guest':
            return {
                child.get('name'): child.get('id')
                for child in template.get('children', [])
                if child.get('name') and child.get('id')
            }
    return {}


@cache.cached(60 * 5)
def template_summary(template_id, parental=18):
    return api_get(
        'contentdelivery/v1/templatesummary/{0}'.format(template_id),
        {'lang': _lang_code(), 'parental': parental},
    )


@cache.cached(60 * 5)
def rail_contents(template_id, rail_id, parental=18, page=1, limit=36):
    return api_get(
        'contentdelivery/v1/templateviews/{0}/rails/{1}'.format(template_id, rail_id),
        {'lang': _lang_code(), 'parental': parental, 'page': page, 'limit': limit},
    )


@cache.cached(60 * 5)
def btv_services():
    return api_get(
        'metadata/delivery/ERT/btv/services',
        {'filter': json.dumps({'locale': _lang_code()}, separators=(',', ':'))},
    )


def epg_now(channel_csv):
    return api_get(
        'metadata/v1/epg/now',
        {'channel': channel_csv, 'next': True, 'lang': _lang_code()},
    )


@cache.cached(60 * 5)
def vod_mediacard(vod_id):
    return api_get(
        'metadata/v1/vod/{0}/mediacard'.format(vod_id),
        {'deviceType': 'SmartTV', 'lang': _lang_code()},
    )


@cache.cached(60 * 5)
def series_seasons(series_ref, locale=None):
    return api_get(
        'metadata/delivery/ERT/vod/series',
        {
            'filter': json.dumps(
                {'seriesRef': series_ref, 'locale': locale or _lang_code()},
                separators=(',', ':'),
            ),
            'sort': '[["SeasonNumberNumeric", 1]]',
            'offset': 0,
            'limit': 300,
        },
    )


@cache.cached(60 * 5)
def season_episodes(season_ref, locale=None, limit=300, offset=0):
    return api_get(
        'metadata/delivery/v2/ERT/vod/editorials',
        {
            'filter': json.dumps(
                {'editorial.seasonRef': season_ref, 'locale': locale or _lang_code()},
                separators=(',', ':'),
            ),
            'sort': '[["editorial.episodeNumber", 1]]',
            'offset': offset,
            'limit': limit,
        },
    )


@cache.cached(60 * 5)
def search(q, page=1, limit=18, parental=18):
    return api_get(
        'contentdelivery/v1/templateviews/Search',
        {
            'q': q,
            'page': page,
            'limit': limit,
            'lang': _lang_code(),
            'parental': parental,
        },
    )


def playout_token(drm_id, stream_url):
    return api_get(
        'urlbuilder/v1/playout/content/token',
        {'content_id': drm_id, 'type': 'account', 'content_URL': stream_url},
    )


def resolve_stream(stream_url, drm_id=None):
    if not drm_id:
        return stream_url, None
    data = playout_token(drm_id, stream_url)
    url = data.get('playbackUrl') or data.get('cdnAccessToken') or stream_url
    token = None
    try:
        token = data['contentAuthToken']['content_token']
    except (KeyError, TypeError):
        pass
    return url, token


def _smarttv_tech(technicals):
    for technical in technicals or []:
        if 'SmartTV' in (technical.get('deviceType') or []):
            try:
                av = technical['media']['AV_PlaylistName']
                if av.get('uri'):
                    return av['uri'], av.get('drmId')
            except (KeyError, TypeError):
                continue
    return None, None


def episode_to_stream(episode):
    url, drm = _smarttv_tech(episode.get('technicals'))
    if url:
        return url, drm
    media = episode.get('media')
    if isinstance(media, list) and media:
        return media[0].get('uri'), media[0].get('drmId')
    if isinstance(media, dict):
        return media.get('uri'), media.get('drmId')
    return None, None


def rail_item_kind(item):
    cid = item.get('id') or item.get('contentRef') or ''
    if item.get('seriesRef') or (cid.endswith('_E0') and item.get('type') == 'editorial'):
        series = item.get('seriesRef') or (
            item.get('MasterSeries') if isinstance(item.get('MasterSeries'), str) else None
        )
        if not series and cid.endswith('_E0'):
            series = cid[:-3]
        return 'series', series or cid
    if item.get('type') == 'series' or item.get('MasterSeries'):
        ref = item.get('MasterSeries') if isinstance(item.get('MasterSeries'), str) else cid
        return 'series', ref
    return 'vod', cid
