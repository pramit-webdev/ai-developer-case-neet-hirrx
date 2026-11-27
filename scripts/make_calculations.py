"""Generate the calculations workbook."""

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

ROOT = Path(__file__).resolve().parents[1]

wb = Workbook()

# Assumptions
ws = wb.active
ws.title = "Assumptions"
ws["A1"] = "Assumption"
ws["B1"] = "Value"
ws["A1"].font = ws["B1"].font = Font(bold=True)
rows = [
    ("Own CTC (expected)", "INR 4,00,000/yr"),
    ("Senior sensitivity CTC", "INR 18,00,000/yr"),
    ("Junior engineer", "INR 55,000/month from April 2027"),
    ("Tariff", "INR 9.80/kWh"),
    ("GPU load hours/day", 6.5),
    ("Worst hour", "25% of result-day turns"),
    ("Normal / season / result days", "240 / 122 / 3"),
    ("Chats per day", "1,500 / 22,000 / 60,000"),
    ("Turns per chat", 6),
    ("Prompt / output tokens per request", "3,200 / 280"),
    ("Memory convention", "1 GB = 1 GiB"),
    ("Runtime overhead", "10% of 48 GB"),
    ("Replacement reserve", "10% of capital"),
    ("Embedding throughput", "200 docs/s"),
    ("Cross-encoder throughput", "50 pairs/s"),
]
for i, (a, b) in enumerate(rows, start=2):
    ws.cell(i, 1, a)
    ws.cell(i, 2, b)

# KV cache
ws = wb.create_sheet("KV_cache")
ws.append(["Model", "Layers", "KV heads", "Head dim", "KV bytes/token 16-bit", "KV bytes/token 8-bit", "Available VRAM (GB)", "Concurrent 3,500-token seq 16-bit", "Concurrent 3,500-token seq 8-bit"])
ws.append(["Model L", 64, 8, 128, 262144, 131072, 24.2, 28, 56])
ws.append(["Model XL", 80, 8, 128, 327680, 163840, 2.7, 2, 5])
ws.append([])
ws.append(["Formula", "2 x layers x KV heads x head_dim x bytes; available = 48 - weights - 4.8 GB overhead"])
ws.append(["96 GB card, XL", "available 45.9 GB -> 43 seq at 16-bit KV, 86 at 8-bit KV"])

# Traffic
ws = wb.create_sheet("Traffic")
ws.append(["Metric", "Value", "Working"])
ws.append(["Normal chats/year", 360000, "240 x 1,500"])
ws.append(["Season chats/year", 2684000, "122 x 22,000"])
ws.append(["Result chats/year", 180000, "3 x 60,000"])
ws.append(["Total chats/year", 3224000, "sum"])
ws.append(["Turns/year", 19344000, "x 6"])
ws.append(["Prompt tokens/year", 61900800000, "x 3,200"])
ws.append(["Output tokens/year", 5416320000, "x 280"])
ws.append(["Result-day turns", 360000, "60,000 x 6"])
ws.append(["Peak-window turns (70%)", 252000, "4 hours"])
ws.append(["Worst-hour turns (25% of day)", 90000, ""])
ws.append(["Worst-hour requests/s", 25, "90,000 / 3,600"])
ws.append(["Worst-hour prompt tokens/s", 80000, "25 x 3,200"])
ws.append(["Worst-hour output tokens/s", 7000, "25 x 280"])
ws.append(["Season turns/day", 132000, "22,000 x 6"])
ws.append(["Season worst-hour turns (25%)", 33000, ""])
ws.append(["Season worst-hour rps", 9.17, "33,000 / 3,600"])
ws.append(["Season output tokens/s", 2567, "9.17 x 280"])
ws.append(["Season L load if 80% routed to S", 513, "20% x 2,567"])
ws.append(["Season S load if 80% routed to S", 2054, "80% x 2,567"])
ws.append(["Normal worst-hour rps", 0.625, "1,500 x 6 x 25% / 3,600"])
ws.append(["Normal output tokens/s", 175, "0.625 x 280"])
ws.append(["Alternative: chats as requests", "4.17 rps / 13,333 prompt tok/s / 1,167 output tok/s", "divide by 6"])

