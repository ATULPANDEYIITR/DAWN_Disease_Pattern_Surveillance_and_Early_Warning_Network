# Security policy

## Supported data boundary

DAWN is intended for aggregate surveillance counts, not individual-level health data. Its CSV reader accepts only `date`, `region`, `disease`, `cases`, and optional `population`. Do not add patient identifiers, direct identifiers, clinical notes, or other personal data to input files.

## Reporting a vulnerability

Do not post credentials, sensitive health data, or exploitable details in a public issue. Contact the repository owner through a private channel with a concise description and reproduction steps. No security response SLA is currently defined.

## Operational safeguards

- Keep input files and reports in access-controlled directories.
- Do not commit real surveillance records or generated reports.
- Store local environment configuration outside version control.
- Review thresholds and validate signals with qualified public-health personnel before operational use.
