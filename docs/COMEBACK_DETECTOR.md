# CivicPulse AI — Problem Comeback Detector
CAT304 | USM | SDG 11 | v1.0.0 | Reference commit 308572c

## Installation and reproducibility
Only `complaint_intelligence/recurrence.py` is replaced. All other files in this archive are additions. Extract separately and copy into your repository root, preserving paths. Do not overwrite original Pattern Finder data, classifier, root-cause code or teammates' files. No additional dependencies beyond `requirements-pattern-finder.txt` are required. No GitHub changes were pushed.

PowerShell (repository root):
```powershell
git status --short
git branch --show-current
git log -1 --oneline
# Ensure poshen-intelligence and save uncommitted changes before copying files.
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements-pattern-finder.txt
& $py -m pip check
& $py -m pytest -q tests/test_comeback_detector.py
& $py -m pytest -q
& $py -m complaint_intelligence.comeback_detector.demo
& $py -m complaint_intelligence.comeback_detector.demo --combined
& $py -m complaint_intelligence.comeback_detector.evaluate --stage develop
& $py -m complaint_intelligence.comeback_detector.evaluate --stage test
# Only after reviewing results, explicitly activate the validated settings:
& $py -m complaint_intelligence.comeback_detector.evaluate --stage activate
# Restart application processes after activation.
```
The existing pinned MiniLM revision may need a download. Development writes `models/comeback_detector/threshold_lock.json`; test writes `final_test.json`. Activation copies frozen validated settings to the comeback configuration. Do not delete final results to retune on the same benchmark. The optional `--stage smoke` and `demo --smoke` use a lexical test double only, not a production fallback. No new classifier or joblib artifact is necessary.

## Research basis
1. Amorim & Cai (2015), *Modelling recurrent events: a tutorial for analysis in epidemiology*, https://doi.org/10.1093/IJE/DYU222 — gap-time analysis motivates measuring elapsed time after closure. This detector does not estimate survival, hazards or failure rates; those would require exposure, censoring and verified repair histories.
2. Esri, *Use Streetlight Management*, https://doc.arcgis.com/en/arcgis-solutions/latest/reference/use-streetlight-management.htm and FHWA asset management case studies https://www.fhwa.dot.gov/publications/research/safety/05073/chapt3.cfm — inventory, asset IDs and maintenance histories support repeat-maintenance investigation. No universal threshold is established.
3. Reimers & Gurevych (2019), *Sentence-BERT*, https://aclanthology.org/D19-1410/ and MiniLM model card https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 — embeddings facilitate efficient paraphrase comparison, not entailment or proven physical identity.
4. *Duplicate Report Detection in Urban Crowdsensing Applications for Smart City*, https://doi.org/10.1109/SMARTCITY.2015.54 — duplicate report matching differs from recurrence requiring closure. Papadakis et al., https://arxiv.org/abs/1905.06167 — entity resolution blocking reduces comparisons but may miss matches; measure blocking recall.
5. *Quantifying spatial under-reporting disparities in resident crowdsourcing*, https://doi.org/10.1038/s43588-023-00572-6 — resident reporting delays and rates vary spatially; complaint counts do not establish physical failure rates.
6. Penang Green Council https://www.pgc.com.my/en/report-environmental-issues/ and MBPP https://www.mbpp.gov.my/en/services/jabatan/jabatan-perkhidmatan-perbandaran — local maintenance scope informs recommendations. NYC 311 https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9 may inform simulation but provides no verified recurrence labels for Penang.
7. Saito & Rehmsmeier (2015), https://doi.org/10.1371/journal.pone.0118432 — precision and recall reveal rare-event performance better than accuracy alone. Scikit-learn https://scikit-learn.org/stable/common_pitfalls.html and https://scikit-learn.org/stable/modules/classification_threshold.html — isolate threshold development from test.

## Algorithm
Normalize with existing Pattern Finder utilities. Exclude self, duplicates, conflicting IDs, unsupported origins, invalid coordinates/timestamps, future reports and same verified incident. Real resident and municipal records may match, but never synthetic/real or NYC311. All supplied prior reports of a known incident must be resolved strictly before the new report; use latest closure. Unknown group identity permits individual closed-record matching, not exact count. Full history completeness and actual repair effectiveness cannot be guaranteed. Backend must enforce Penang boundaries and trusted identifiers.

Use the smaller category radius and history window for cross-category pairs; minimum compatibility 0.40. Verified matching assets may extend search to 250 m; verified different assets veto. Asset IDs must use canonical namespaces and comparable asset granularity. Connected distinct assets may require separate relation modelling. Compute cosine using existing CPU MiniLM encoder/cache. Score = min(1, 0.50 max(0,cosine) + 0.30 exp(-distance/(radius/2)) + 0.15 compatibility + 0.05 exp(-gap/window) + 0.12 if verified same asset). Minimum cosine 0.36, provisional threshold 0.68. Score is an evidence index, not probability. Strong matches less than one day after closure are flagged for reopening/premature closure review, not counted as recurrence. This can miss genuine short recurrences. Rank by decision, score, then shorter gap; no transitive merges. Unknown grouping means count null; all counts are restricted to supplied history.

