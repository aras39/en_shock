## The task

Each item is one monthly market report of the Philippine Electricity Market Corporation (PEMC) Market Surveillance
Committee, for one billing month (26th of the previous month to the 25th). The item id names the report (e.g.
MMAR_2016-03 = March 2016 billing month). The text is the report's most relevant pages, marked [page NNN]; pages of
scanned reports were read by OCR, so digits can be garbled.

Record, for the report's OWN billing month only, the monthly AVERAGE of each value below, exactly as the report states it.
Rules:
- Use only values for the report's own billing month. Never take the previous month, the same month a year earlier,
  a weekly, daily, hourly, peak, maximum or minimum value, a price band or a price cap level (e.g. PhP32,000/MWh).
- Leave a field empty if the report does not state that monthly average in its text or a readable table. Never compute,
  estimate or read a value off a chart. If OCR digits are garbled or ambiguous, leave the field empty.
- Numbers without thousands separators. Prices in PHP/MWh (if a report gives PHP/kWh, multiply by 1000).
- "System" means the whole market as the report defines it (Luzon-Visayas, or Luzon-Visayas-Mindanao, or "system").
  If an early report covers only Luzon and calls it the market price, put it under Luzon, not system.
- Price = load-weighted average price (LWAP) or, in early reports, the average market price / generator price that the
  report gives as the month's average. Say which in the note if it is not LWAP.
- Grid values (luz, vis, min) only where the report gives that grid's own monthly average; Mindanao joined the market in 2023.
- Demand = average system demand in MW (not energy in MWh). Supply margin = average supply margin in MW.
- Outage = average capacity on outage in MW (all plant types), and the average hydro capacity on outage if stated.
- Secondary price cap (SPC) and administered price (AP) = percentage of trading intervals (or of time) in the month under
  that pricing condition, by grid (spc_luz, spc_vis, spc_min; ap_luz, ap_vis, ap_min). If the report gives only one market-wide
  figure, put it under Luzon and say so in the note. 0 only where the report states 0 or none; otherwise empty.
- Spot exposure = the percentage of load bought from the spot market, if stated as a monthly average.
- In the note (at most 20 words): the page numbers used, which price measure, and anything unusual (e.g. market
  suspended, grid covered).

## The fields

- "ym": text
- "lw_sys": a number
- "lw_luz": a number
- "lw_vis": a number
- "lw_min": a number
- "dem_sys": a number
- "dem_luz": a number
- "dem_vis": a number
- "dem_min": a number
- "sm_sys": a number
- "sm_luz": a number
- "sm_vis": a number
- "sm_min": a number
- "out_tot": a number
- "out_hyd": a number
- "spot": a number
- "spc_luz": a number
- "spc_vis": a number
- "spc_min": a number
- "ap_luz": a number
- "ap_vis": a number
- "ap_min": a number
- "note": text
- "quote": four to ten words in a row, copied from the item, on which the answer rests; null where it rests on something that the item leaves out
