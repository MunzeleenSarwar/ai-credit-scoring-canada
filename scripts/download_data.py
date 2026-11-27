"""Download Statistics Canada tables (Web Data Service CSV zips, no sign-in).
Run date for this project: 30 October 2026.
Tables are stored under data/<table-no-dashes>/ and the original zip is kept.
"""
import os, zipfile, urllib.request

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
TABLES = {
    "14100472": "Labour force characteristics of immigrants, annual",
    "14100072": "Job permanency (permanent and temporary) by industry, annual",
    "14100027": "Employment by class of worker, annual",
    "14100327": "Labour force characteristics by gender and detailed age group, annual",
    "46100074": "Persons in core housing need, by tenure and sociodemographic characteristics",
    "11100016": "Survey of Financial Security, assets and debts by age and family type",
    "36100639": "Distribution of household credit market debt (household credit liabilities)",
    "18100004": "Consumer Price Index (downloaded for context; rent component checked)",
}

def main():
    os.makedirs(BASE, exist_ok=True)
    for pid, title in TABLES.items():
        url = f"https://www150.statcan.gc.ca/n1/tbl/csv/{pid}-eng.zip"
        zpath = os.path.join(BASE, f"{pid}.zip")
        if os.path.exists(zpath) and zipfile.is_zipfile(zpath):
            print(f"SKIP existing {pid} ({title})")
        else:
            print(f"Downloading {pid} {title} ...")
            urllib.request.urlretrieve(url, zpath)
        outdir = os.path.join(BASE, pid)
        os.makedirs(outdir, exist_ok=True)
        with zipfile.ZipFile(zpath) as z:
            z.extractall(outdir)
        for f in sorted(os.listdir(outdir)):
            print("  ", f, os.path.getsize(os.path.join(outdir, f)))

if __name__ == "__main__":
    main()
