# CivicPulse AI | Complaint Pattern Finder
**CAT304 · Universiti Sains Malaysia · SDG 11 · Technical delivery v1.0.0**  
Target branch `poshen-intelligence`; reference commit `8f58e469510d9ef30fd95373f6678563864e65e8`.

## 1. Delivery status and scope
This is a repository overlay, not a full checkout. GitHub HTML/source was inspected for correlation, geographic, root cause, shared contract, starter tests, sample complaints and requirements. Full Git clone failed with DNS/network restrictions; the branch head could not be verified against the pinned commit. The sample labels, knowledge-base JSON and remaining repository modules were not retrieved as a complete checkout. The original seven sample complaints, root cause, recurrence, contracts, API and other teammates' code are not replaced. The only replacement is `complaint_intelligence/correlation.py`. An exact copy of the retrieved geographic helper was used locally for testing and is excluded from the ZIP. Upload the full branch ZIP for complete integration verification if needed.

**Executed:** final generator and pair audit; nine new pytest tests (including a three-classifier fit, validation selection and held-out evaluation with a deterministic hashed-token test encoder). See `pattern_test_run.txt`. **Not executed:** actual MiniLM training, original full-repository tests, FastAPI/UI integration, live resident validation. Sentence Transformers and weights were unavailable locally and network downloads were blocked. No production joblib or classifier accuracy/precision/recall/F1 claim is included. The fake encoder is strictly test-only; smoke mode does not write a model. Candidate-filter recall below is a measured property of the synthetic dataset and policy, not classifier recall. The code is ready for local MiniLM training but not certified for live automated decisions.

## 2. Research and design rationale
1. Reimers & Gurevych (2019), *Sentence-BERT*, EMNLP-IJCNLP. https://aclanthology.org/D19-1410/ — independent sentence encodings and cosine similarity reduce repeated pairwise transformer work. MiniLM is frozen; it is not trained from 500 complaints.
2. Sentence Transformers, *all-MiniLM-L6-v2* model card. https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 — English 384-dimensional vectors for similarity and retrieval; truncation of long text and limited handling of local slang or negation remain risks. A verified historical model revision `c9745ed1d9f207416be6d2e6f8de32d1f16199bf` is pinned for repeatability; see https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/c9745ed1d9f207416be6d2e6f8de32d1f16199bf/onnx . CPU, batches of 32, normalized embeddings, one cached encoder per process/model revision, bounded text cache of 8,192 entries. No persistent resident-text cache. Similarity is not proof of identity.
3. *Leveraging Spatio-Temporal Clustering for Participatory Urban Infrastructure Monitoring* (2014). https://doi.org/10.4108/icst.urb-iot.2014.257282 — civic reports can be grouped using spatial and temporal information; supports contextual candidate retrieval, not a universal distance threshold.
4. *Duplicate Report Detection in Urban Crowdsensing Applications for Smart City* (2015). https://doi.org/10.1109/SMARTCITY.2015.54 — underlying urban faults can yield redundant reports; motivates a shared-incident prediction problem. CivicPulse also supports cross-category manifestations, a broader task than exact duplication.
5. *Anomalies in feedback: detection of hidden events in dynamics of city service complaint reporting* (2022). https://doi.org/10.1016/j.procs.2022.11.004 — functional classes and reporting times are relevant to urban event detection; no transfer of its metrics to Penang.
6. Papadakis et al., *A Survey of Blocking and Filtering Techniques for Entity Resolution*. https://arxiv.org/abs/1905.06167 — blocking restricts costly pair comparisons, but can discard true matches. Measure blocking recall independently; pairwise classification follows blocking.
7. Saito & Rehmsmeier (2015), *The Precision-Recall Plot Is More Informative than the ROC Plot When Evaluating Binary Classifiers on Imbalanced Datasets*. https://doi.org/10.1371/journal.pone.0118432 — precision, recall and average precision are necessary when negative pairs dominate; accuracy alone is misleading.
8. scikit-learn, *Common pitfalls*, *GroupShuffleSplit*, *Tuning the decision threshold*. https://scikit-learn.org/stable/common_pitfalls.html ; https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupShuffleSplit.html ; https://scikit-learn.org/stable/modules/classification_threshold.html — split before fitting or generating pairs, use disjoint groups and tune threshold without test labels. The implementation uses an explicit region-stratified family shuffle, rather than calling GroupShuffleSplit.
9. Penang Department of Irrigation and Drainage, flash flood reporting guidance. https://jps.penang.gov.my/index.php/en/mengadu-masalah-banjir-kilat — blocked drains and culverts can cause flooding, but river overflow and capacity problems also occur. Penang Green Council, https://www.pgc.com.my/en/report-environmental-issues/ ; MBPP client charter, https://www.mbpp.gov.my/en/corporate/clients-charter — local issue types and agency context. EPA, https://www.epa.gov/beaches/take-action-home — trash should be kept out of storm drains. None supplies numeric compatibility weights.
10. Penang Tourism, https://www.mypenang.gov.my/abt_png.php?id=em1DVjlJRHFtbFpqWGVwZldaMjVUUT09 ; MyGeoName gazetteer, https://mygeoname.mygeoportal.gov.my/exportpdffasa3.jsp?kodnegeri=07 ; supplementary approximate locality coordinates, https://worldlocations.ramoneburrell.com/c/asia/my — confirm broad island/mainland location anchors. Coordinates are town-scale simulation anchors; no cadastral or road verification.
11. NYC Open Data, *311 Service Requests from 2020 to Present*. https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9 — future aggregate input only. Aqil's cleaned records/findings were not available. Reporting bias is a known limitation: *Quantifying spatial under-reporting disparities in resident crowdsourcing* (2023), https://www.nature.com/articles/s43588-023-00572-6 . Frequencies do not equal physical incident frequencies.

