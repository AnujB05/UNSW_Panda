# LS29 addendum A (data protocol), written 2026-11-29 BEFORE any model is run on the clean data

## Datasets (sources recorded before the run)
- BEIJING: UCI 501 "Beijing Multi-Site Air Quality" (Chen 2017, CC BY 4.0), PRSA2017_Data_20130301-20170228.zip, 12 stations x hourly, 2013-03-01..2017-02-28 (35,064 rows each). Sampling 1 h -> net type "E".
- MELBOURNE: City of Melbourne "Pedestrian Counting System (counts per hour)" via data.vic.gov.au, CSV export of 2026-11-29 (1,632,294 rows, 102 sensors, 2024-11-29..2026-11-28). Sampling 1 h -> net type "E".
Neither dataset was opened in any development step. Only file shape/coverage (row counts, date range, per-sensor hour counts) was inspected, to confirm usability; no values were modelled.

## Confound controls (all decisions below depend only on RAW DATA properties, never on any forecast or metric)
1. NO FITTING on clean data: members (Panda, frozen ridge head, frozen rollout net E, seasonal mean), tau=0.2644, a=0.4, projection are all frozen from earlier work. The "last 20%" rule is therefore not a train/test split but a fixed evaluation region; no clean-data window informs any parameter. Net checkpoints were trained on chaotic systems + ETT/weather only (suite.load_T3), so no clean series is in any training set.
2. Series table. Beijing: 12 stations x 11 numeric variables (PM2.5, PM10, SO2, NO2, CO, O3, TEMP, PRES, DEWP, RAIN, WSPM; wind direction dropped as categorical), order station-alphabetical then variable order above. Melbourne: sensors in ascending location_id.
3. Time grid and NA: reindex to the full hourly grid; interpolate linearly across gaps of <=3 consecutive missing hours; any longer gap stays NA and invalidates every window that contains it. Window validity never uses outcome information.
4. Evaluation region: indices >= floor(0.8 n). Windows are 1280 contiguous steps (512 context + 768 horizon) wholly inside it. Valid starts = all starts with a NA-free window; per series take 8 starts at positions round(linspace(0, len(valid)-1, 8)) of the valid-start list.
5. Series eligibility (raw-data only, evaluated on the evaluation region): >=8 valid starts; std > 1e-6; fraction of exactly-zero values <= 0.5 (excludes intermittent series such as hourly RAIN, for which per-window z-normalisation by a near-zero context std is unstable; reported as excluded, not tuned); interpolated points <= 5%.
6. Selection of <=20 series per dataset: from the eligible ordered list take indices unique(linspace(0, len-1, 20).astype(int)) (the repo's rule). The manifest (which series, how many eligible, how many windows, how many interpolated points) is written to disk BEFORE the model run.
7. Clustering and dependence: windows within a series overlap heavily and Beijing stations share weather, so the PRIMARY uncertainty is the cluster bootstrap over series (as LS28); SENSITIVITY: Beijing re-bootstrapped over STATIONS (conservative). Datasets are pooled with equal weight; each dataset is also reported alone. No test is run on windows as if independent.
8. One run, one seed, no re-run after seeing results; failures reported as failures. Exclusions can only come from rules 3-5.
