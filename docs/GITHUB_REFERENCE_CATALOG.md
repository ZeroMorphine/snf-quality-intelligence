# GitHub Reference Repository Catalog

**Status:** curated discovery list; references are not project dependencies.

## Reuse policy

- Review each repository's license, maintenance activity, dependency footprint, security posture, compatibility, and relevant implementation before adopting code.
- Prefer documented patterns and small, attributable adaptations over wholesale copying.
- Pin any adopted external code to a reviewed commit SHA and record its license/attribution obligations.
- Run project tests against every incorporated behavior.
- A repository listed here is not automatically approved as a runtime dependency.
- Do not introduce a framework, service, or dependency solely because a reference project uses it.

## Verified project reference

| Repository | Intended reference use | Reuse boundary | Review status |
|---|---|---|---|
| [ZeroMorphine/snf-acuity-tools](https://github.com/ZeroMorphine/snf-acuity-tools) | Reuse lessons or selectively adapt relevant SNF domain patterns where they fit this project | Remains a separate project; no wholesale merge, shared release, or implicit dependency | URL verified; detailed code/license review pending |

## Candidate reference areas from prior planning

The earlier discussion identified these areas, but exact repository identities and URLs were not present in the recoverable project notes. No guessed URLs are inserted.

| Area | Intended evaluation |
|---|---|
| Streamlit | Minimal dashboard structure and page/navigation patterns |
| CMS nursing-home data pipeline | Source acquisition, historical release handling, and CMS-specific schema practices |
| DuckDB | Local analytical storage and reproducible query patterns |
| Plotly | Measure-level trend and benchmark visualization |
| Pandera | DataFrame schema and validation patterns |
| pytest / uv | Test organization, environment reproducibility, and lockfile workflows |
| scikit-learn | Later-stage baseline/model evaluation only, if historical feasibility supports it |
| SHAP | Later-stage model explanation only, if a model is justified |
| Evidently | Later-stage data/model monitoring evaluation; not an MVP dependency |

These are discovery categories, not selected dependencies. Exact upstream repositories must be identified and reviewed before catalog entries can be promoted.

## Promotion checklist

A candidate can move to **reviewed** only when the catalog records:
- canonical repository URL and owner/name;
- license and relevant obligations;
- last reviewed date and latest activity/release;
- pinned commit SHA or release tag for any adopted material;
- precise files/components or patterns considered;
- dependency and security assessment;
- decision: reference-only, selectively adapt, dependency, or reject;
- tests/evidence supporting any adopted behavior.
