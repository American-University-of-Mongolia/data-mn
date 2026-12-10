# Paid and unpaid work in Mongolia

The NSO's 2023 Time Use Survey report gives the four survey rounds in the “Time use trends” figure on printed page 6 (PDF page 8). Values are mean minutes per day for people aged 12 or older. The first two rounds use unweighted responses. The separate domestic-work and caregiving figures on the next page cover narrower activities.

Source: https://downloads.1212.mn/nO9W38--j_K-jicxWjlK-H4CDIKTVDIonQ4NVqWn.pdf#page=8

Retrieved 2026-12-01. PDF SHA-256: `8f8ca106d58f92ced40d8b97b78d1c793aef4cf42303e90dc37e100b157b342a`.

The transcription is in `tools/versions/time-use-paid-unpaid/v1/raw/time-use-trends.csv`. The national mean is reported separately by NSO. The unpaid-work gap is female minus male in the same round. Chart labels display durations in hours and minutes. Downloads preserve the source integers.

## Reproducing version 1

From the repository root, with the Python packages in `requirements.txt` installed, run:

```sh
python3 tools/scripts/build_time_use.py
python3 tools/tests/run_all_checks.py time-use-paid-unpaid
python3 tools/scripts/validate_dataset.py --all time-use-paid-unpaid --base-dir data.mn
```

The builder verifies the reviewed transcription before regenerating the versioned and public CSVs, four chart specifications and both page-language workbooks. Excel uses the repository's shared openpyxl exporter. Each workbook contains four survey years and six series, with integer minutes and an asterisk on the two unweighted rounds.

To register the checked files on the current main registry, run `python3 tools/scripts/build_time_use.py --register`. The initial registry diff should add one dataset, its v1 version and one activity log entry. Repeating the command verifies the existing version and preserves the single registration entry. The maintainer can publish the slug at merge time with `(cd tools && python3 -m registry publish time-use-paid-unpaid)`.

For a new survey round, check the source report's activity definitions, population and weighting first. Archive the new transcription under the next version, retain the earlier snapshot and update the survey choices, weighting notes, dates, numerical claims and chart ranges before publishing.
