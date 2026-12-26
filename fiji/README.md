# Fiji El Niño framework

Part of UNDRR's work on fiscal risk assessment through budget stress testing for Fiji. This folder holds the El Niño framework, kept apart from the Philippines work in this repository.

**Scope.** Agriculture first: sugar cane (and sugar), root crops (cassava, taro, sweet potato, yams) and kava. Other sectors (energy, possibly tourism) are to be chosen with the Government.

**Method.** The same as for the Philippines (ENSO methodology v5): the El Niño effect on production is estimated directly from the Relative Oceanic Niño Index (RONI), and through the weather (RONI to weather, then weather to production) for timing and checks. Shocks show the El Niño effect only, against a neutral path, and are driven by the C3S seasonal forecasts. In Fiji, El Niño mainly brings drought, above all in the dry season (May to October), when the cane crush also takes place.

**Where things are.**
- Code and small data: this branch (`fiji-elnino`), folder `fiji/`.
- Large data (ERA5, C3S): Azure Blob Storage, under `fiji/`. The workflow `fiji-azure-sync` copies `fiji/data` to Azure on each push.

See `data/sources.md` for the data and their status.
