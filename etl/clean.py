# -*- coding: utf-8 -*-
"""
数据清洗与入库：读取原始 JSON -> 清洗/派生字段 -> 输出干净 CSV -> 写入 SQLite。
用法：python etl/clean.py
"""
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402

# 接口字段 -> 业务短名
RENAME = {
    "temperature_2m_max": "temp_max",
    "temperature_2m_min": "temp_min",
    "temperature_2m_mean": "temp_mean",
    "relative_humidity_2m_mean": "humidity_mean",
    "precipitation_sum": "precip_sum",
    "precipitation_hours": "precip_hours",
    "wind_speed_10m_max": "wind_speed_max",
    "wind_direction_10m_dominant": "wind_dir",
    "shortwave_radiation_sum": "radiation_sum",
    "et0_fao_evapotranspiration": "et0",
    "sunshine_duration": "sunshine_hours",
}

# 月份 -> 季节
SEASON = {12: "冬季", 1: "冬季", 2: "冬季", 3: "春季", 4: "春季", 5: "春季",
          6: "夏季", 7: "夏季", 8: "夏季", 9: "秋季", 10: "秋季", 11: "秋季"}

# 异常值裁剪范围（物理合理区间；降水为自然长尾，不做 IQR 截断）
BOUNDS = {
    "temp_max": (-10, 45), "temp_min": (-15, 35), "temp_mean": (-15, 40),
    "humidity_mean": (0, 100), "precip_sum": (0, 300), "wind_speed_max": (0, 80),
}

COLS = ["date", "year", "month", "day", "season", "temp_max", "temp_min", "temp_mean", "temp_range",
        "humidity_mean", "precip_sum", "precip_hours", "wind_speed_max", "wind_dir",
        "radiation_sum", "et0", "sunshine_hours", "is_rain"]


def main():
    raw = json.loads(C.RAW_JSON.read_text(encoding="utf-8"))
    df = pd.DataFrame(raw["daily"]).rename(columns=RENAME)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    # ---- 1) 清洗前质量检查 ----
    miss_before = {k: int(v) for k, v in df.isna().sum().items() if v > 0}
    n_dup = int(df["date"].duplicated().sum())
    n_missing_days = len(pd.date_range(df["date"].min(), df["date"].max(), freq="D")) - len(df)

    # ---- 2) 清洗：插值补缺 -> 去重 -> 异常值裁剪 ----
    num_cols = [c for c in df.columns if c != "date"]
    df[num_cols] = df[num_cols].interpolate().ffill().bfill()
    df = df.drop_duplicates(subset=["date"]).reset_index(drop=True)

    outlier_log = {}
    for c, (lo, hi) in BOUNDS.items():
        n = int(((df[c] < lo) | (df[c] > hi)).sum())
        if n:
            outlier_log[c] = {"count": n, "bounds": [lo, hi]}
            df[c] = df[c].clip(lo, hi)

    # ---- 3) 派生字段 ----
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["day"] = df["date"].dt.day
    df["season"] = df["month"].map(SEASON)
    df["temp_range"] = (df["temp_max"] - df["temp_min"]).round(1)
    df["is_rain"] = (df["precip_sum"] > 0.1).astype(int)
    df["sunshine_hours"] = (df["sunshine_hours"] / 3600).round(2)  # 接口单位为秒
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    df = df[COLS].round(2)

    # ---- 4) 输出干净数据 CSV ----
    C.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(C.CLEAN_CSV, index=False, encoding="utf-8-sig")

    # ---- 5) 入库 SQLite（表随 DataFrame 自动建/覆盖）----
    C.DB_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(C.DB_PATH)
    df.to_sql("dwd_daily_weather", con, if_exists="replace", index=False)
    log = {"run_time": raw["meta"].get("fetched_at"), "source": raw["meta"].get("source"),
           "n_records": len(df), "start_date": df["date"].min(), "end_date": df["date"].max(),
           "status": "success"}
    pd.DataFrame([log]).to_sql("collect_log", con, if_exists="append", index=False)
    con.close()

    # ---- 6) 输出质量报告 ----
    report = {
        "meta": raw["meta"],
        "rows": int(len(df)),
        "date_range": [df["date"].min(), df["date"].max()],
        "missing_values_before": miss_before,
        "missing_values_after": {k: int(v) for k, v in df.isna().sum().items() if v > 0},
        "duplicates": n_dup,
        "missing_days": int(n_missing_days),
        "outliers_clipped": outlier_log,
        "columns": COLS,
    }
    C.QUALITY_REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[清洗] 行数：{len(df)}，时间范围：{df['date'].min()} ~ {df['date'].max()}")
    print(f"[清洗] 缺失值（清洗前）：{miss_before or '无'}；重复记录：{n_dup}；缺失日期：{n_missing_days}")
    print(f"[清洗] 异常值缩尾：{outlier_log or '无'}")
    print(f"[清洗] 干净数据：{C.CLEAN_CSV}")
    print(f"[清洗] 入库完成：{C.DB_PATH} -> dwd_daily_weather")


if __name__ == "__main__":
    main()