| Category | Radius m | Window days |
|---|---:|---:|
| blocked_drain | 100 | 365 |
| flooding | 180 | 365 |
| pothole | 55 | 365 |
| illegal_dumping | 100 | 180 |
| streetlight_out | 40 | 365 |
| bad_odour | 120 | 180 |
These are provisional engineering assumptions: point assets use smaller radii; wider area effects use larger radii; transient waste/odour sources shorter windows. Validate with real asset positions, GPS uncertainty and officer records. Not derived from municipal statistics. No test-driven retuning was performed.

## API and integration
```python
from complaint_intelligence.recurrence import detect_recurrence
result = detect_recurrence(new_complaint, historical_records)
from complaint_intelligence.comeback_detector.integration import assess
combined = assess(new_complaint, all_historical_and_ongoing_records)
```
Preserves original signature; dictionary/Pydantic-like inputs accepted. Optional backend-only `incident_id` with `incident_id_verified=True`, and `asset_id` with `asset_id_verified=True`. Never accept verification flags from residents. Supply full relevant group histories including unresolved members, not only Pattern Finder's narrow resolved-history IDs. No ground-truth labels are read by inference. The integration adapter passes accepted sanitized history and ongoing related complaints to root cause. The root-cause module retains its own narrower 50 m, 7–365 day historical filter and rewards only officer-verified historical hypothesis IDs; the adapter never creates them. Some comeback matches will therefore not affect root-cause scoring. The combined output preserves them separately. The demo does not pass image evidence; integrate that independently with existing root-cause API. Production database retrieval must scale (e.g. PostGIS), preserve closure evidence and access controls.

Output includes status (`potential_recurrence`, `possible_ongoing_or_reopened`, `no_recurrence_detected`, `insufficient_evidence`), evidence score and type, ranked candidates with per-candidate decisions, time since closure, distance, semantic and category scores, distinct count or null, known and unidentified counts, explanation, warnings, recommendations, version, excluded records, eligible IDs and accepted history. `matching_score` is the top ranked candidate score, even if below threshold. Null is not zero. Every result requires review. No automatic reopening, blame, merging or confirmed causation. See sample JSON.

## Benchmark protocol
Reuse original 500 complaints (225 resolved, 42 recurrence-labelled reports, 24 recurring incidents). One first report per labelled incident (279 total); history only within same partition and observed as of query. Verify no family/incident/parent leakage. Primary mode excludes all ground-truth group IDs from inference. Separate oracle grouping diagnostic simulates a perfect registry; not real performance. Nearby challenge subset retains all positives plus negatives with earlier resolved records within 250 m, independent of threshold. Parent retrieval measures correct annotated parent, not just any match. Distinct count accuracy compares available counts with direct parent count (0/1); not lifetime chain accuracy. Count coverage separately reported. Insufficient evidence counts as nonpositive in confusion metrics and is explicitly tallied. Multi-episode counts tested with fixtures. No extra simulation was needed for preliminary work; larger independent adversarial and officer-labelled data needed later.

Fixed threshold grid selected using validation challenge F1, precision and higher threshold tie-break. Test verifies dataset SHA-256 fingerprints and frozen configuration. No supervised classifier fitted: 14/4/6 positive incidents in train/validation/test are too few. The test subset was inspected in fixed-config lexical smoke diagnostics, so it is not entirely unseen to the developer, though no MiniLM threshold selection or parameter changes use test. New independent benchmark needed for further tuning.

## Actual execution and limitations
Pinned commit and relevant source files inspected via GitHub; full clone blocked by DNS. Local test workspace used the earlier Pattern Finder ZIP (matching reported dataset counts/public interfaces) and verified geographic helper, not a byte-identical full checkout. Root-cause source, knowledge base, trained joblib and original starter tests not available locally. MiniLM dependencies/weights unavailable. 46 passed, 1 skipped (37 new passes and 9 earlier Pattern Finder passes; skipped real root-cause test). Pattern Finder integration used actual class with dummy classifier and lexical encoder; root handoff tested using spy. Full 35 original tests and actual combined inference must run locally. No claimed MiniLM scores. See logs and sample JSON.

Fixed-config lexical smoke only:
| Split | Queries | Positive | Precision | Recall | F1 | Candidate recall |
|---|---:|---:|---:|---:|---:|---:|
| Train | 169 | 14 | 100% | 35.7% | 52.6% | 92.9% |
| Validation | 54 | 4 | 100% | 50.0% | 66.7% | 100% |
| Test | 56 | 6 | 100% | 50.0% | 66.7% | 83.3% |
Test TN=50, FP=0, FN=3, TP=3; accuracy 94.6% conceals low recall and 50/56 insufficient-evidence outputs. Nearby challenge TN=27, FP=0, FN=3, TP=3; accuracy 90.9%. Parent retrieval/top-1 3/6. One missed recurrence failed candidate filtering; two retained candidates below 0.68 (0.628 and 0.565). Zero observed false positives is not proof of perfect precision. Count coverage 8/56, proxy accuracy 6/8 group-free; oracle diagnostic coverage 11/56 and proxy accuracy 9/11. Detailed category, interval and error results in evaluation JSON. One test positive shifts recall 16.7 percentage points. Actual MiniLM evaluation, threshold activation and real Penang performance remain unverified. Improve using independent benchmark, verified asset registry and officer-adjudicated hard negatives; avoid test-driven tuning.
