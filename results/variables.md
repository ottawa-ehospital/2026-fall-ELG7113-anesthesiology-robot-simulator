# Variables and units

## Pre-op profile

| Variable | Unit or values |
|---|---|
| Age | years |
| Height | cm |
| Weight | kg |
| Hours fasted | h |
| Resting MAP | mmHg |
| Resting heart rate | bpm |
| Sex used by the PK model | female / male parameter set |
| Surgical urgency | elective / urgent |
| Reflux, aspiration risk, family history of heart failure | yes/no |

## Trace CSV

| Column | Unit or values |
|---|---|
| `t` | s |
| `stage` | phase label |
| `bis` | index (0–100) |
| `bis_true` | index (0–100) |
| `bis_target` | index (0–100) |
| `ce` | mg/L |
| `plasma` | mg/L |
| `propofol_total` | mg |
| `etco2` | mmHg |
| `peak` | cmH₂O |
| `rr_before` | breaths/min |
| `map_cuff` | mmHg |
| `cuff_at` | s |
| `map_actual` | mmHg |
| `iap` | mmHg |
| `hr` | beats/min |
| `spo2` | % |
| `fio2_before` | fraction (0–1) |
| `temp` | °C |
| `tof_count` | twitches (0–4) |
| `tof_ratio` | ratio (0–1) |
| `pain` | score (0–10) |
| `nausea` | score (0–10) |
| `head_up` | yes/no |
| `rr` | breaths/min |
| `spont_rr` | breaths/min |
| `minute_vent` | L/min |
| `fio2` | fraction (0–1) |
| `warming` | level (0 off, 1 maintenance, 2 high) |
| `iap_setting` | mmHg |
| `propofol_rate` | mg/min |
| `propofol_interval` | mg |
| `bis_filtered` | index (0–100) |
| `ce_target` | mg/L |
| `reversed` | yes/no |
| `extubated` | yes/no |
| `ref_etco2` | mmHg |
| `ref_map` | mmHg |

## Actions CSV

| Column | Unit or values |
|---|---|
| `t` | s |
| `stage` | phase label |
| `loop` | panel label |
| `rule` | rule ID |
| `observed` | text with measurement units |
| `action` | text |
| `reassess` | text |
| `sources` | source IDs |
| `rate` | mg/min |
| `before` | settings in their own units |
| `after` | settings in their own units |
| `amount` | mg |
| `followup_t` | s |
| `followup` | text with measurement units |
