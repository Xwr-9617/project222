# Project Flow Verified

This document reconciles two sources:

- The actual code and output files under `D:\project222`
- The full work log and later summary layers in `工作小结.docx`

The goal is not to pretend this repo has one clean pipeline. The goal is to identify:

- what the project is doing
- which flows are trustworthy
- which scripts are primary
- which scripts are historical, experimental, or just for checking
- how to read the docx without over-trusting one section

## 1. What This Project Is

This is a research workspace, not a conventional software application.

Core topic:

- Spatial mismatch between elderly public service accessibility and housing price / SES in Tianjin main urban districts

Study area:

- Tianjin central six districts
- Heping
- Hedong
- Hexi
- Nankai
- Hebei
- Hongqiao

Core demand group:

- Population aged 65+

Facility groups:

- Primary healthcare
- Tertiary hospitals
- Parks
- Markets

Core methods:

- 2SFCA
- Spearman correlation
- Bivariate LISA
- Moran's I
- Transit accessibility extension
- Mechanism diagnosis for accessibility deserts

## 2. Important Reality Check

This repo contains multiple project stages mixed together.

It should be understood as:

1. Early market-focused line
2. Expanded walking analysis for multiple facilities
3. Elderly-weighted rerun and transit extension
4. Mechanism explanation and paper outputs

Do not treat the whole repo as a single clean end-to-end pipeline.

## 3. How to Read the Docx

The docx is not uniform. Later sections do matter, but they should not all be read the same way.

### 3.1 Lines 1-292: Chronological Work Logs

These are the twelve numbered work summaries.

Best use:

- early and middle-stage chronology
- how the market branch evolved
- which datasets appeared in sequence
- which concrete problems were discovered over time

Limit:

- they do not fully describe the final current-stage status of the whole project

### 3.2 Lines 294-402: Transitional Handoff

This section mainly reflects the project state right after the first twelve work logs were summarized.

Best use:

- understanding the project at that transition point
- seeing what was still pending at that time

Limit:

- it under-represents later completed branches

### 3.3 Lines 403-687: Later Project Summary

This section goes beyond the first twelve work logs and includes later-stage work.

Best use:

- recognizing that walking, transit, and mechanism branches were all part of the later project
- understanding the intended paper narrative

Limit:

- some script names are conceptual, not literal repo filenames
- some parameter descriptions do not exactly match the current code

### 3.4 Lines 688-849: Research OS / Current-State Summary

This section is the strongest signal of the current late-stage status.

Best use:

- identifying current outputs and conclusions
- recognizing that transit, accessibility-desert diagnosis, aging correlation, and district statistics were completed
- understanding that the project has reached paper-integration stage

Limit:

- its script graph is conceptual rather than a literal map of this repo

### 3.5 Practical Reconciliation Rule

When there is a conflict, use this order:

1. Existing output files and current scripts in the repo
2. The chronological work logs for early and middle-stage chronology
3. The later project-summary and Research OS sections for current late-stage status, when corroborated by repo files
4. The transitional handoff section for historical context

In short:

- do not rely only on the first twelve work logs
- do not trust every later summary line literally
- use the whole docx in layers

## 4. Current-State Conclusion After Full Reconciliation

After considering the whole docx instead of only the first twelve logs, the best reading is:

- data preparation is complete
- the market topic branch is complete
- the multi-facility walking branch is complete in the repo
- the elderly-weighted rerun branch exists and is largely complete
- the transit branch is complete
- the mechanism explanation branch is complete
- the remaining work is mostly paper integration, figure cleanup, and writing

This matches the later summary sections much better than the earlier transition document does.

## 5. Verified Main Flows

### 5.1 Data Preparation Flow

This is the most credible early-stage data preparation chain:

1. `tianchong_xiaoqu_location.py`
   Output:
   - `xiaoqu_unmatched_geocoded.csv`
   - `xiaoqu_final.csv`

2. `xiaoqu_street2.py`
   Output:
   - `xiaoqu_with_street.csv`
   - `xiaoqu_with_street_tmp.csv`

3. `street_clean_with_xiaoqu.py`
   Output:
   - `xiaoqu_final_v2.csv`

4. `street_with_coords.py`
   Output:
   - `street_with_coords.csv`

5. `hospital_clean.py`
   Output:
   - `poi_clinic_clean.csv`
   - `poi_hospital_clean.csv`
   - `poi_park_clean.csv`

6. Market reconstruction line:
   - `market_adress.py`
   - `filter_main_districts.py`
   - `validate_filtering.py`
   - `market_final.py`

   Final trusted market outputs:
   - `final_market_A.csv`
   - `final_market_B.csv`

### 5.2 Early Market Topic Flow

This is a real and mostly complete standalone analysis branch.

1. `2sfca_3.py`
   Output:
   - `result_2sfca_A.csv`

2. `2sfca_4.py`
   Output:
   - `result_2sfca_B.csv`

