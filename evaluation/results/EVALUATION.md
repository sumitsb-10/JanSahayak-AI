# JanSahayak AI — Evaluation Results

Generated: 2026-12-07T18:01:04.458501+00:00
Dataset: evaluation\dataset.json (29 cases)

> All values below are produced by `python evaluation/run_evaluation.py`.
> They are not estimates or projections.

## Summary

| Metric | Result |
|---|---|
| Eligibility decision accuracy | 29/29 (100.00%) |
| Rule extraction metadata completeness | 94/94 (100.00%) |
| Rule quotation verbatim grounding | 94/94 (100.00%) |
| Missing-information detection | 4/4 (100.00%) |
| Evidence reference completeness | 94/94 (100.00%) |
| API success rate (mocked pipeline) | 30/30 (100.00%) |
| Pytest suite | 165 passed, 0 failed, 25 skipped (7.82s) |

## API latency (local TestClient)

- Mean: 10.01 ms
- p50: 6.02 ms
- p95: 14.23 ms
- Max: 95.94 ms
- Scope: Local FastAPI TestClient; pipeline mocked; no live LLM or network calls.

## Accuracy by scenario

| Scenario | Correct | Total | Rate |
|---|---|---|---|
| age boundary - above maximum | 1 | 1 | 100.0% |
| age boundary - below minimum | 1 | 1 | 100.0% |
| age boundary - inclusive lower bound | 1 | 1 | 100.0% |
| age boundary - inclusive upper bound | 1 | 1 | 100.0% |
| age boundary - senior citizen below | 1 | 1 | 100.0% |
| age boundary - senior citizen inclusive | 1 | 1 | 100.0% |
| alternative pathway - girl child welfare | 1 | 1 | 100.0% |
| conflicting location and housing rules | 1 | 1 | 100.0% |
| conflicting scheme rules - exclusion wins | 1 | 1 | 100.0% |
| exclusion condition | 1 | 1 | 100.0% |
| exclusion condition - income taxpayer | 1 | 1 | 100.0% |
| free-text extraction - LPG alternative | 1 | 1 | 100.0% |
| free-text extraction - scholarship | 1 | 1 | 100.0% |
| free-text extraction - senior citizen | 1 | 1 | 100.0% |
| gender restriction | 1 | 1 | 100.0% |
| human verification required on matched rule | 1 | 1 | 100.0% |
| income above threshold | 1 | 1 | 100.0% |
| income below threshold | 1 | 1 | 100.0% |
| income boundary equality | 1 | 1 | 100.0% |
| location-restricted community scheme | 1 | 1 | 100.0% |
| missing mandatory document | 1 | 1 | 100.0% |
| missing mandatory information | 1 | 1 | 100.0% |
| missing mandatory information - LPG status | 1 | 1 | 100.0% |
| multiple alternative eligibility conditions | 1 | 1 | 100.0% |
| multiple alternative eligibility conditions - SECC | 1 | 1 | 100.0% |
| multiple alternatives all fail | 1 | 1 | 100.0% |
| positive maternity eligibility | 1 | 1 | 100.0% |
| profile validation / missing mandatory information | 1 | 1 | 100.0% |
| residential electricity consumer | 1 | 1 | 100.0% |

## Case results

