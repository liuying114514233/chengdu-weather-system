# -*- coding: utf-8 -*-
"""特征工程：由历史日数据构造「次日最高气温」预测所需的特征。"""
import numpy as np
import pandas as pd

LAG_COLS = ["temp_max", "temp_min", "humidity_mean", "precip_sum", "sunshine_hours"]
FEATURES = ([f"{c}_lag{k}" for k in (1, 2, 3) for c in LAG_COLS]
            + ["temp_max_roll3", "temp_max_roll7", "doy_sin", "doy_cos"])


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """给每一天构造特征列（只用当天及以前已知的数据；日历编码指向次日）"""
    d = df.sort_values("date").reset_index(drop=True).copy()
    for k in (1, 2, 3):
        for c in LAG_COLS:
            d[f"{c}_lag{k}"] = d[c].shift(k)
    d["temp_max_roll3"] = d["temp_max"].shift(1).rolling(3).mean()
    d["temp_max_roll7"] = d["temp_max"].shift(1).rolling(7).mean()
    doy = pd.to_datetime(d["date"]).dt.dayofyear + 1  # 预测日的年内日序
    d["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    d["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    return d


def build_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """构造训练/测试集：特征 + 目标列 target（次日最高气温相对今日的变化量，℃），去掉含空值的行"""
    d = add_features(df)
    d["target"] = d["temp_max"].shift(-1) - d["temp_max"]
    return d.dropna(subset=FEATURES + ["target"]).reset_index(drop=True)