# TCO
ws = wb.create_sheet("TCO_3yr_INR")
ws.append(["Item", "On-prem x1", "On-prem x2", "Cloud API only", "Cloud + people"])
ws.append(["Capital", 1690000, 2580000, 0, 0])
ws.append(["Power + UPS upkeep", 381382, 419520, 0, 0])
ws.append(["People (4 LPA + junior)", 2960000, 2960000, 2960000, 2960000])
ws.append(["Replacement reserve (10%)", 169000, 258000, 0, 0])
ws.append(["Cloud API tokens", 0, 0, 10561824, 10561824])
ws.append(["Total", 5200382, 6194120, 10561824, 13521824])
ws.append([])
ws.append(["Sensitivity: people at 18 LPA", 9400382, 10394120, "", ""])
ws.append(["Sensitivity note", "At 18 LPA the on-prem x1 total is INR 94.0 lakh; cloud API only remains INR 105.6 lakh."])

# Unit costs
ws = wb.create_sheet("Unit_costs")
ws.append(["Metric", "Value", "Working"])
ws.append(["3-year chats", 9672000, "3,224,000 x 3"])
ws.append(["Cost per 1,000 chats, on-prem x1", 538, "5,200,382 / 9,672"])
ws.append(["Cost per 1,000 chats, on-prem x2", 640, "6,194,120 / 9,672"])
ws.append(["Cost per 1,000 chats, cloud API only", 1092, "10,561,824 / 9,672"])
ws.append(["Cost per 1,000 chats, cloud + people", 1398, "13,521,824 / 9,672"])
ws.append(["3-year resumes", 864000, "240,000 + 4,000 x 52 x 3"])
ws.append(["Cost per resume, 20% Hirrx allocation", 1.20, "5,200,382 x 0.20 / 864,000"])
ws.append(["Cost per resume, all cost allocated", 6.02, "5,200,382 / 864,000"])
ws.append(["Marginal batch power per resume", 0.0001, "2.28 GPU-h x 1.2 kW x 9.80 / 240,000"])
ws.append(["Break-even chats vs cloud", 1605596, "1,690,000 / (1.092 - 0.0394)"])

# Hirrx
ws = wb.create_sheet("Hirrx_backlog")
ws.append(["Step", "GPU-hours", "Working"])
ws.append(["Embed 240k resumes @200 docs/s", 0.33, "240,000 / 200 / 3,600"])
ws.append(["Cross-encoder rerank 350k pairs @50/s", 1.94, "350,000 / 50 / 3,600"])
ws.append(["Total per full re-rank", 2.28, "sum"])
ws.append(["New resumes weekly (4k)", 0.45, "embedding + 20 rerank pairs each"])
ws.append(["Schedule", "2-3 nights, 11 PM-7 AM", "chat peak is 7-11 PM"])

# Spare GPU
ws = wb.create_sheet("Spare_GPU")
ws.append(["Item", "Value"])
ws.append(["Night window", "8 h (11 PM-7 AM)"])
ws.append(["Full re-rank demand", "2.3 GPU-h"])
ws.append(["Weekly new-resume demand", "0.5 GPU-h"])
ws.append(["Spare hours/week (approx)", "53-55 h"])
ws.append(["Suggested rent", "INR 1,200-1,800 per GPU-hour"])
ws.append(["Conditions", "per-tenant container, no egress, encrypted volume, audit log, no-training clause"])

# 96 GB sensitivity
ws = wb.create_sheet("96GB_sensitivity")
ws.append(["Item", "Value"])
ws.append(["XL weights 4-bit", "40.5 GB"])
ws.append(["Overhead 10%", "9.6 GB"])
ws.append(["Available KV", "45.9 GB"])
ws.append(["Sequences at 16-bit KV", 43])
ws.append(["Sequences at 8-bit KV", 86])
ws.append(["Caveat", "Memory improves, but 15 tok/s single-stream decode still limits latency and throughput"])

wb.save(ROOT / "docs" / "calculations.xlsx")
print("saved")
