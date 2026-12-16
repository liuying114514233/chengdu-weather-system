# -*- coding: utf-8 -*-
"""
预测入口：加载已训练模型，预测成都次日最高气温（供命令行与 Web 调用）。
用法：python model/predict.py
"""
import pickle
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from model.features import FEATURES, add_features  # noqa: E402

MODEL_PATH = C.BASE_DIR / "model" / "weather_model.pkl"


def predict_next_day(df: pd.DataFrame = None) -> dict:
    """用最新一天的数据预测次日最高气温，返回依据日期、预测日期、预测值等"""
    df = pd.read_csv(C.CLEAN_CSV, encoding="utf-8-sig") if df is None else df
    d = add_features(df)
    last = d.iloc[-1]
    with open(MODEL_PATH, "rb") as f:
        bundle = pickle.load(f)
    today_max = float(last["temp_max"])
    # 两个模型都输出「较今日的变化量」，最终 = 今日最高 + 变化量；主预测采用测试集更优的岭回归
    pred_ridge = today_max + float(bundle["ridge"].predict(d.iloc[[-1]][FEATURES])[0])
    pred_rf = today_max + float(bundle["rf"].predict(d.iloc[[-1]][FEATURES])[0])
    next_date = (pd.to_datetime(last["date"]) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    return {"based_on": last["date"], "predict_date": next_date,
            "predict_temp_max": round(pred_ridge, 1), "pred_rf": round(pred_rf, 1),
            "today_temp_max": today_max, "today_temp_min": float(last["temp_min"])}


if __name__ == "__main__":
    r = predict_next_day()
    print(f"[预测] 依据 {r['based_on']} 数据，预测 {r['predict_date']} 最高气温：{r['predict_temp_max']}℃"
          f"（今日最高 {r['today_temp_max']}℃，最低 {r['today_temp_min']}℃）")