3. `sensitivity.py`
   Output:
   - `result_sensitivity.csv`
   - `sensitivity_summary.csv`
   - `sensitivity_district_A.csv`
   - `sensitivity_district_B.csv`

4. `moran_results.py`
   Output:
   - `moran_results.csv`

5. `street_lisa.py`
   Output:
   - `result_lisa.csv`

This branch is important because the work log confirms that market accessibility was completed first and used as a major analytical anchor.

### 5.3 Multi-Facility Walking Analysis Flow

This is the expanded walking branch for multiple facilities.

Important note:

- the transitional handoff still treats some of this branch as pending
- the later project summary, Research OS, current scripts, and current outputs indicate that this branch is already materially completed in the repo

1. `run_2sfca_3facilities.py`
   Intended outputs:
   - `result_2sfca_clinic.csv`
   - `result_2sfca_hospital.csv`
   - `result_2sfca_park.csv`

2. Market results are taken from the market topic flow:
   - `result_2sfca_B.csv` for the merged main table

3. `merge_main_tables.py`
   Output:
   - `street_analysis_main.csv`
   - `xiaoqu_analysis_main.csv`

4. `spearman_analysis.py`
   Output:
   - `spearman_street.csv`
   - `spearman_permutation.csv`
   - `spearman_xiaoqu.csv`

5. `bivariate_lisa.py`
   Output:
   - `bivariate_lisa_results.csv`
   - `bivariate_lisa_summary.csv`
   - `bivariate_lisa_global.csv`

6. `make_summary_table.py`
   Output:
   - `table1_spearman_moranI.csv`
   - `table2_bivariate_lisa_summary.csv`
   - `table3_key_streets.csv`

7. `make_maps.py`
   Output:
   - `map_interactive.html`
   - `map_static_accessibility.png`
   - other walking-map outputs

### 5.4 Elderly-Weighted Walking Rerun

This is a later branch that recalculates walking accessibility with elderly population weighting.

1. `run_2sfca_elder.py`
   Output:
   - `result_2sfca_clinic_elder.csv`
   - `result_2sfca_hospital_elder.csv`
   - `result_2sfca_park_elder.csv`
   - `result_2sfca_market_elder.csv`
   - `street_analysis_elder.csv`

2. `bivariate_lisa_elder.py`
   Output:
   - `bivariate_lisa_elder_global.csv`
   - `bivariate_lisa_elder_results.csv`
   - `table2_bivariate_lisa_summary_elder.csv`
   - `table3_key_streets_elder.csv`

3. `make_maps_elder_final.py`
   Output:
   - `map_interactive_elder.html`
   - `map_static_accessibility_elder.png`
   - `map_static_lisa_elder.png`
   - `map_static_lisa_park_elder.png`

### 5.5 Transit Accessibility and Mechanism Flow

This is the later transit branch and mechanism explanation branch.

Important note:

- this branch is not just a future plan
- the later docx sections and the repo outputs both indicate that this is part of the current finished analytical stage

1. `transit_2sfca.py`
   Output:
   - `transit_2sfca_results.csv`
   - cache files under root such as `cache_*_step1.json` and `cache_*_step2.json`

2. `transit_analysis.py`
   Output:
   - `transit_analysis_merged.csv`

3. `transit_lisa.py`
   Output:
   - `transit_lisa_results.csv`

4. `make_transit_maps.py`
   Output:
   - `map_transit_interactive.html`
   - `map_transit_lisa_compare.png`
   - transit map figures

5. Mechanism and interpretation scripts:
   - `accessibility_desert_diagnosis.py`
   - `aging_accessibility_correlation.py`
   - `district_accessibility_stats.py`
   - `amap_transit_supply.py`
   - `osm_transit_supply.py`

## 6. Script Categories

### 6.1 Primary Scripts

These are the scripts most worth keeping in a trusted project map:

- `tianchong_xiaoqu_location.py`
- `xiaoqu_street2.py`
- `street_clean_with_xiaoqu.py`
- `street_with_coords.py`
- `hospital_clean.py`
- `market_final.py`
- `2sfca_3.py`
- `2sfca_4.py`
- `sensitivity.py`
- `moran_results.py`
- `street_lisa.py`
- `run_2sfca_3facilities.py`
- `merge_main_tables.py`
- `spearman_analysis.py`
- `bivariate_lisa.py`
- `make_summary_table.py`
- `make_maps.py`
- `run_2sfca_elder.py`
- `bivariate_lisa_elder.py`
- `make_maps_elder_final.py`
- `transit_2sfca.py`
- `transit_analysis.py`
- `transit_lisa.py`
- `make_transit_maps.py`
- `accessibility_desert_diagnosis.py`
- `aging_accessibility_correlation.py`
- `district_accessibility_stats.py`
- `amap_transit_supply.py`

### 6.2 One-Time Preparation / Manual-Heavy Scripts

