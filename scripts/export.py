"""Publish aggregate data, a rolling seven-day brief and an editable forecast."""

import csv
import json
import statistics
from datetime import timedelta
from pathlib import Path

import duckdb
import xlsxwriter

out = Path("docs")
out.mkdir(exist_ok=True)
db = duckdb.connect("revenue.duckdb", read_only=True)


def query(sql):
    cursor = db.execute(sql)
    fields = [c[0] for c in cursor.description]
    return [dict(zip(fields, row)) for row in cursor.fetchall()]


def write_csv(name, rows):
    with (out / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


monthly = query("select * from monthly order by month")
channels = query("select * from channel_performance order by month, channel")
cohorts = query("select * from cohorts order by cohort, age")
for name, rows in [("monthly", monthly), ("channels", channels), ("cohorts", cohorts)]:
    write_csv(name, rows)

# Start with the last complete billing date and compare adjacent seven-day windows.
end = db.execute("select max(effective_date) from fct_subscriptions").fetchone()[0]
weekly = query(
    """
    select (date_diff('day', effective_date, ?) // 7) as weeks_ago,
           countif(movement = 'new') as wins, countif(movement = 'churn') as losses,
           sum(delta) as net, sum(if(movement = 'new', delta, 0)) as added,
           sum(if(movement = 'churn', -delta, 0)) as cancelled,
           sum(if(movement in ('expansion','contraction'), delta, 0)) as changes
    from fct_subscriptions group by all order by weeks_ago limit 2
""".replace("?", f"date '{end}'")
)
now, prev = weekly
m = monthly[-1]
quiet = m["quiet_lost"] / m["quiet"]
regular = (m["lost"] - m["quiet_lost"]) / (m["starting"] - m["quiet"])
brief = f"""# RevenueOS | Weekly executive brief

{end - timedelta(days=6):%b %d} – {end:%b %d, %Y} · Fictional SaaS business · USD

Net MRR grew by ${now["net"]:,}, versus ${prev["net"]:,} the previous week.
We added {now["wins"]} accounts and lost {now["losses"]}, ending at {m["customers"]:,}.

| MRR movement | This week | Previous week |
| --- | ---: | ---: |
| New business | ${now["added"]:,} | ${prev["added"]:,} |
| Upgrades less downgrades | ${now["changes"]:,} | ${prev["changes"]:,} |
| Lost to cancellations | ${now["cancelled"]:,} | ${prev["cancelled"]:,} |
| Net change | ${now["net"]:,} | ${prev["net"]:,} |

## Decision for next week

Test an onboarding check-in for accounts with fewer than five active days.
In {m["month"]:%B}, {quiet:.1%} of accounts with low prior-month activity churned,
compared with {regular:.1%} of other opening accounts. This relationship is
simulated and does not show that outreach works. Randomize eligible accounts
and compare 30-day retention and support cost per retained customer.
"""
(out / "weekly.md").write_text(brief, encoding="utf8")

data = {"monthly": monthly, "channels": channels, "cohorts": cohorts}
(out / "data.js").write_text(
    "const DATA = "
    + json.dumps(
        data,
        default=lambda x: x.isoformat() if hasattr(x, "isoformat") else float(x),
        separators=(",", ":"),
    )
    + ";\n",
    encoding="utf8",
)

book = xlsxwriter.Workbook(out / "RevenueOS.xlsx")
head = book.add_format(
    {"bg_color": "#152343", "font_color": "white", "bold": True, "valign": "vcenter"}
)
cash = '"$"#,##0;[Red]("$"#,##0);"$"0'
money = book.add_format({"num_format": cash})
pct = book.add_format({"num_format": "0.00%"})
integer = book.add_format({"num_format": "#,##0"})
input_pct = book.add_format(
    {"num_format": "0.00%", "bg_color": "#DBEAFE", "font_color": "#1845BE"}
)
date_fmt = book.add_format({"num_format": "mmm yyyy"})
s = book.add_worksheet("Planner")
s.hide_gridlines(2)
s.set_column("A:A", 29)
s.set_column("B:E", 19)
s.merge_range(
    "A1:E1",
    "  RevenueOS    /    Twelve-month forecast     •     Synthetic data, USD",
    head,
)
s.set_row(0, 32)
s.merge_range(
    "A2:E2",
    "Edit the blue cells. Churn is a monthly rate. Pricing applies to all accounts immediately.",
)
trailing = monthly[-3:]


def avg(k):
    return statistics.mean(r[k] for r in trailing)


rate = sum(r["lost"] for r in trailing) / sum(r["starting"] for r in trailing)
net_rate = sum(r["net"] - r["added"] for r in trailing) / sum(
    r["opening"] for r in trailing
)
for i, (label, value, fmt) in enumerate(
    [
        ("Price adjustment", 0.05, input_pct),
        ("Monthly churn", rate, input_pct),
        ("Spend adjustment", 0, input_pct),
        ("Gross margin", 0.8, input_pct),
        ("Baseline churn", rate, pct),
        ("Existing MRR growth", net_rate, pct),
        ("Monthly new MRR", avg("added"), money),
        ("Monthly spend", avg("cost"), money),
        ("Opening MRR", m["mrr"], money),
    ],
    3,
):
    s.write(f"A{i}", label)
    if i == 4:
        s.write_formula("B4", "=B7", fmt, value)
    elif i >= 7:
        formula = [
            "SUM(History!I23:I25)/SUM(History!H23:H25)",
            "(SUM(History!B23:B25)-SUM(History!C23:C25)-SUM(History!D23:D25))/SUM(History!C23:C25)",
            "AVERAGE(History!D23:D25)",
            "AVERAGE(History!J23:J25)",
            "History!B25",
        ][i - 7]
        s.write_formula(f"B{i}", "=" + formula, fmt, value)
    else:
        s.write(f"B{i}", value, fmt)
for row, low, high in [(3, -0.2, 0.3), (4, 0, 0.1), (5, -0.5, 1), (6, 0, 1)]:
    s.data_validation(
        f"B{row}",
        {"validate": "decimal", "criteria": "between", "minimum": low, "maximum": high},
    )
s.write_row(
    "A13",
    ["Month", "Baseline MRR", "Scenario MRR", "Scenario ARR", "Δ contribution"],
    head,
)
base = alt = m["mrr"]
gains = []
for i in range(14, 26):
    s.write(f"A{i}", i - 13)
    b = "$B$11" if i == 14 else f"B{i - 1}"
    a = "$B$11*(1+$B$3)" if i == 14 else f"C{i - 1}"
    base = base * (1 + net_rate) + avg("added")
    alt = base * 1.05
    gains.append((alt - base) * 0.8)
    s.write_formula(f"B{i}", f"={b}*(1+$B$8)+$B$9", money, base)
    s.write_formula(
        f"C{i}", f"={a}*(1+$B$8+$B$7-$B$4)+$B$9*(1+$B$5)*(1+$B$3)", money, alt
    )
    s.write_formula(f"D{i}", f"=C{i}*12", money, alt * 12)
    s.write_formula(f"E{i}", f"=(C{i}-B{i})*$B$6-$B$10*$B$5", money, gains[-1])
s.write("A27", "12-month Δ contribution", head)
s.write_formula("B27", "=SUM(E14:E25)", money, sum(gains))
s.merge_range(
    "A29:E29",
    "Baseline uses the final three months. New MRR scales linearly with acquisition spend.",
)
s.merge_range(
    "A30:E30",
    "Contribution change = incremental MRR × gross margin less incremental spend, summed monthly.",
)
for name, rows, keys in [
    (
        "History",
        monthly,
        "month mrr opening added expansion contraction cancelled starting lost cost customers wins arr churn nrr cac",
    ),
    (
        "Channels",
        channels,
        "month channel leads qualified wins cost added annualized_contribution",
    ),
]:
    sheet = book.add_worksheet(name)
    sheet.freeze_panes(1, 1)
    for col, key in enumerate(keys.split()):
        sheet.set_column(col, col, max(15, len(key) + 4))
        sheet.write(0, col, key.replace("_", " ").title(), head)
        for row, values in enumerate(rows, 1):
            fmt = (
                date_fmt
                if key == "month"
                else pct
                if key in ("churn", "nrr")
                else (
                    integer
                    if key
                    in ("leads", "qualified", "wins", "customers", "starting", "lost")
                    else money
                )
            )
            sheet.write(row, col, values[key], None if key == "channel" else fmt)
    sheet.autofilter(0, 0, len(rows), col)
chart = book.add_chart({"type": "line"})
for col, color in [("B", "#69778C"), ("C", "#5046DF")]:
    chart.add_series(
        {
            "name": f"=Planner!${col}$13",
            "categories": "=Planner!$A$14:$A$25",
            "values": f"=Planner!${col}$14:${col}$25",
            "line": {"color": color, "width": 2},
        }
    )
chart.set_size({"width": 405, "height": 180})
chart.set_legend({"position": "bottom"})
s.insert_chart("C3", chart)
book.close()