| Case | Scheme | Expected | Actual | Correct |
|---|---|---|---|---|
| profile_incomplete_pmkisan | pm_kisan | NEEDS_MORE_INFORMATION | NEEDS_MORE_INFORMATION | YES |
| missing_mandatory_land | pm_kisan | NEEDS_MORE_INFORMATION | NEEDS_MORE_INFORMATION | YES |
| income_below_nsp | nsp_scholarship | POTENTIALLY_ELIGIBLE | POTENTIALLY_ELIGIBLE | YES |
| income_equal_nsp | nsp_scholarship | POTENTIALLY_ELIGIBLE | POTENTIALLY_ELIGIBLE | YES |
| income_above_nsp | nsp_scholarship | NOT_ELIGIBLE | NOT_ELIGIBLE | YES |
| age_lower_mudra | mudra_loan | POTENTIALLY_ELIGIBLE | POTENTIALLY_ELIGIBLE | YES |
| age_below_mudra | mudra_loan | NOT_ELIGIBLE | NOT_ELIGIBLE | YES |
| age_upper_atp | nps_atal_pension | POTENTIALLY_ELIGIBLE | POTENTIALLY_ELIGIBLE | YES |
| age_over_atp | nps_atal_pension | NOT_ELIGIBLE | NOT_ELIGIBLE | YES |
| alternative_standup_woman | standup_india | REQUIRES_HUMAN_REVIEW | REQUIRES_HUMAN_REVIEW | YES |
| alternative_all_fail_ujjwala | ujjwala_yojana | NOT_ELIGIBLE | NOT_ELIGIBLE | YES |
| exclusion_pmkisan_govt | pm_kisan | NOT_ELIGIBLE | NOT_ELIGIBLE | YES |
| exclusion_eshram_taxpayer | e_shram | NOT_ELIGIBLE | NOT_ELIGIBLE | YES |
| conflict_pmkisan_taxpayer | pm_kisan | NOT_ELIGIBLE | NOT_ELIGIBLE | YES |
| conflict_pmay_urban_kutcha | pmay_gramin | NOT_ELIGIBLE | NOT_ELIGIBLE | YES |
| senior_pmvvy_boundary | pmvvy | POTENTIALLY_ELIGIBLE | POTENTIALLY_ELIGIBLE | YES |
| senior_pmvvy_below | pmvvy | NOT_ELIGIBLE | NOT_ELIGIBLE | YES |
| missing_doc_pmkisan | pm_kisan | NEEDS_MORE_INFORMATION | NEEDS_MORE_INFORMATION | YES |
| gender_ujjwala_man | ujjwala_yojana | NOT_ELIGIBLE | NOT_ELIGIBLE | YES |
| missing_lpg_ujjwala | ujjwala_yojana | NEEDS_MORE_INFORMATION | NEEDS_MORE_INFORMATION | YES |
| pregnant_pmmvy | pm_matru_vandana | POTENTIALLY_ELIGIBLE | POTENTIALLY_ELIGIBLE | YES |
| alternative_ayushman_sc | ayushman_bharat | REQUIRES_HUMAN_REVIEW | REQUIRES_HUMAN_REVIEW | YES |
| housing_pmay_rural_kutcha | pmay_gramin | REQUIRES_HUMAN_REVIEW | REQUIRES_HUMAN_REVIEW | YES |
| girl_child_bbbp | bbbp_pc_pndt | REQUIRES_HUMAN_REVIEW | REQUIRES_HUMAN_REVIEW | YES |
| rural_road_pmgsy | pmgsy | REQUIRES_HUMAN_REVIEW | REQUIRES_HUMAN_REVIEW | YES |
| rooftop_solar_surya_ghar | pm_surya_ghar | REQUIRES_HUMAN_REVIEW | REQUIRES_HUMAN_REVIEW | YES |
| description_only_senior | pmvvy | POTENTIALLY_ELIGIBLE | POTENTIALLY_ELIGIBLE | YES |
| description_only_ujjwala | ujjwala_yojana | POTENTIALLY_ELIGIBLE | POTENTIALLY_ELIGIBLE | YES |
| description_only_nsp | nsp_scholarship | POTENTIALLY_ELIGIBLE | POTENTIALLY_ELIGIBLE | YES |

**Failures:** 0

## Interpretation and limitations

- The dataset is synthetic and curated against the scheme documents in `data/sample_schemes.py`; it is not an independent external holdout.
- Eligibility is evaluated per expected scheme, not by live semantic retrieval.
- API reliability measures the FastAPI layer locally with the LLM pipeline mocked; it does not measure Gemini/Groq availability or network latency.
- PDF parsing, authentication, rate limiting, CORS and upload validation are covered by the pytest suite rather than this table.
