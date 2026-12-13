"""Presentation and data-identity regressions; no QGIS installation required."""

import ast
import importlib.util
from pathlib import Path
import re
import sys
import types
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


class Settings:
    values = {}

    def value(self, key, default=None, type=None):
        value = self.values.get(key, default)
        return type(value) if type is not None else value


class Locale:
    system_name = 'en_US'

    @classmethod
    def system(cls):
        return cls()

    def name(self):
        return self.system_name


qtcore = types.ModuleType('qgis.PyQt.QtCore')
qtcore.QSettings = Settings
qtcore.QLocale = Locale
qgis_modules = {'qgis': types.ModuleType('qgis'),
                'qgis.PyQt': types.ModuleType('qgis.PyQt'),
                'qgis.PyQt.QtCore': qtcore}
spec = importlib.util.spec_from_file_location('jft_translation_test', ROOT / 'translation.py')
translation = importlib.util.module_from_spec(spec)
with patch.dict(sys.modules, qgis_modules):
    spec.loader.exec_module(translation)


def load_method(path, class_name, name, namespace):
    tree = ast.parse((ROOT / path).read_text(encoding='utf-8'))
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name)
    method = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == name)
    module = ast.Module(body=[method], type_ignores=[])
    exec(compile(module, str(path), 'exec'), namespace)
    return namespace[name]


class TranslationTests(unittest.TestCase):
    def setUp(self):
        self.locale('en_US')

    def locale(self, system, override=None, enabled=False):
        Locale.system_name = system
        Settings.values = {'locale/overrideFlag': enabled}
        if override is not None:
            Settings.values['locale/userLocale'] = override
        translation.uses_english.cache_clear()

    def test_japanese_locale_retains_source_text(self):
        self.locale('ja_JP')
        self.assertEqual(translation.translate('樹種ポリゴン'), '樹種ポリゴン')

    def test_non_japanese_locale_falls_back_to_english(self):
        for locale in ('en_US', 'de_DE', 'pt_BR', 'fr-FR'):
            with self.subTest(locale=locale):
                self.locale(locale)
                self.assertEqual(translation.translate('樹種ポリゴン'), 'Tree species polygons')

    def test_qgis_override_takes_priority_over_system_locale(self):
        self.locale('de_DE', override='ja_JP', enabled=True)
        self.assertFalse(translation.uses_english())
        self.locale('ja_JP', override='en_US', enabled=True)
        self.assertTrue(translation.uses_english())

    def test_disabled_override_does_not_use_stale_user_locale(self):
        self.locale('de_DE', override='ja_JP', enabled=False)
        self.assertTrue(translation.uses_english())

    def test_locale_case_and_separator(self):
        self.locale('JA-jp')
        self.assertFalse(translation.uses_english())

    def test_all_catalog_entries_and_dynamic_placeholders(self):
        root = ET.parse(ROOT / 'i18n/en.ts').getroot()
        entries = root.findall('./context/message')
        self.assertGreater(len(entries), 200)
        for entry in entries:
            source = entry.findtext('source')
            target = entry.findtext('translation')
            with self.subTest(source=source):
                self.assertTrue(target)
                source_fields = set(re.findall(r'\{(\d+)\}', source))
                self.assertEqual(source_fields, set(re.findall(r'\{(\d+)\}', target)))
                count = max([int(field) for field in source_fields] + [-1]) + 1
                values = ['VALUE_' + str(index) for index in range(count)]
                self.assertEqual(translation.translate(source.format(*values)), target.format(*values))

    def test_all_prefectures_have_english_display_names(self):
        namespace = {}
        path = ROOT / 'core/data_source_manager.py'
        exec(compile(path.read_text(encoding='utf-8'), str(path), 'exec'), namespace)
        manager = namespace['DataSourceManager']()
        prefectures = manager.get_prefectures()
        self.assertEqual(len(prefectures), 47)
        for code, name in prefectures:
            with self.subTest(code=code):
                self.assertNotRegex(translation.translate(name), '[\u3040-\u30ff\u3400-\u9fff]')
                self.assertEqual(manager.get_prefecture_name(code), name)

    def test_dynamic_messages_translate_embedded_prefecture(self):
        self.assertEqual(translation.translate('※ 神奈川県は樹種ポリゴン対応済み'),
                         'Tree species polygons are available for Kanagawa.')

    def test_unknown_downloaded_place_names_are_preserved(self):
        self.assertEqual(translation.translate('安曇野市'), '安曇野市')

    def test_non_text_values_and_already_english_text_are_unchanged(self):
        for value in (None, 42, 'Japan Forest Tools', 'EPSG:4326'):
            self.assertEqual(translation.translate(value), value)

    def test_layer_controls_match_both_languages_in_any_locale(self):
        for locale in ('ja_JP', 'en_US', 'de_DE'):
            self.locale(locale)
            for name in ('CS立体図_14（林野庁）', 'CS relief map_14 (Forestry Agency)'):
                with self.subTest(locale=locale, name=name):
                    self.assertTrue(translation.matches_layer_name(name, 'CS立体図'))
            self.assertFalse(translation.matches_layer_name('DEM_14', 'CS立体図'))

    def test_toolbar_uses_product_name_in_both_languages(self):
        class Action:
            def __init__(self, text, parent):
                self.text = text
                self.triggered = types.SimpleNamespace(connect=lambda callback: None)

            def setStatusTip(self, text):
                self.status_tip = text

        method = load_method('plugin.py', 'JapanForestTools', 'initGui',
                             {'QAction': Action, '_en': translation.translate})
        for locale in ('ja_JP', 'en_US'):
            self.locale(locale)
            plugin = types.SimpleNamespace(
                iface=types.SimpleNamespace(mainWindow=lambda: None,
                                            addPluginToMenu=lambda *args: None),
                toolbar=types.SimpleNamespace(addAction=lambda action: None),
                menu='Japan Forest Tools', actions=[], run=lambda: None)
            method(plugin)
            self.assertEqual(plugin.action_main.text, 'Japan Forest Tools')

    def test_species_legend_is_english_but_filters_keep_japanese_values(self):
        class Style:
            def __getattr__(self, name):
                if name.startswith('set'):
                    return lambda value: setattr(self, name[3:], value)
                raise AttributeError(name)

        class Renderer:
            def setStyles(self, styles):
                self.styles = styles

        core = types.ModuleType('qgis.core')
        core.QgsVectorTileBasicRenderer = Renderer
        core.QgsVectorTileBasicRendererStyle = Style
        core.QgsFillSymbol = types.SimpleNamespace(createSimple=lambda properties: properties)
        core.QgsWkbTypes = types.SimpleNamespace(PolygonGeometry=2)
        method = load_method('core/forest_data_loader.py', 'ForestDataLoader',
                             '_apply_tree_species_style',
                             {'_en': translation.translate, 'log_info': lambda message: None})
        layer = types.SimpleNamespace(setRenderer=lambda renderer: setattr(layer, 'renderer', renderer))
        with patch.dict(sys.modules, {**qgis_modules, 'qgis.core': core}):
            method(object(), layer)
        first = layer.renderer.styles[0]
        self.assertEqual(first.StyleName, 'Japanese cedar (sugi)')
        self.assertIn('"樹種" = \'スギ\'', first.FilterExpression)
        self.assertIn('"解析樹種" = \'スギ\'', first.FilterExpression)
        self.assertNotIn('Japanese cedar', first.FilterExpression)


if __name__ == '__main__':
    unittest.main()
