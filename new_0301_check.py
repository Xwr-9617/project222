import pandas as pd
for f in ["poi_clinic_clean.csv", "poi_sanjia_final.csv", "poi_park_clean.csv"]:
    df = pd.read_csv(f"D:/project222/{f}", encoding="utf-8-sig")
    print(f, list(df.columns))
