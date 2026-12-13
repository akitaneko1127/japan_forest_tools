# -*- coding: utf-8 -*-
"""Translate presentation text without changing Japanese data identities.

Japanese QGIS sessions retain the source text. Other UI languages fall back
to the English Qt TS catalog. Reading the catalog directly also supports
plugin ZIPs which have not been built with Qt Linguist's lrelease command.
"""

from functools import lru_cache
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from qgis.PyQt.QtCore import QLocale, QSettings

_JAPANESE = re.compile('[\u3040-\u30ff\u3400-\u9fff]')
_PLACEHOLDER = re.compile(r'\{(\d+)\}')


@lru_cache(maxsize=1)
def uses_english():
    """Follow QGIS's locale override, otherwise the system locale.

    QGIS requires a restart when its interface language changes, so caching
    the selected language for the plugin session is intentional.
    """
    settings = QSettings()
    locale = ''
    if settings.value('locale/overrideFlag', False, type=bool):
        locale = settings.value('locale/userLocale', '', type=str)
    if not locale:
        locale = QLocale.system().name()
    language = str(locale).replace('-', '_').split('_')[0].lower()
    return language != 'ja'


@lru_cache(maxsize=1)
def _catalog():
    root = ET.parse(Path(__file__).parent / 'i18n' / 'en.ts').getroot()
    exact = {}
    rules = []
    for context in root.findall('context'):
        if context.findtext('name') != 'JapanForestTools':
            continue
        for message in context.findall('message'):
            source = message.findtext('source', '')
            element = message.find('translation')
            if element is None or element.get('type') in ('unfinished', 'obsolete', 'vanished'):
                continue
            target = element.text or ''
            if not source or not target:
                continue
            if not _PLACEHOLDER.search(source):
                exact[source] = target
                continue
            parts = []
            position = 0
            for match in _PLACEHOLDER.finditer(source):
                parts.append(re.escape(source[position:match.start()]))
                parts.append('(?P<p' + match.group(1) + '>.*?)')
                position = match.end()
            parts.append(re.escape(source[position:]))
            rules.append((re.compile(''.join(parts), re.DOTALL), target))
    # Single-kanji color names translate only as a complete label, so an
    # unfamiliar place name is not accidentally changed by a color entry.
    fragments = sorted(((source, target) for source, target in exact.items()
                        if len(source) > 1), key=lambda pair: len(pair[0]), reverse=True)
    return exact, rules, fragments


def _english_text(value, depth=0):
    if not isinstance(value, str) or not _JAPANESE.search(value):
        return value
    exact, rules, fragments = _catalog()
    if value in exact:
        return exact[value]
    if depth < 8:
        for pattern, target in rules:
            match = pattern.fullmatch(value)
            if match:
                fields = {name: _english_text(text, depth + 1)
                          for name, text in match.groupdict().items()}
                return _PLACEHOLDER.sub(lambda token: fields['p' + token.group(1)], target)
    result = value
    for source, target in fragments:
        result = result.replace(source, target)
    return result.replace('（', ' (').replace('）', ')').replace('：', ': ')


def translate(value):
    """Translate UI text only; unknown downloaded proper names stay intact."""
    return _english_text(value) if uses_english() else value


def matches_layer_name(layer_name, source_label):
    """Recognize original and English layer names in either UI language."""
    return source_label in layer_name or _english_text(source_label) in layer_name
