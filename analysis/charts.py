# -*- coding: utf-8 -*-
"""
可视化：基于分析结果与清洗数据生成报告用图表。
用法：python analysis/charts.py
输出：figures/01_monthly_climate.png ~ 05_daily_series.png
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
BLUE, RED, ORANGE, GREEN, GREY = "#2f6fed", "#e5484d", "#f5a524", "#30a46c", "#8b8d98"


def save(fig, name):
    C.FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(C.FIG_DIR / name, dpi=150, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    print(f"[图表] {name}")


def main():
    df = pd.read_csv(C.CLEAN_CSV, encoding="utf-8-sig")
    res = json.loads((C.PROCESSED_DIR / "analysis_result.json").read_text(encoding="utf-8"))
    monthly, yearly, seasonal = res["monthly"], res["yearly"], res["seasonal"]

    # 01 月度气候态：气温曲线 + 降水柱
    m = pd.DataFrame(monthly)
    fig, ax1 = plt.subplots(figsize=(9, 4.8))
    ax1.bar(m["month"], m["precip_sum"], color=BLUE, alpha=.35, label="月降水量")
    ax1.set_ylabel("月降水量 (mm)", color=BLUE); ax1.set_xticks(range(1, 13)); ax1.set_xlabel("月份")
    ax2 = ax1.twinx()
    ax2.plot(m["month"], m["temp_mean"], "-o", color=RED, lw=2, label="月均温")
    ax2.plot(m["month"], m["temp_max"], "--", color=ORANGE, lw=1.3, label="月均最高温")
    ax2.plot(m["month"], m["temp_min"], "--", color=BLUE, lw=1.3, label="月均最低温")
    ax2.set_ylabel("气温 (℃)"); ax2.grid(alpha=.25)
    h1, l1 = ax1.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper center", ncol=4, fontsize=8, frameon=False)
    ax1.set_title("成都月度气候态（2020—2025 完整年份多年平均）")
    save(fig, "01_monthly_climate.png")

    # 02 年度趋势：年均温 + 线性趋势 + 年降水（仅完整年份，2026 截至 11-11 不参与年度对比）
    y_all = pd.DataFrame(yearly)
    y = y_all[y_all["year"].isin(res["trend"]["years"])]
    fig, ax1 = plt.subplots(figsize=(9, 4.8))
    ax1.bar(y["year"], y["precip_sum"], color=BLUE, alpha=.3, label="年降水量")
    ax1.set_ylabel("年降水量 (mm)", color=BLUE); ax1.set_xlabel("年份")
    ax2 = ax1.twinx()
    ax2.plot(y["year"], y["temp_mean"], "-o", color=RED, lw=2, label="年均温")
    slope, intercept = np.polyfit(y["year"], y["temp_mean"], 1)
    ax2.plot(y["year"], slope * y["year"] + intercept, "--", color=GREY, lw=1.5,
             label=f"趋势 {slope:+.2f}℃/年")
    ax2.set_ylabel("年均温 (℃)"); ax2.grid(alpha=.25)
    ax2.set_xticks(y["year"])
    h1, l1 = ax1.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper center", ncol=3, fontsize=8, frameon=False)
    ax1.set_title("成都年度气温与降水变化（2020—2025 完整年份）")
    save(fig, "02_yearly_trend.png")

    # 03 季节分布：均温柱 + 雨日
    s = pd.DataFrame(seasonal)
    fig, ax1 = plt.subplots(figsize=(7.5, 4.5))
    bars = ax1.bar(s["season"], s["temp_mean"], color=[GREEN, RED, ORANGE, BLUE], alpha=.8, width=.55)
    ax1.set_ylabel("季节平均气温 (℃)"); ax1.set_ylim(0, s["temp_mean"].max() * 1.25)
    for bar, v in zip(bars, s["temp_mean"]):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + .4, f"{v:.1f}℃", ha="center", fontsize=10)
    ax2 = ax1.twinx()
    ax2.plot(s["season"], s["rainy_days"], "-o", color=GREY, lw=2, label="平均雨日")
    ax2.set_ylabel("平均雨日 (天)"); ax2.grid(alpha=.2)
    ax1.set_title("成都四季平均气温与雨日")
    save(fig, "03_seasonal.png")

    # 04 相关性热力图
    corr_cols = ["temp_mean", "temp_range", "humidity_mean", "precip_sum",
                 "sunshine_hours", "wind_speed_max", "radiation_sum", "et0"]
    labels = ["均温", "温差", "湿度", "降水", "日照", "风速", "辐射", "蒸散"]
    cm = df[corr_cols].corr()
    fig, ax = plt.subplots(figsize=(7.2, 6))
    im = ax.imshow(cm, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(labels)), labels, rotation=45, ha="right"); ax.set_yticks(range(len(labels)), labels)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, f"{cm.iloc[i, j]:.2f}", ha="center", va="center", fontsize=9,
                    color="white" if abs(cm.iloc[i, j]) > .6 else "black")
    fig.colorbar(im, ax=ax, shrink=.8, label="Pearson 相关系数")
    ax.set_title("气象要素相关性热力图")
    save(fig, "04_corr_heatmap.png")

    # 05 日气温时间序列（7 日滑动平均降噪）
    d = df.copy()
    d["date"] = pd.to_datetime(d["date"])
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot(d["date"], d["temp_mean"], color=GREY, alpha=.35, lw=.6, label="日平均气温")
    ax.plot(d["date"], d["temp_mean"].rolling(7, center=True).mean(), color=RED, lw=1.6, label="7 日滑动平均")
    ax.set_ylabel("气温 (℃)"); ax.set_xlabel("日期"); ax.grid(alpha=.25)
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    ax.set_title("成都逐日平均气温（2020-01-01 ~ 2026-11-11）")
    save(fig, "05_daily_series.png")


if __name__ == "__main__":
    main()
