# FAOSTAT, Fiji

Source: FAOSTAT bulk download, Production_Crops_Livestock_E_All_Data_(Normalized).zip (https://bulks-faostat.fao.org/production/), downloaded 26 December 2026. Annual, 1961-2024.

- `faostat_fiji_production_raw.csv`: every Fiji row of the file, as published.
- `fiji_target_crops_long.csv`: production (t), area harvested (ha) and yield for sugar cane, raw sugar, cassava, taro, sweet potato, yams, other roots and tubers, roots and tubers total, and ginger.

Flags (production): A official, E estimated by FAO, X from an international organisation. Sugar cane is official in all 64 years. About 20% of the root crop years are FAO estimates (cassava 13 of 64, taro 13, sweet potato 24, yams 15), to be kept in mind when the effect of El Niño is estimated for them.

Kava (yaqona) is not in FAOSTAT ("Pepper (Piper spp.)" is black pepper, not kava). See ../sources.md.