## 3. Synthetic data and leakage control
The default generator creates exactly 500 invented English complaints in 100 scenario families (50 per region; five reports per family). The family contains several independent incident IDs, with varying incident sizes, partially shared vocabulary, locations, time and local context. Reports use independently sampled phrasing, styles, site and detail descriptions. Recurrences are assigned a new incident ID after the old incident's resolution. Some unrelated reports have the same category, location cues and nearby timestamps; distant and later negatives exist, but only eligible negatives enter the classifier. Outlier reports have wider spatial or temporal variation. The category scenario lists are separate from the numerical classifier compatibility matrix, though both encode overlapping human assumptions. There is still synthetic template dependence, and exact phrases may recur across partitions. The design does not establish real prevalence, locations of actual faults, or actual Penang reporting patterns. Shared family prevents deliberately near-copy scenario and recurrence leakage across partitions; no claim of independent language or geographic-domain generalisation.

Config: seed, scenario-family count, dates, category weights, town anchors, cross-category rate, recurrence/resolution rates, near-negative rate, outlier rate, jitter/delay choices, model revision and gating/threshold policy. Aqil can supply aggregate category mix, spatial dispersions, time gaps and resolution-duration distributions. The current resolution-duration ranges and style vocabulary are code-level provisional assumptions; adjust generator distributions and document any change. Do not import NYC coordinates or infer incident labels from 311 IDs. Maintain independent officer-labelled Penang evaluation cases, ideally with multiple reviewers and ambiguous/unverified cases excluded or adjudicated.

`pattern_complaints.csv` has the original nine columns. `pattern_incident_labels.csv` stores ground truth, scenario family, region/town and recurrence parent separately. `pattern_split_manifest.csv` stores partition assignments. Random seeded family split within each region creates 300/100/100 complaints. All unordered within-partition pairs are audited, then filtered by the exact production eligibility policy. Eligible pairs are retained without random negative subsampling; hard negatives are not discarded. Pair export contains IDs and label only, for evaluation/training joins, not input features. Fixed synthetic snapshots are included. Test labels in this educational package are visible: do not tune using them, and collect a new independently labelled test set for any subsequent model-development cycle. The code smoke test touched synthetic test labels with a different encoder for verification, not to select actual MiniLM model parameters.

## 4. Candidate filtering, feature engineering and grouping
Default geography radius 250 m and maximum age 168 hours match the inspected root cause context. These are provisional domain choices, not empirically validated limits. Earlier report must not have been resolved at or before the later report. Future reports, invalid records, self, duplicate IDs, unsupported origins and synthetic/real mixing are excluded. Resolved near history IDs (50 m/365 days) may be passed to the future recurrence workflow, not merged. Real origins are resident_submission and municipal_record; the latter is allowed by the root cause context but is not part of the pinned shared Pydantic contract, so backend support needs agreement. Validate source and Penang jurisdiction server-side; valid global coordinates alone are not a Penang polygon check. Pydantic datetime inputs and dictionary ISO timestamps are normalized to UTC strings. Naive timestamps are rejected. All fields returned are whitelisted. Short or ambiguous text can still generate uncertain links and requires human review.

