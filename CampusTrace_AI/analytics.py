import pandas as pd
import numpy as np

def build_dataframe(items):
    columns = ["item_id","report_type","title","category","description",
               "location","report_date","contact_name","contact_info","status"]
    df = pd.DataFrame(items, columns=columns)
    if not df.empty:
        df["report_date"] = pd.to_datetime(df["report_date"], errors="coerce")
        df["month"] = df["report_date"].dt.strftime("%Y-%m")
    return df

def summarize(items):
    df = build_dataframe(items)
    if df.empty:
        return {
            "total": 0, "lost": 0, "found": 0, "recovered": 0,
            "recovery_rate": 0.0, "top_category": "No data",
            "top_location": "No data", "monthly": pd.DataFrame(),
            "categories": pd.Series(dtype="int64"),
            "locations": pd.Series(dtype="int64")
        }
    lost = int((df["report_type"] == "lost").sum())
    found = int((df["report_type"] == "found").sum())
    recovered = int((df["status"] == "Recovered").sum())
    categories = df["category"].value_counts()
    locations = df["location"].value_counts()
    monthly = df.groupby(["month","report_type"]).size().unstack(fill_value=0)
    # NumPy is used for descriptive statistics on records per category.
    category_counts = categories.to_numpy(dtype=float)
    average_category_reports = float(np.mean(category_counts)) if len(category_counts) else 0.0
    return {
        "total": int(len(df)), "lost": lost, "found": found,
        "recovered": recovered,
        "recovery_rate": round(recovered / lost * 100, 1) if lost else 0.0,
        "top_category": str(categories.index[0]) if len(categories) else "No data",
        "top_location": str(locations.index[0]) if len(locations) else "No data",
        "monthly": monthly, "categories": categories,
        "locations": locations,
        "average_category_reports": round(average_category_reports, 2)
    }
