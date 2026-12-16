# -*- coding: utf-8 -*-
"""
模型训练与评估：预测成都次日最高气温（℃，temp_max）。
用法：python model/train.py
输出：model/weather_model.pkl、data/processed/model_result.json、data/processed/model_predictions.csv
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from model.features import FEATURES, build_dataset  # noqa: E402

SPLIT_DATE = "2025-01-01"  # 按时间切分：之前训练，之后测试


def evaluate(y_true, y_pred):
    return {"RMSE": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 2),
            "MAE": round(float(mean_absolute_error(y_true, y_pred)), 2),
            "R2": round(float(r2_score(y_true, y_pred)), 4)}


def main():
    df = pd.read_csv(C.CLEAN_CSV, encoding="utf-8-sig")
    data = build_dataset(df)

    train = data[data["date"] < SPLIT_DATE]
    test = data[data["date"] >= SPLIT_DATE]
    X_train, X_test = train[FEATURES], test[FEATURES]
    y_train = train["target"]                  # 训练目标：次日最高气温变化量
    today = test["temp_max"].values            # 今日最高气温
    y_test = today + test["target"].values     # 还原为「次日最高气温」真值

    models = {
        "岭回归": make_pipeline(StandardScaler(), Ridge(alpha=10.0)),
        "随机森林": RandomForestRegressor(n_estimators=300, min_samples_leaf=2, random_state=42, n_jobs=-1),
    }
    preds, metrics = {}, {}
    for name, model in models.items():
        model.fit(X_train, y_train)
        pred = today + model.predict(X_test)   # 今日最高 + 预测变化量
        preds[name] = pred
        metrics[name] = evaluate(y_test, pred)
        print(f"[建模] {name}：RMSE={metrics[name]['RMSE']}  MAE={metrics[name]['MAE']}  R2={metrics[name]['R2']}")

    # 基线：用今天的最高气温直接当作明天的预测
    baseline = evaluate(y_test, today)
    metrics["持续性基线"] = baseline
    print(f"[建模] 持续性基线：RMSE={baseline['RMSE']}  MAE={baseline['MAE']}  R2={baseline['R2']}")

    rf = models["随机森林"]
    importance = (pd.Series(rf.feature_importances_, index=FEATURES)
                  .sort_values(ascending=False).round(4))
    print("[建模] 特征重要性 Top8：" + "、".join(f"{k} {v:.3f}" for k, v in importance.head(8).items()))

    # 保存模型与评估结果
    (C.BASE_DIR / "model").mkdir(exist_ok=True)
    with open(C.BASE_DIR / "model" / "weather_model.pkl", "wb") as f:
        pickle.dump({"rf": rf, "ridge": models["岭回归"], "features": FEATURES}, f)

    result = {"target": "次日最高气温 temp_max（℃）",
              "approach": "预测次日最高气温变化量（残差建模），最终预测 = 今日最高气温 + 预测变化量",
              "split_date": SPLIT_DATE, "n_train": int(len(train)), "n_test": int(len(test)),
              "test_period": [test["date"].min(), test["date"].max()],
              "metrics": metrics,
              "feature_importance": {k: float(v) for k, v in importance.head(15).items()}}
    (C.PROCESSED_DIR / "model_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    out = pd.DataFrame({"date": test["date"], "actual": y_test,
                        "pred_rf": preds["随机森林"].round(2), "pred_ridge": preds["岭回归"].round(2)})
    out.to_csv(C.PROCESSED_DIR / "model_predictions.csv", index=False, encoding="utf-8-sig")
    print(f"[建模] 训练集 {len(train)} 条（<{SPLIT_DATE}），测试集 {len(test)} 条（{out['date'].min()} ~ {out['date'].max()}）")
    print(f"[建模] 模型：{C.BASE_DIR / 'model' / 'weather_model.pkl'}")


if __name__ == "__main__":
    main()
