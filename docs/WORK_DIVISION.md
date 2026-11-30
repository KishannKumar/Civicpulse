# Team work division — confirmed restart plan
All members clone the same repo once the leader uploads it. Work on separate branches and open pull requests. Do not overwrite shared contracts without agreement.

| Member | Branch | First task | Later deliverables |
|---|---|---|---|
| Bala | feature/web-backend | Run starter; build PostgreSQL connection and complaint submission | Resident/officer portals, storage, API integration |
| Kishaan | feature/photo-nlp | Collect labelled images; run pretrained image and sentence models | Image classifier experiment, embeddings, image/text fusion and evaluation |
| Leader | feature/complaint-intelligence | Expand synthetic data to 500, build 50 reviewed knowledge scenarios | Pair classifier, grouping, cause ranking, recurrence |
| Aqil | feature/radar-priority | Download and clean 1,000–2,000 NYC records; test DBSCAN | Separate NYC/Penang views, trend analytics, explainable priority |

Use `shared/contracts.py` as the initial complaint contract. Keep evaluation labels separate. For the pair classifier, split by incident before generating pairs to prevent leakage. Train a baseline classifier and compare to weighted scoring. No model is trained yet. Knowledge entries must have references and review status before use. Priorities and causes are decision support, not verified diagnoses.
