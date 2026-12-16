# -*- coding: utf-8 -*-
"""系统测试：数据质量、分析结果、模型指标、预测与 Web 接口。运行：pytest tests -q"""
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config as C  # noqa: E402
from model.predict import predict_next_day  # noqa: E402
from web.app import app  # noqa: E402


@pytest.fixture(scope="module")
def df():
    return pd.read_csv(C.CLEAN_CSV, encoding="utf-8-sig")


@pytest.fixture()
def client():
    app.config.update(TESTING=True)
    with app.test_client() as c:
        yield c


# ---------------- 数据质量 ----------------
def test_clean_shape(df):
    assert df.shape == (2507, 18)
    assert df["date"].min() == "2020-01-01" and df["date"].max() == "2026-11-11"


def test_clean_quality(df):
    assert df.isna().sum().sum() == 0
    assert df["date"].duplicated().sum() == 0
    assert set(df["season"].unique()) == {"春季", "夏季", "秋季", "冬季"}
    assert df["is_rain"].isin([0, 1]).all()
    assert (df["temp_max"] >= df["temp_min"]).all()
    assert (df["temp_range"] >= 0).all()
    assert df["sunshine_hours"].between(0, 24).all()
    assert df["humidity_mean"].between(0, 100).all()


def test_sqlite_loaded(df):
    con = sqlite3.connect(C.DB_PATH)
    assert con.execute("SELECT COUNT(*) FROM dwd_daily_weather").fetchone()[0] == len(df)
    assert con.execute("SELECT COUNT(*) FROM collect_log").fetchone()[0] >= 1
    con.close()


def test_quality_report():
    rep = json.loads(C.QUALITY_REPORT.read_text(encoding="utf-8"))
    assert rep["rows"] == 2507
    assert rep["missing_values_after"] == {} and rep["duplicates"] == 0 and rep["missing_days"] == 0


# ---------------- 分析结果 ----------------
def test_analysis_result():
    res = json.loads((C.PROCESSED_DIR / "analysis_result.json").read_text(encoding="utf-8"))
    assert len(res["monthly"]) == 12 and len(res["seasonal"]) == 4 and len(res["yearly"]) == 7
    assert 15 < res["overview"]["avg_temp"] < 20
    assert res["overview"]["rows"] == 2507
    # 四季降水量之和应接近完整年份年均降水量
    s = sum(x["precip_sum"] for x in res["seasonal"])
    assert abs(s - res["overview"]["annual_precip_avg"]) < 5
    assert -1 < res["trend"]["temp_slope_per_year"] < 1


# ---------------- 模型与预测 ----------------
def test_model_metrics():
    res = json.loads((C.PROCESSED_DIR / "model_result.json").read_text(encoding="utf-8"))
    m = res["metrics"]
    assert m["岭回归"]["R2"] > 0.85 and m["岭回归"]["RMSE"] < m["持续性基线"]["RMSE"]
    assert m["随机森林"]["R2"] > 0.85
    assert len(res["feature_importance"]) == 15
    assert (ROOT / "model" / "weather_model.pkl").exists()


def test_predict_next_day():
    r = predict_next_day()
    assert r["based_on"] == "2026-11-11" and r["predict_date"] == "2026-11-12"
    assert -5 <= r["predict_temp_max"] <= 45
    assert abs(r["predict_temp_max"] - r["today_temp_max"]) < 10


# ---------------- Web 页面与接口 ----------------
def test_login_required(client):
    r = client.get("/", follow_redirects=False)
    assert r.status_code == 302 and "/login" in r.headers["Location"]
    for path in ["/predict", "/admin"]:
        assert client.get(path, follow_redirects=False).status_code == 302


def test_login_flow(client):
    r = client.post("/login", data={"username": "admin", "password": "wrong"})
    assert r.status_code == 200 and "用户名或密码错误" in r.get_data(as_text=True)
    r = client.post("/login", data={"username": "admin", "password": "admin123"}, follow_redirects=False)
    assert r.status_code == 302
    for path in ["/", "/predict", "/admin"]:
        resp = client.get(path)
        assert resp.status_code == 200
        assert "成都天气" in resp.get_data(as_text=True)


def test_apis(client):
    client.post("/login", data={"username": "admin", "password": "admin123"})
    r = client.get("/api/overview").get_json()
    assert r["overview"]["rows"] == 2507 and "predict_temp_max" in r["predict"]
    assert len(client.get("/api/monthly").get_json()) == 12
    assert len(client.get("/api/seasonal").get_json()) == 4
    assert len(client.get("/api/yearly").get_json()) == 7
    assert len(client.get("/api/series?days=90").get_json()["dates"]) == 90
    assert client.get("/api/corr").get_json()["labels"][0] == "均温"
    assert len(client.get("/api/predictions?n=120").get_json()["dates"]) == 120
    assert len(client.get("/api/logs").get_json()) >= 1
    assert "metrics" in client.get("/api/model").get_json()
    assert "predict_date" in client.get("/api/predict").get_json()


def test_logout(client):
    client.post("/login", data={"username": "admin", "password": "admin123"})
    client.get("/logout")
    assert client.get("/", follow_redirects=False).status_code == 302
