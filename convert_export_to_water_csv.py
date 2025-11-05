import csv

with open("export.csv", "r", encoding="utf-8") as f:
    r = csv.DictReader(f)
    rows = [(float(row["Y"]), float(row["X"])) for row in r]

with open("points_kutaisi_water.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["lat","lon"])
    w.writerows(rows)

print(" Saved", len(rows), "points to points_kutaisi_water.csv")
