# -*- coding: utf-8 -*-
"""
数据分析：读取清洗后的天气数据，完成年度/月度/季节/趋势/相关性统计。
用法：python analysis/analyze.py
输出：data/processed/analysis_result.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402

SEASON_ORDER = ["春季", "夏季", "秋季", "冬季"]
CORR_COLS = ["temp_mean", "temp_range", "humidity_mean", "precip_sum",
             "sunshine_hours", "wind_speed_max", "radiation_sum", "et0"]


def main():
    df = pd.read_csv(C.CLEAN_CSV, encoding="utf-8-sig")

    # ---- 1) 总体概览 ----
    full_years = df[df["year"] < df["year"].max()]  # 剔除不完整年份（2026 只到 11-11）
    hottest = df.loc[df["temp_max"].idxmax()]
    coldest = df.loc[df["temp_min"].idxmin()]
    overview = {
        "rows": int(len(df)),
        "start_date": df["date"].min(),
        "end_date": df["date"].max(),
        "avg_temp": round(df["temp_mean"].mean(), 1),
        "avg_humidity": round(df["humidity_mean"].mean(), 1),
        "hottest": {"date": hottest["date"], "temp_max": float(hottest["temp_max"])},
        "coldest": {"date": coldest["date"], "temp_min": float(coldest["temp_min"])},
        "annual_precip_avg": round(full_years.groupby("year")["precip_sum"].sum().mean(), 1),
        "annual_sunshine_avg": round(full_years.groupby("year")["sunshine_hours"].sum().mean(), 1),
        "annual_rainy_days_avg": round(full_years.groupby("year")["is_rain"].sum().mean(), 1),
        "full_years": [int(y) for y in sorted(full_years["year"].unique())],
    }

    # ---- 2) 年度统计 ----
    yearly = (df.groupby("year")
              .agg(days=("date", "count"), temp_mean=("temp_mean", "mean"), temp_max=("temp_max", "max"),
                   temp_min=("temp_min", "min"), precip_sum=("precip_sum", "sum"),
                   rainy_days=("is_rain", "sum"), sunshine_hours=("sunshine_hours", "sum"))
              .round(1).reset_index())

    # 年度均温线性趋势（℃/年），只用完整年份
    y_full = yearly[yearly["year"].isin(overview["full_years"])]
    slope = float(np.polyfit(y_full["year"], y_full["temp_mean"], 1)[0])

    # ---- 3) 月度气候态（完整年份 1-12 月多年平均）----
    months = full_years.groupby(["year", "month"])
    monthly = (full_years.groupby("month")
               .agg(temp_mean=("temp_mean", "mean"), temp_max=("temp_max", "mean"), temp_min=("temp_min", "mean"),
                    sunshine_hours=("sunshine_hours", "mean"), humidity_mean=("humidity_mean", "mean"))
               .round(2))
    monthly["precip_sum"] = months["precip_sum"].sum().groupby("month").mean().round(1)
    monthly["rainy_days"] = months["is_rain"].sum().groupby("month").mean().round(1)
    monthly = monthly.reset_index()

    # ---- 4) 季节统计（完整年份）----
    seasons = full_years.groupby(["year", "season"])
    seasonal = (full_years.groupby("season")
                .agg(temp_mean=("temp_mean", "mean"), sunshine_hours=("sunshine_hours", "mean"))
                .round(2).reindex(SEASON_ORDER))
    seasonal["precip_sum"] = seasons["precip_sum"].sum().groupby("season").mean().round(1)
    seasonal["rainy_days"] = seasons["is_rain"].sum().groupby("season").mean().round(1)
    seasonal = seasonal.reset_index()

    # ---- 5) 相关性（Pearson）----
    corr = df[CORR_COLS].corr().round(3)
    corr_pairs = (corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool))
                  .stack().sort_values(key=abs, ascending=False).round(3))
    corr_top = [{"pair": f"{a} ~ {b}", "r": float(v)} for (a, b), v in corr_pairs.head(8).items()]

    # ---- 6) 极值 Top5 ----
    top = lambda col, n=5: df.nlargest(n, col)[["date", col]].to_dict("records")
    extremes = {"hot_days": top("temp_max"), "cold_days": df.nsmallest(5, "temp_min")[["date", "temp_min"]].to_dict("records"),
                "rain_days": top("precip_sum")}

    result = {"overview": overview, "trend": {"temp_slope_per_year": round(slope, 3), "years": overview["full_years"]},
              "yearly": yearly.to_dict("records"), "monthly": monthly.to_dict("records"),
              "seasonal": seasonal.to_dict("records"), "corr_top": corr_top, "extremes": extremes}
    C.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    (C.PROCESSED_DIR / "analysis_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- 控制台摘要 ----
    o = overview
    print(f"[分析] 样本 {o['rows']} 条（{o['start_date']} ~ {o['end_date']}），年均温 {o['avg_temp']}℃，均湿度 {o['avg_humidity']}%")
    print(f"[分析] 最热 {o['hottest']['date']} {o['hottest']['temp_max']}℃；最冷 {o['coldest']['date']} {o['coldest']['temp_min']}℃")
    print(f"[分析] 完整年份年均降水 {o['annual_precip_avg']}mm，年均日照 {o['annual_sunshine_avg']}h，年均雨日 {o['annual_rainy_days_avg']} 天")
    print(f"[分析] 年均温趋势：{slope:+.3f} ℃/年")
    print("[分析] 季节：" + "；".join(f"{r.season} {r.temp_mean:.1f}℃/{r.precip_sum:.0f}mm" for r in seasonal.itertuples()))
    print("[分析] 最高相关：" + "；".join(f"{c['pair']} r={c['r']}" for c in corr_top[:5]))
    print(f"[分析] 结果已写入：{C.PROCESSED_DIR / 'analysis_result.json'}")


if __name__ == "__main__":
    main()
