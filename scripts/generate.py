"""Create 24 calendar months of fictional CRM, billing, usage and cost exports."""

import calendar
import csv
import random
from datetime import date
from pathlib import Path

rng = random.Random(734)
raw = Path("raw")
raw.mkdir(exist_ok=True)
leads, billing, spend, usage = [], [], [], []
# Initial lead volume, qualification probability, win rate given qualified,
# fully loaded acquisition cost per lead, base monthly cancellation risk.
channels = {
    "Search": (560, 0.40, 0.29, 42, 0.029),
    "Partners": (230, 0.57, 0.34, 57, 0.014),
    "Content": (400, 0.41, 0.26, 25, 0.021),
    "Social": (410, 0.32, 0.23, 30, 0.043),
}
accounts = {}
for i in range(24):
    year, month = 2025 + i // 12, 1 + i % 12
    period = date(year, month, 1)
    days = calendar.monthrange(year, month)[1]

    def event_day(year=year, month=month, days=days):
        return date(year, month, rng.randint(1, days))

    for key, (channel, amount, engaged) in list(accounts.items()):
        risk = channels[channel][-1] * (0.65 if engaged else 2.4)
        x = rng.random()
        if x < risk:
            billing.append((key, event_day(), 0))
            del accounts[key]
            continue
        if x < risk + 0.068:
            amount += rng.choice([24, 49, 99])
        elif x < risk + 0.102:
            amount = max(39, amount - rng.choice([24, 49]))
        engaged = rng.random() < (0.88 if engaged else 0.45)
        accounts[key] = channel, amount, engaged
        billing.append((key, event_day(), amount))
        usage.append(
            (key, period, rng.randint(5, 24) if engaged else rng.randint(0, 4))
        )

    for channel, (volume, qual, win, cost, _) in channels.items():
        scale = 1 + 0.036 * i
        if channel == "Social" and i >= 18:
            scale *= 1.6
            win *= 0.65
        count = round(volume * scale * rng.uniform(0.88, 1.12))
        spend.append((period, channel, count * cost))
        for _ in range(count):
            key = len(leads) + 1
            qualified = rng.random() < qual
            won = qualified and rng.random() < win
            leads.append((key, period, channel, int(qualified), int(won)))
            if won:
                amount = rng.choices(
                    [79, 199, 499], weights=[5, 4, 1 if channel != "Partners" else 3]
                )[0]
                accounts[key] = channel, amount, True
                billing.append((key, event_day(), amount))
                usage.append((key, period, rng.randint(5, 24)))

for name, header, rows in [
    ("crm", "id month channel qualified won", leads),
    ("billing", "id effective_date mrr", billing),
    ("spend", "month channel cost", spend),
    ("usage", "id month active_days", usage),
]:
    with (raw / f"{name}.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(header.split())
        writer.writerows(rows)
    print(name, len(rows))
