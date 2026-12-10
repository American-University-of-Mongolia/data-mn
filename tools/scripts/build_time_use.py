"""Build the Data.mn time-use downloads and charts from NSO's published table."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

from build_wide_excel import export

SLUG = "time-use-paid-unpaid"
ROOT = Path(__file__).resolve().parents[2]
VERSION = ROOT / "tools" / "versions" / SLUG / "v1"
PUBLIC = ROOT / "data.mn" / "public"
YEARS = [2011, 2015, 2019, 2023]
REPORT = "https://downloads.1212.mn/nO9W38--j_K-jicxWjlK-H4CDIKTVDIonQ4NVqWn.pdf#page=8"
COLORS = ["#315b96", "#a64a27"]
LABELS = {
    "en": {
        "fields": ["year", "series", "minutes_per_day"],
        "groups": {"National average": "National average", "Male": "Male", "Female": "Female"},
        "work": ["Paid work", "Unpaid work"],
        "year": "Survey year", "duration": "Hours and minutes", "hours": "Hours per day",
        "gap": "Additional unpaid work, hours per day", "group": "Group", "type": "Activity",
    },
    "mn": {
        "fields": ["он", "үзүүлэлт", "өдөрт_зарцуулсан_минут"],
        "groups": {"National average": "Улсын дундаж", "Male": "Эрэгтэй", "Female": "Эмэгтэй"},
        "work": ["Цалин хөлстэй ажил", "Цалин хөлсгүй ажил"],
        "year": "Судалгааны он", "duration": "Цаг, минут", "hours": "Өдөрт зарцуулсан цаг",
        "gap": "Илүү зарцуулсан цаг, өдөрт", "group": "Бүлэг", "type": "Ажлын төрөл",
    },
}


def duration(field):
    return f"floor({field}/60) + ':' + format({field}%60, '02d')"


def publish_chart(name, spec):
    (PUBLIC / "charts" / name).write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")


def build(lang, source):
    labels = LABELS[lang]
    year, series, minutes = labels["fields"]
    groups = labels["groups"]
    female, male = groups["Female"], groups["Male"]
    paid, unpaid = labels["work"]
    rows = [
        [row["year"], f"{groups[row['group']]} / {activity}", row[column]]
        for row in source
        for activity, column in zip(labels["work"], ["paid_minutes", "unpaid_minutes"])
    ]
    for file in [VERSION / f"data-{lang}.csv", PUBLIC / "datasets" / f"{SLUG}-{lang}.csv"]:
        with file.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(labels["fields"])
            writer.writerows(rows)

    base = {
        "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
        "data": {"url": f"/datasets/{SLUG}-{lang}.csv", "format": {"type": "csv", "parse": {year: "number", minutes: "number"}}},
        "config": {"view": {"stroke": None}, "axis": {"labelFontSize": 14, "titleFontSize": 16, "titlePadding": 10,
                   "labelColor": "#64748b", "titleColor": "#334155"},
                   "legend": {"labelFontSize": 13, "symbolType": "square"}},
    }
    unpack = [
        {"calculate": f"split(datum['{series}'], ' / ')[0]", "as": "group"},
        {"calculate": f"split(datum['{series}'], ' / ')[1]", "as": "activity"},
        {"filter": {"field": "group", "oneOf": [female, male]}},
    ]
    hour_axis = {"title": labels["hours"], "values": [0, 2, 4, 6, 8, 10]}
    x = {"field": "begin", "type": "quantitative", "scale": {"domain": [0, 10]}, "axis": hour_axis}
    y = {"field": "group", "type": "nominal", "sort": [female, male], "axis": {"title": None, "ticks": False, "domain": False, "labelPadding": 8}}
    tooltip = [
        {"field": "group", "type": "nominal", "title": labels["group"]},
        {"field": "activity", "type": "nominal", "title": labels["type"]},
        {"field": "clock", "type": "nominal", "title": labels["duration"]},
    ]
    primary = {
        **base,
        "params": [{"name": "surveyYear", "value": 2023,
                    "bind": {"input": "select", "name": labels["year"], "options": YEARS, "labels": ["2011*", "2015*", "2019", "2023"]}}],
        "transform": unpack + [
            {"filter": f"datum['{year}'] == surveyYear"},
            {"calculate": f"datum.activity == '{paid}' ? 0 : 1", "as": "order"},
            {"calculate": f"datum['{minutes}'] / 60", "as": "hours"},
            {"stack": "hours", "groupby": ["group"], "sort": [{"field": "order"}], "as": ["begin", "end"]},
            {"calculate": "(datum.begin + datum.end) / 2", "as": "midpoint"},
            {"calculate": duration(f"datum['{minutes}']"), "as": "clock"},
        ],
        "encoding": {"y": y, "tooltip": tooltip},
        "layer": [
            {"mark": {"type": "bar", "height": {"band": 0.82}}, "encoding": {"x": x, "x2": {"field": "end"},
             "color": {"field": "activity", "type": "nominal", "scale": {"domain": [paid, unpaid], "range": COLORS},
                       "legend": {"title": None, "orient": "bottom", "direction": "horizontal"}}}},
            {"mark": {"type": "text", "fontWeight": "bold", "fontSize": 13, "color": "white"},
             "encoding": {"x": {**x, "field": "midpoint"}, "text": {"field": "clock", "type": "nominal"}}},
        ],
    }
    publish_chart(f"{SLUG}-{lang}.json", primary)
    gap_y = {"field": "hours", "type": "quantitative", "scale": {"domain": [0, 3]},
             "axis": {"title": labels["gap"], "values": [0, 1, 2, 3]}}
    history = {
        **base,
        "data": {**base["data"], "format": {"type": "csv", "parse": {year: "date:'%Y'", minutes: "number"}}},
        "transform": [
            {"filter": {"field": series, "oneOf": [f"{female} / {unpaid}", f"{male} / {unpaid}"]}},
            {"pivot": series, "value": minutes, "groupby": [year]},
            {"calculate": f"datum['{female} / {unpaid}'] - datum['{male} / {unpaid}']", "as": "difference"},
            {"calculate": "datum.difference / 60", "as": "hours"},
            {"calculate": duration("datum.difference"), "as": "clock"},
        ],
        "encoding": {"x": {"field": year, "type": "temporal", "timeUnit": "year", "bandPosition": 0.5, "title": None,
                           "scale": {"domain": [{"year": 2009}, {"year": 2025}], "nice": False},
                           "axis": {"grid": False, "values": [{"year": y, "month": 7, "date": 2} for y in YEARS], "format": "%Y",
                                    "labelExpr": "timeFormat(datum.value, '%Y') + (year(datum.value) < 2019 ? '*' : '')"}},
                     "y": gap_y, "tooltip": [{"field": year, "type": "temporal", "format": "%Y", "title": labels["year"]},
                                              {"field": "clock", "type": "nominal", "title": labels["duration"]}]},
        "layer": [
            {"mark": {"type": "bar", "width": 40, "color": COLORS[1], "cornerRadiusTopLeft": 3, "cornerRadiusTopRight": 3}},
            {"mark": {"type": "text", "dy": 15, "color": "white", "fontWeight": "bold", "fontSize": 13},
             "encoding": {"text": {"field": "clock", "type": "nominal"}}},
        ],
    }
    publish_chart(f"{SLUG}-gap-{lang}.json", history)

    columns = sorted({series_name for _, series_name, _ in rows})
    values = {(int(y), s): int(v) for y, s, v in rows}
    note = ("Average minutes per day, ages 12+. An asterisk marks the unweighted 2011 and 2015 rounds."
            if lang == "en" else "12 ба түүнээс дээш насны хүний өдрийн дундаж минут. Одтой 2011, 2015 оны дүнд түүврийн жин ашиглаагүй.")
    return {
        "columns": [year, *columns],
        "rows": [[y, *(values[y, name] for name in columns)] for y in YEARS],
        "year_format": '[<2019]0"*";0',
        "value_format": '0" min"' if lang == "en" else '0" мин"',
        "source": REPORT, "note": f"{note}\nNSO, 2023, p. 6. {REPORT}",
    }


def log_registration(registry):
    history = registry.get_recent_activity(dataset_id=SLUG, limit=-1)
    if any(row["action"] == "add" and row["status"] == "success" for row in history):
        return
    registry.log_activity(
        "add", "success", "Registered v1 of the four-round time-use survey dataset.",
        dataset_id=SLUG, source_id="nso-1212", details={"version": 1},
    )


def register():
    sys.path.insert(0, str(ROOT / "tools"))
    from registry.registry import Dataset, Registry, Version

    registry = Registry()
    dataset = registry.get_dataset(SLUG)
    digest = hashlib.sha256((VERSION / "data-en.csv").read_bytes()).hexdigest()
    if dataset and dataset.current_version > 1:
        raise ValueError("The registry already has a newer version")
    versions = registry.get_versions(SLUG)
    if versions:
        if versions[0].version != 1 or versions[0].data_hash != digest:
            raise ValueError("The registered snapshot differs from this transcription")
        log_registration(registry)
        return
    if dataset is None:
        registry.add_dataset(Dataset(
            id=SLUG, source_id="nso-1212", name_en="Paid and unpaid work in Mongolia",
            name_mn="Монгол Улсын цалин хөлстэй болон хөлсгүй ажил",
            category_en="Labor Market", category_mn="Хөдөлмөрийн зах зээл",
            definition_path=f"tools/sources/nso-1212/datasets/{SLUG}.md",
            source_ref="Time Use Survey 2023, Time use trends, p. 6", source_path=REPORT,
            source_metadata={"unit": "minutes per day", "minimum_age": 12,
                             "survey_years": YEARS, "unweighted_years": [2011, 2015]},
            status="pending", auto_update=False, auto_publish=False,
        ))
    registry.update_dataset(
        SLUG, current_version=1, canonical_slug=SLUG, data_as_of="2023-12-31",
        last_fetched_at="2026-12-01", data_file=f"data.mn/public/datasets/{SLUG}-en.csv",
        mdx_file_en=f"data.mn/src/data/data/en/{SLUG}.mdx",
        mdx_file_mn=f"data.mn/src/data/data/mn/{SLUG}.mdx",
        chart_spec=f"data.mn/public/charts/{SLUG}-en.json",
    )
    registry.add_version(Version(
        id=0, dataset_id=SLUG, version=1, data_hash=digest,
        data_path=str((VERSION / "data-en.csv").relative_to(ROOT)), row_count=24, column_count=3,
        source_raw_files=[str((VERSION / "raw/time-use-trends.csv").relative_to(ROOT))],
        change_type="initial", change_summary="Four time-use survey rounds, 2011–2023.",
    ))
    log_registration(registry)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register", action="store_true", help="Register the existing v1 snapshot")
    args = parser.parse_args()
    raw = VERSION / "raw/time-use-trends.csv"
    if hashlib.sha256(raw.read_bytes()).hexdigest() != "720bf8ef4f18602e2a8bce795616ca5a5ae93c675488d4e07c164636c8a46b60":
        raise ValueError("The reviewed v1 transcription changed")
    with raw.open(encoding="utf-8", newline="") as stream:
        source = list(csv.DictReader(stream))
    expected = {(year, group) for year in YEARS for group in LABELS["en"]["groups"]}
    if len(source) != len(expected) or {(int(r["year"]), r["group"]) for r in source} != expected:
        raise ValueError("Expected one source row per survey year and group")
    if args.register:
        register()
    else:
        export({lang: build(lang, source) for lang in LABELS}, SLUG, PUBLIC / "datasets")