| Feature | Calculation | Interpretation |
|---|---|---|
| Semantic cosine | dot product of normalized MiniLM vectors, [-1,1] | semantic similarity, not entailment |
| Distance | existing Haversine function, metres | straight-line proximity, not road/network proximity |
| Hours apart | absolute difference in UTC hours | temporal proximity |
| Same category | 0/1 | evidence but not a requirement |
| Category compatibility | fixed symmetric lookup [0,1] | heuristic physical plausibility |
| Token Jaccard | intersection / union of lowercased word sets | supplemental lexical overlap |

Compatibility matrix in category order blocked_drain, flooding, pothole, illegal_dumping, streetlight_out, bad_odour. Diagonal 1 signals same type, not same incident. Drain/flood .90, drain/dumping .85, drain/odour .80, dumping/odour .85, flooding/dumping and flooding/odour .65; plausible but unverified drainage/waste/stagnation links. Flood/pothole .45, drain/pothole .25 and low remaining road/waste links reflect possible shared damage or unrelated co-location. Streetlight pairs .05–.15 because often distinct assets; exceptions allowed. Numeric values are design priors, not measured probabilities or literature estimates. Review with officers, test ablation later without using this test set. No IDs, status, ground-truth causes, incident labels or geographic region labels are model features.

Baseline retains original 45/30/15/10 weights: clamp cosine to [0,1], exp(-distance/(radius/2)), exp(-hours/(window/2)), compatibility. ML uses raw six features and a standard scaler for LR; trees use raw features. Feature implementation is shared between offline training and inference. No implicit fallback from MiniLM to lexical scoring. Complete-link grouping merges only if every cross-group edge exists and exceeds threshold; no A-B-C chain merge without A-C support. Offline grouping is measured on all eligible edges; online grouping is local to current complaint and its top 100 accepted neighbours; the ranked list is not truncated. No database merges or persistent incident IDs are created. Greedy grouping can fragment genuine incidents and is not globally optimal.

## 5. Training and evaluation protocol
Training fits LR (balanced class weights, standardized features), RF (150 trees, max depth 7, minimum leaf 3, balanced weights, single worker) and GB (100 trees, depth 2, minimum leaf 4, balanced sample weights). Fixed seed. Each model and baseline receives a validation threshold: maximize F1 among thresholds achieving precision >= 0.80; if none does, maximize unconstrained F1 and flag target not met. Among trained models prefer meeting the precision target, then F1, average precision, then precision. Baseline is comparison-only; if stronger than ML, do not misrepresent or auto-deploy the ML model. The final selected ML model is frozen before test features are scored. Test metrics: accuracy, precision, recall, F1, confusion matrix [[TN,FP],[FN,TP]], ROC-AUC, average precision, class counts, missed positives, end-to-end confusion metrics including rejected candidates, grouping ARI and pairwise precision/recall/F1. The error report stores false positive/negative IDs, scores and feature values plus gate-missed positives. AP is not trapezoidal PR-AUC; reported explicitly. Scores are uncalibrated class scores because training weights and synthetic prevalence differ from reality. Do not treat them as probabilities. A score is not causation, and matching factors are evidence values, not feature-attribution estimates.

**Executed candidate audit (no learned classifier):**

| Partition | Complaints | Incidents | All positive | Eligible positive | Eligible negative | Filter recall |
|---|---:|---:|---:|---:|---:|---:|
| Train | 300 | 169 | 189 | 188 | 675 | 99.47% |
| Validation | 100 | 54 | 72 | 72 | 118 | 100% |
| Test | 100 | 56 | 60 | 60 | 122 | 100% |

There are 279 incidents and 1,235 eligible pairs (320 positive, 915 negative). Test gate recall 100% on only 60 positive pairs says nothing about MiniLM or real-world recall. Never optimize thresholds on this test set. A real evaluation should include officer-verified positives and negatives, temporal or geographic holdout, confidence intervals clustered by incident, performance by category/cross-category, difficult-case review and uncertainty/abstention. Investigate whether features are learning template artifacts. Do not automatically merge real cases without validation and officer sign-off.

