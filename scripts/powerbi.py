"""Build a portable Power BI project with inline Power Query data and DAX measures."""

import csv
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path("powerbi")
report = "RevenueOS.Report"
model = "RevenueOS.SemanticModel"
definition = report + "/definition/"
schemas = "https://developer.microsoft.com/json-schemas/fabric/"
base = "item/report/definition/"
files = []


def save(path, data, schema=None):
    if schema:
        data = {"$schema": schemas + schema + "/schema.json", **data}
    dest = root / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    files.append(path)


save(
    "RevenueOS.pbip",
    {
        "version": "1.0",
        "artifacts": [{"report": {"path": report}}],
        "settings": {"enableAutoRecovery": True},
    },
    "pbip/pbipProperties/1.0.0",
)
save(
    report + "/definition.pbir",
    {"version": "4.0", "datasetReference": {"byPath": {"path": "../" + model}}},
    "item/report/definitionProperties/2.0.0",
)
save(
    model + "/definition.pbism",
    {"version": "1.0", "settings": {}},
    "item/semanticModel/definitionProperties/1.0.0",
)
save(definition + "version.json", {"version": "2.0.0"}, base + "versionMetadata/1.0.0")
save(definition + "report.json", {"themeCollection": {}}, base + "report/2.0.0")
page = "a0010000000000000001"
folder = definition + "pages/" + page + "/"
save(
    definition + "pages/pages.json",
    {"pageOrder": [page], "activePageName": page},
    base + "pagesMetadata/1.0.0",
)
save(
    folder + "page.json",
    {
        "name": page,
        "displayName": "RevenueOS | Synthetic SaaS",
        "displayOption": "FitToPage",
        "height": 720,
        "width": 1280,
    },
    base + "page/2.0.0",
)

fields = [
    "month",
    "channel",
    "mrr",
    "opening",
    "added",
    "cost",
    "wins",
    "lost",
    "starting",
]
with open("docs/channels.csv", encoding="utf8") as f:
    rows = [
        [row["month"][:7], row["channel"], *[int(row[k]) for k in fields[2:]]]
        for row in csv.DictReader(f)
    ]
types = ", ".join(
    k + (" = text" if i < 2 else " = number") for i, k in enumerate(fields)
)
data = ",\n".join("    {" + json.dumps(row)[1:-1] + "}" for row in rows)
expression = f"#table(type table [{types}], {{\n{data}\n}})"
measures = {
    "Monthly revenue": ("SUM(Revenue[mrr])", "$#,0"),
    "Customer churn": ("DIVIDE(SUM(Revenue[lost]), SUM(Revenue[starting]))", "0.00%"),
    "Cost per customer": ("DIVIDE(SUM(Revenue[cost]), SUM(Revenue[wins]))", "$#,0"),
    "New revenue": ("SUM(Revenue[added])", "$#,0"),
    "Revenue retention": (
        "DIVIDE(SUM(Revenue[mrr])-SUM(Revenue[added]), SUM(Revenue[opening]))",
        "0.0%",
    ),
}
table = {
    "name": "Revenue",
    "columns": [
        {
            "name": k,
            "sourceColumn": k,
            "dataType": "string" if i < 2 else "int64",
            "summarizeBy": "none",
        }
        for i, k in enumerate(fields)
    ],
    "measures": [
        {"name": k, "expression": v[0], "formatString": v[1]}
        for k, v in measures.items()
    ],
    "partitions": [
        {
            "name": "Revenue",
            "mode": "import",
            "source": {"type": "m", "expression": expression.splitlines()},
        }
    ],
}
save(
    model + "/model.bim",
    {
        "compatibilityLevel": 1600,
        "model": {
            "culture": "en-US",
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "tables": [table],
        },
    },
)


def field(k):
    return {
        "Measure" if k in measures else "Column": {
            "Expression": {"SourceRef": {"Entity": "Revenue"}},
            "Property": k,
        }
    }


for i, (axis, metric) in enumerate(
    [
        ("month", "Monthly revenue"),
        ("channel", "Cost per customer"),
        ("month", "Revenue retention"),
        ("channel", "New revenue"),
    ]
):
    name = f"b{i:019d}"
    query = {
        "queryState": {
            role: {
                "projections": [
                    {"field": field(k), "queryRef": "Revenue." + k, "nativeQueryRef": k}
                ]
            }
            for role, k in [("Category", axis), ("Y", metric)]
        },
        "sortDefinition": {"sort": [{"field": field(axis), "direction": "Ascending"}]},
    }
    save(
        folder + "visuals/" + name + "/visual.json",
        {
            "name": name,
            "position": {
                "x": 15 + 635 * (i % 2),
                "y": 10 + 355 * (i // 2),
                "height": 340,
                "width": 610,
                "z": i,
                "tabOrder": i,
            },
            "visual": {
                "visualType": "lineChart" if axis == "month" else "clusteredBarChart",
                "query": query,
                "drillFilterOtherVisuals": True,
            },
        },
        base + "visualContainer/2.1.0",
    )

with ZipFile("docs/RevenueOS-PowerBI.zip", "w", ZIP_DEFLATED) as archive:
    for path in files:
        archive.write(root / path, path)
