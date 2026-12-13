# Japan Forest Tools

[日本語](README.md)

A QGIS plugin for downloading and visualizing Japanese forest open data.

## Data sources

- Forestry Agency: tree-species polygons, elevation tiles, CS relief maps and slope maps where available.
- National Land Information: national forests and forest areas.
- Prefectural forest planning maps: compartments (rinpan) and subcompartments (shohan).
- OpenStreetMap: forest roads, agricultural tracks and footpaths.

Tree-species data is available for Tochigi, Kanagawa, Toyama, Shiga, Kyoto,
Osaka, Hyogo, Tottori, Hiroshima, Ehime, Kochi and Nagasaki, subject to the
datasets published by the G-Spatial Information Center. Forest planning maps
are available for Nagasaki, Kumamoto and the Watarase River area of Tochigi.
Coverage varies by dataset; elevation and relief tiles may fall back to GSI.

## Installation and use

1. In the QGIS plugin manager, search for **Japan Forest Tools** and install it.
2. Open **Japan Forest Tools** from its toolbar button or plugin menu.
3. Set the current map extent to the area of interest.
4. Choose a prefecture, or use **Detect from map view**.
5. Select the required data and click **Get selected data**.

For tree-species polygons, vector tiles display quickly with a simplified
legend. GeoPackage downloads include full attribute data; select the planning
districts you need. Large first-time downloads may take a while. The Settings
tab controls layer opacity and CS relief color tints.

## Interface language

The plugin follows QGIS's interface-language override, or the system locale
when no override is enabled. Japanese sessions retain the Japanese interface;
other languages use English. Restart QGIS after changing its interface language.
The toolbar button and main window use the product name **Japan Forest Tools**.

The English catalog is maintained in `i18n/en.ts`. Plugin ZIPs can read it
directly, so no additional Python packages or Qt Linguist build step are needed.
Numbered placeholders such as `{0}` must be retained when editing translations.

Only presentation text is translated: controls, messages, progress, prefecture
selectors, new layer names and known species in legends. Japanese field names,
feature values, API queries, source-layer identifiers, URLs and region matching
remain unchanged. Downloaded proper names may still appear in Japanese.
Existing layers retain their names; opacity and color controls recognize both
Japanese and English names, regardless of the current UI language.

## Development checks

The translation tests run without a QGIS installation:

```bash
python3 -m unittest discover -s tests -v
```

For a GUI check, open each of the five tabs in English and Japanese, detect a
prefecture, inspect the GeoPackage district list, load a small tile/vector
dataset and check the layer-opacity and CS color controls. Source-data names
and filters must remain unchanged while their display labels are translated.

## License and author

GPL-3.0. Original plugin by Link Field.

- [Original project](https://github.com/akitaneko1127/japan_forest_tools)
- [Issue tracker](https://github.com/akitaneko1127/japan_forest_tools/issues)
