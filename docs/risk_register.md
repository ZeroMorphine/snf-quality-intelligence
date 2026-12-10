# Risk Register

| ID | Risk | Impact | Mitigation / gate | Status |
|---|---|---|---|---|
| R-01 | Target facility identity or CCN mismatch | High | Verify Bethel Home — Miravida Living and CCN `525554` against current CMS Provider Information before ingestion. Store CCN as a string. | Open |
| R-02 | CMS dataset identifiers, schemas, or endpoints change | High | Revalidate catalog metadata, fields, refresh cadence, and URLs during source discovery; retain dated source registry. | Open |
| R-03 | Historical archives contain overlapping reporting periods | High | Inventory publication vintages and distinct reporting periods separately; never count overlapping snapshots as independent observations. | Open |
| R-04 | Measure definitions or reporting methodology change | High | Track measure metadata/version and comparability; segment or suppress incompatible histories. | Open |
| R-05 | Insufficient history for measure-level forecasts | High | Assess eligibility per measure; publish suppression reason instead of an unsupported forecast. | Open |
| R-06 | Model overfit or temporal leakage | High | Chronological validation, simple baselines, per-measure evaluation, and promotion only when a candidate beats baseline on held-out periods. | Open |
| R-07 | Uncalibrated probabilities imply false precision | High | Do not show probabilities until calibration is evaluated and defensible. | Open |
| R-08 | Public facility-level signals are mistaken for resident-level clinical guidance | High | Clear scope statements, no PHI, no resident-level predictions, human decision authority. | Open |
| R-09 | Source or transformation lineage is lost | High | Immutable raw snapshots, manifests, hashes, schema checks, and traceable derived outputs. | Open |
| R-10 | Scope expansion creates unnecessary complexity | Medium | Local-first architecture; defer optional dependencies and features until an approved task requires them. | Open |
| R-11 | Public portfolio presentation overstates maturity | Medium | Label planned vs implemented features; report actual data/model status and limitations. | Open |
| R-12 | Secrets or private data are committed | High | .gitignore, no credentials/PHI, review diffs, and keep local data out of version control. | Open |

## Review cadence
Revisit risks at each milestone checkpoint and whenever source feasibility, data quality, model evaluation, or product scope changes. Risk closure requires recorded evidence, not an assumption.
