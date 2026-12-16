# -*- coding: utf-8 -*-
"""模型评估图：测试集预测对比 + 特征重要性。
用法：python model/plots.py
输出：figures/06_model_eval.png、figures/07_feature_importance.png
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False


def main():
    res = json.loads((C.PROCESSED_DIR / "model_result.json").read_text(encoding="utf-8"))
    df = pd.read_csv(C.PROCESSED_DIR / "model_predictions.csv", encoding="utf-8-sig", parse_dates=["date"])
    C.FIG_DIR.mkdir(parents=True, exist_ok=True)

    # 06 测试集预测 vs 实际（近 180 天展示更清晰）
    tail = df.tail(180)
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot(tail["date"], tail["actual"], color="#8b8d98", lw=1.8, label="实际最高气温")
    ax.plot(tail["date"], tail["pred_rf"], color="#e5484d", lw=1.6, label="随机森林预测")
    m = res["metrics"]
    ax.set_ylabel("最高气温 (℃)"); ax.set_xlabel("日期"); ax.grid(alpha=.25)
    ax.legend(loc="upper left", frameon=False, ncol=2, fontsize=9)
    ax.set_title(f"测试集次日最高气温预测（RMSE={m['随机森林']['RMSE']}℃，R²={m['随机森林']['R2']}；展示最近 180 天）")
    fig.tight_layout()
    fig.savefig(C.FIG_DIR / "06_model_eval.png", dpi=150, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)

    # 07 特征重要性 Top10
    imp = pd.Series(res["feature_importance"]).sort_values().tail(10)
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.barh(imp.index, imp.values, color="#2f6fed", alpha=.8)
    ax.set_xlabel("重要性（不纯度减少）"); ax.grid(axis="x", alpha=.25)
    ax.set_title("随机森林特征重要性 Top10")
    fig.tight_layout()
    fig.savefig(C.FIG_DIR / "07_feature_importance.png", dpi=150, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    print("[图表] 06_model_eval.png、07_feature_importance.png")


if __name__ == "__main__":
    main()