- `market_adress.py`
- `filter_main_districts.py`
- `validate_filtering.py`
- `poi_sanjia_final_v2.py`
- `poi_sanjia_final_v3.py`

These are useful, but they belong more to data curation than to stable rerun flow.

### 6.3 Historical or Experimental Scripts

These appear to be older, alternative, or partially replaced versions:

- `2sfca.py`
- `2sfca_1.py`
- `2sfca_2.py`
- `bivariate_lisa_elder_2.py`
- `hospital_clean2.py`
- `market_v2.py`
- `make_maps_elder.py`
- `sanjia_2sfca_final_v1_0305.py`
- `transit_heping.py`
- `osm1.py`
- `osm2.py`
- `osm3.py`
- `osm4.py`
- `osm5.py`
- `osmnx_1_bus.py`
- `park_2sfca_1000.py`

### 6.4 Checking / Debug / Temporary Scripts

Almost all of the following should be treated as support scripts, not primary workflow:

- files starting with `check`
- files starting with `test`
- files starting with `debug`
- `bug.py`
- `ccc.py`
- `new_0301_check.py`
- `1500m_blank.py`

## 7. Known Inconsistencies That Must Be Remembered

### 7.1 There Is No Single Stable Parameter Set Across All Files

Different scripts and summaries use different parameter setups, including:

- `875m`
- `1000m`
- `1200m`
- `1500m`
- binary threshold
- Gaussian decay

Do not describe the repo as if one parameter system governs every stage.

### 7.2 Market Input Mismatch in the Elderly Rerun Branch

The work log strongly supports:

- `final_market_A.csv` and `final_market_B.csv` are the trusted market inputs

But `run_2sfca_elder.py` appears to read:

- `poi_market.csv`

This means the market part of the elderly rerun branch may not fully follow the final market definition unless manually corrected.

### 7.3 Some Names in the Docx Are Abstract Handoff Names, Not Real Repo Files

The docx includes names like:

- `get_districts.py`
- `get_pois.py`
- `calculate_accessibility_elder.py`

These should not be assumed to exist in this repo.

They describe logical modules, not necessarily current filenames.

### 7.4 The Docx Has Four Different Layers, Not One

The file includes:

- chronological work logs
- a transitional handoff
- a later project summary
- a Research OS style current-state summary

The right approach is layered reading, not choosing one block and ignoring the rest.

### 7.5 Later Summaries Reflect Real Later Work, But Not Always with Real Filenames

The later sections are useful because they reflect work that appears to have been completed after the first twelve summaries, including:

- transit accessibility
- accessibility-desert diagnosis
- aging correlation
- district-level statistics
- paper-integration status

But they often rename modules conceptually, so they should be mapped back to actual repo files before use.

## 8. Recommended Rerun Orders

### 8.1 Fastest Reproduction From Current Cleaned Data

Use this if the goal is to reproduce the current main outputs without rebuilding everything from raw sources.

1. `run_2sfca_3facilities.py`
2. `2sfca_3.py`
3. `2sfca_4.py`
4. `merge_main_tables.py`
5. `spearman_analysis.py`
6. `bivariate_lisa.py`
7. `make_summary_table.py`
8. `make_maps.py`
9. `run_2sfca_elder.py`
10. `bivariate_lisa_elder.py`
11. `make_maps_elder_final.py`
12. `transit_2sfca.py`
13. `transit_analysis.py`
14. `transit_lisa.py`
15. `make_transit_maps.py`
16. `accessibility_desert_diagnosis.py`
17. `aging_accessibility_correlation.py`
18. `district_accessibility_stats.py`
19. `amap_transit_supply.py`

### 8.2 Rebuild From Earlier Data-Preparation Stage

Use this if the goal is to reconstruct the project from the preparation stage onward.

1. `tianchong_xiaoqu_location.py`
2. `xiaoqu_street2.py`
3. `street_clean_with_xiaoqu.py`
4. `street_with_coords.py`
5. `hospital_clean.py`
6. `market_adress.py`
7. `filter_main_districts.py`
8. `validate_filtering.py`
9. `market_final.py`
10. Then continue with the fast reproduction order

## 9. Bottom-Line Interpretation

The most accurate description of this repo is:

- a real research workbench
- developed in multiple iterations
- with a completed market topic branch
- then expanded to four walking facilities
- then extended to elderly-weighted reruns, transit analysis, and mechanism diagnosis
- now apparently sitting in a late integration stage for paper writing

It is not best understood as a single polished software system.

The most accurate current-stage label is:

- paper integration / results consolidation stage

That is closer to the later docx sections than to the earlier transition-stage handoff.

## 10. Suggested Next Cleanup

If this repo is going to be maintained, the next useful cleanup would be:

1. create a single `README.md`
2. split scripts into folders:
   - `prep`
   - `walking`
   - `transit`
   - `plots`
   - `checks`
   - `archive`
3. mark one final authoritative market input
4. mark one final authoritative walking parameter set
5. mark one final authoritative elderly rerun entrypoint
