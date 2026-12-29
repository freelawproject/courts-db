# Version History

## Future Versions

- Features (suggestions welcome)

## Upcoming Changes

- Fix dead or wrong `court_url` for three district courts: okwd (pointed at the generic uscourts.gov homepage), alsd (www.als.uscourts.gov no longer resolves), nmd (pointed at the retired nmcourt.fed.us host)
- Fix `type` for 48 federal district courts mislabeled "appellate" #136
- Fix date errors for njd, ncd, and wvad; replace empty-string dates (scd, mdch) that made `find_court` raise `ValueError` when called with `date_found` #136
- Fix `citation_string` for six federal district courts (nyed, mdd, mnd, pamd, wvsd, nmid) #136
- Add the Caselaw Access Project name "Delaware Court of General Sessions" for `delgensess` (from #17, thanks @4ndygu)
- Match Pennsylvania county courts named as "Court of Common Pleas of Cumberland County", with an optional state name and selected division names, and the Ohio and New Jersey courts that share a county name
- Fix the spelling of Allegheny County in the name and citation string of `pactcomplallegh`


## Current Version

- 0.10.29 (2026-12-08)

- Add the court names printed in West reporters for `armfor`, `mdctspecapp` (Appellate Court of Maryland), `wvactapp`, `flsb`, `almb`, `cherokee`, `navajo`, `echerkokee`, `echerokeect`, `mohegangct`, `texbizct`, `njsuper` (Law and Chancery Divisions) and `jpml` (with the districts printed after its name)
- Add `odawact`, the Little Traverse Bay Bands of Odawa Indians Tribal Court
- Add the names printed in West reporters for `texreview` and `oklajeap`, and district courts printed with `D,` or `D:` for `D.`
- `usdistct` no longer matches the words "District Court" inside a longer court name, and `fiscr` no longer matches the Foreign Intelligence Surveillance Court's own name

## Past Versions

- 0.10.28 (2026-11-28)

- Add PR template with AI disclosure section #148
- Fix `type` for 48 federal district courts mislabeled "appellate" #136
- Fix six regexes with malformed template placeholders (kanctapp, lactapp, masssuperct, txsd, vib, waed); add a test that rejects unsubstituted `{var}`/`{$var}` templates #132
- Fix date errors for njd, ncd, and wvad; replace empty-string dates (scd, mdch) that made `find_court` raise `ValueError` when called with `date_found` #136
- Fix `citation_string` for six federal district courts (nyed, mdd, mnd, pamd, wvsd, nmid) #136
- Fix `appeal_to` references of `delaldct`, `alajudct`, and `ca11`.
- Test correctness of references in `appeal_to` and `parent` fields.
- Give rudimentary type hints to all functions.
- Verify the structure of `courts.json` by checking it against `courts_db.models.CourtDict`.
- Fix "no changes" label handling for `CHANGES.md`
- Address outliers in the `courts.json` data structure #154
- Drop support for Python 3.9 and 3.10, which are EOL (3.9 is no longer available on GitHub's ubuntu-latest runners), and add support for Python 3.14 #168
- Add the Civilian Board of Contract Appeals (`cbca`) #166
- Add California Court of Appeal, Fourth Appellate District divisions `calctapp4d1`, `calctapp4d2` and `calctapp4d3` #163
- Add Texas Board of Disciplinary Appeals (`txboda`) #110
- Publish to PyPI with trusted publishing instead of an API token. #171
- Match `ca11` when its name is printed with a comma, e.g. "United States Court of Appeals, Eleventh Circuit"
- Match every current federal district court as reporters print it, e.g. "United States District Court, N.D. California". These matched the generic `usdistct`, alone or with the district court.

- 0.10.27 (2026-03-25)

- Adds fla 6th district court of appeals
- Add USPTO administrative bodies (TTAB and PTAB)

- 0.10.26 (2025-08-27): various improvements to courts-db

- Add workflow to check for new entries in CHANGES.md file
- Adds support for "2d Cir." and "3d Cir." court strings
- Support Python 3.13
- Change noqa F821  message  from "This code is broken." to "courts is imported lazily via __getattr__" #106
- Add Texas Business Court  `texbizct` to courts-db #
- 0.10.25 (2024-07-24): One more regex pattern

- 0.10.24 (2024-07-24): Update more Chancery Courts

- 0.10.23 (2024-07-24): Add NJ Chancery Court

- 0.10.22 (2024-01-05): Court updates II (NY)

- 0.10.20 (2024-01-05): Court updates (NY)

- 0.10.18 (2023-12-29): Court updates (NY)

- 0.10.17 (2023-01-25): Court updates (citation strings)

- 0.10.16 (2022-12-15): Court updates

- 0.10.15 (2022-12-13): Court updates

- 0.10.14 (2022-12-13): Court updates

- 0.10.13 (2022-12-12): Court updates

- 0.10.12 (2022-12-02): MOED variation

- 0.10.11 (2022-12-02): Various improvements to courts-db

- 0.10.10 (2022-11-08): Various improvements to courts-db

- 0.10.9 (2022-10-14): Updates to courts-db

- 0.10.8 (2022-09-08): Add variation indiana tax court to match cl

- 0.10.7 (2022-09-08): Add variation connapp

- 0.10.6 (2022-09-08): Add variation akd, others.

- 0.10.5 (2022-09-08): Add variation conn app

- 0.10.4 (2022-07-20): Minor tweak

- 0.10.3 (2022-03-23): Update code

- 0.10.0 (2022-03-23): Drop dependency on six and remove py2 shims

- 0.9.46 (2022-02-17): Minor changes to various NY Courts

- 0.9.45 (2022-02-16): Update Webster Ny Justice court regex pattern

- 0.9.44 (2022-02-16): Update NY courts. Update Federal courts to include parent key.

- 0.9.43 (2022-02-15): Add Courts for Ohio from Harvard dataset

- 0.9.42 (2022-02-14): Add various Pennsylvania courts

- 0.9.41 (2022-02-08): Update New York Justice Courts

- 0.9.40 (2022-02-08): Update New York City/County Courts

- 0.9.39 (2022-02-03): Remove duplicate court for NY Court of Errors

- 0.9.36 (2022-02-03): Add nysuperct variation

- 0.9.35 (2022-02-03): Add test for citation_string key.

- 0.9.34 (2022-02-02): Update NY Courts. Added ability to stub child courts and inherit from parent.

- 0.9.33 (2022-01-20): Edit Board of Immigration Appeal ID.  Add citation_string key for new California courts.

- 0.9.32 (2022-01-19): Update California courts from the past.  Also divide up court of appeals into its component districts.  Add test for court_ids.  Add test for finding parent courts.

- 0.9.31 (2022-01-11): Add New York Courts for the Correction of Errors

- 0.9.30 (2022-01-07): Update New York and California Courts.  Add CHANGES.md to track updates to the project.

- 0.9.29 (2022-01-01):
