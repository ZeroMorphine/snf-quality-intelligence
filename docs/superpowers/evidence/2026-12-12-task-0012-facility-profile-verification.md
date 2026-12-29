# TASK-0012 — Facility Profile Verification Evidence

**Status:** Technical verification passed; owner accepted on 2026-12-12
**Verification date:** 2026-12-12
**Facility:** Bethel Home — Miravida Living
**CMS Certification Number (CCN):** `525554`

## 1. Objective

Verify that the retained facility profile in the TASK-0011 Silver/DuckDB analytical store agrees with the current CMS Provider Information source record for CCN `525554`.

This verification is limited to the approved facility identity and mapped provider-profile fields. It does not expand source acquisition or authorize downstream benchmark, trend, or forecasting work.

## 2. Source

| Attribute | Value |
|---|---|
| CMS dataset | Provider Information |
| Dataset identifier | `4pq5-n9py` |
| Dataset release date | `2026-12-02` |
| Dataset modified date | `2026-11-01` |
| Dataset issued date | `2026-09-01` |
| Retrieval timestamp (UTC) | `2026-12-12T05:50:48.037063+00:00` |
| Current source records returned | 1 |

## 3. Field reconciliation

All 12 mapped fields matched between the current CMS record and retained facility profile.

| Current CMS field | Retained profile field | Result |
|---|---|---|
| `cms_certification_number_ccn` | CCN | Match |
| `provider_name` | Provider name | Match |
| `provider_address` | Address | Match |
| `citytown` | City | Match |
| `state` | State | Match |
| `zip_code` | Postal code | Match |
| `number_of_certified_beds` | Certified bed count | Match |
| `overall_rating` | Overall rating | Match |
| `health_inspection_rating` | Health inspection rating | Match |
| `qm_rating` | Quality measure rating | Match |
| `staffing_rating` | Staffing rating | Match |
| `processing_date` | Processing date | Match |

### Reconciled facility identity

- Provider: Bethel Home
- Address: 225 N Eagle St
- City: Oshkosh
- State: WI
- ZIP: 54902
- Certified beds: 100

### Result

- Fields compared: 12
- Matches: 12
- Differences: 0
- Current CMS records for target CCN: 1

## 4. Evidence integrity

The raw source response and metadata were retained outside the Git repository.

**Evidence capture directory:**

`/workspaces/snf-quality-intelligence-data/task-0012/provider-information/20261212T055048Z`

| Evidence file | SHA-256 |
|---|---|
| `provider_information_response.json` | `be97ed72fd6106e620b6c827f498c0d7d6f623e819d1b15e373746a8b75b8234` |
| `metadata.json` | `012e75b26de1c1d5418de917b03db9d37527fda89f6586f5253abcedb41de9ae` |

Integrity verification results:

- Raw response hash: PASS
- Metadata hash: PASS
- Exactly one returned record: PASS
- Returned CCN equals `525554`: PASS
- Field comparison validation: PASS

The raw response and metadata are intentionally not committed to Git. Their hashes and external evidence location are recorded here for traceability.

## 5. Scope and limitations

This verification establishes that the 12 mapped identity and provider-profile fields agree with the current CMS source record at retrieval time.

It does not establish:

- Completeness or correctness of every unmapped CMS attribute.
- Historical stability or predictive significance of CMS ratings.
- Benchmark comparability or measure-level trend validity.
- Forecast accuracy or operational improvement.

No P1 or P2 datasets were acquired. No application code, schema, ingestion path, or dependency was changed as part of this verification.

## 6. Disposition

**Technical verification: PASS.**

The current CMS Provider Information record reconciles with the retained facility profile for all approved mapped fields. Evidence files passed SHA-256 integrity checks and record-identity validation.

**TASK-0012 owner acceptance: ACCEPTED on 2026-12-12.**

TASK-0012 is owner-accepted and closed. TASK-0013 remains a separate task with its own scope and authorization; acquisition of the P1 State/US Averages source (`xcdc-v8bm`) still requires separate explicit owner authorization.