## 6. Installation and runbook (Windows PowerShell)
Before overlay, ensure branch and clean worktree. Never reset or overwrite uncommitted work. Extract ZIP to a separate folder and inspect. Copy the listed overlay files into the repository root (preserving directories), replacing only correlation.py. Existing sample files are not replaced. If Git reports unexpected existing files, stop and reconcile. From root:

```powershell
git status --short
git branch --show-current
git log -1 --oneline
# If clean and not on intended branch:
git switch poshen-intelligence
# If .venv does not already exist:
py -3.12 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements-pattern-finder.txt
& $py -m pip check
& $py -m complaint_intelligence.pattern_finder.generate
& $py -m complaint_intelligence.pattern_finder.pairs
& $py -m pytest -q tests/test_pattern_finder.py
& $py -m complaint_intelligence.pattern_finder.train
& $py -m complaint_intelligence.pattern_finder.demo
& $py -m pytest -q
git status --short
git diff -- complaint_intelligence/correlation.py
```

Use your existing Python 3.12 environment if compatible. If model cache does not include the pinned revision, the first actual MiniLM load needs network access. For offline training set `$env:HF_HUB_OFFLINE='1'` only after caching the revision. Training writes `models/pattern_finder/pattern_model.joblib`, `metadata.json`, `evaluation.json` and eligible pair CSV. Inspect `validation_comparison`, `selected_test_candidate_metrics`, `selected_test_end_to_end`, `test_grouping`, `test_errors`, and `test_missed_positive_pairs`. The metadata records feature order, threshold, config, compatibility, model params, dependency versions and dataset hashes. Use a locally generated trusted joblib only (deserialization can execute code); do not download arbitrary model pickle files. Restart API after retraining to clear cached model; same scikit-learn version is checked. Do not commit sensitive records or unknown binaries. No push performed by this delivery.

## 7. Integration contract
```python
from complaint_intelligence.correlation import find_related_complaints
from complaint_intelligence.root_cause import rank_hypotheses, SemanticSimilarity

pattern = find_related_complaints(new_complaint, historical_complaints)
# Existing root cause expects a dict with ISO timestamps, not ranked wrapper objects.
# Use the normalized dictionary returned by a trusted backend for new_complaint.
root = rank_hypotheses(new_complaint, similarity=SemanticSimilarity(),
                       nearby_complaints=pattern['nearby_complaints'])
```
In a backend service reuse the existing root cause similarity instance rather than recreating on each request. Pattern Finder uses a separate cached encoder; shared model lifecycle can be considered later, without changing the existing module. `nearby_complaints` is a list of plain normalized dictionaries; `related_complaints` adds scores, factor values and human-readable descriptions. `groups` is lists of IDs, `resolved_history_candidate_ids` is a separate hand-off, `excluded` counts rejected records. Missing model returns model_unavailable; invalid new input returns insufficient_evidence; no eligible candidates and no accepted matches are explicit distinct outcomes. Inference failures due to missing weights or corrupt/incompatible artifact must be handled by the service, not silently mapped to no match. Do not treat related reports as officer-verified observations or causes. No Root-Cause Detective files changed, no recurrence classifier implemented, no endpoints/database/UI changed. Backend owner should supply trustworthy origins, authorization and bounded spatial/time query (PostGIS or equivalent if available). This package scans provided candidates, so production callers should not pass the entire database.

## 8. File manifest
Replacement: `complaint_intelligence/correlation.py` (complete file; baseline preserved). New: `complaint_intelligence/pattern_finder/` package (`__init__.py`, `config.json`, `compatibility.json`, `generate.py`, `features.py`, `pairs.py`, `train.py`, `grouping.py`, `demo.py`); `requirements-pattern-finder.txt`; `tests/test_pattern_finder.py`; `datasets/synthetic/pattern_complaints.csv`; `datasets/evaluation/pattern_incident_labels.csv`, `pattern_pairs.csv`, `pattern_split_manifest.csv`, `pattern_candidate_audit.json`; docs (`PATTERN_FINDER.md`, technical DOCX, `pattern_test_run.txt`, `pattern_sample_output.json`). Model artifacts are generated locally and intentionally not shipped. The sample JSON includes a clearly marked injected-classifier fixture and actual missing-model response.
