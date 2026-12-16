# -*- coding: utf-8 -*-
"""
Web 入口：成都天气数据分析与气温预测系统（Flask）。
运行：python web/app.py   （默认 http://127.0.0.1:5000，账号 admin / admin123）
"""
import json
import sqlite3
import sys
from functools import wraps
from pathlib import Path

import pandas as pd
from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from model.predict import predict_next_day  # noqa: E402

app = Flask(__name__)
app.secret_key = "chengdu-weather-demo-2026"
app.json.sort_keys = False  # 保持接口返回的键顺序（如特征重要性排名）

CORR_COLS = ["temp_mean", "temp_range", "humidity_mean", "precip_sum",
             "sunshine_hours", "wind_speed_max", "radiation_sum", "et0"]
CORR_LABELS = ["均温", "温差", "湿度", "降水", "日照", "风速", "辐射", "蒸散"]


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_df():
    return pd.read_csv(C.CLEAN_CSV, encoding="utf-8-sig")


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("user"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


# ---------------- 页面 ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("username") == C.ADMIN_USER and request.form.get("password") == C.ADMIN_PWD:
            session["user"] = C.ADMIN_USER
            return redirect(url_for("dashboard"))
        flash("用户名或密码错误，请重试（演示账号 admin / admin123）")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    return render_template("dashboard.html", active="dashboard", user=session["user"])


@app.route("/predict")
@login_required
def predict_page():
    return render_template("predict.html", active="predict", user=session["user"])


@app.route("/admin")
@login_required
def admin_page():
    return render_template("admin.html", active="admin", user=session["user"])


# ---------------- 数据接口 ----------------
@app.route("/api/overview")
def api_overview():
    res = read_json(C.PROCESSED_DIR / "analysis_result.json")
    df = load_df()
    last = df.iloc[-1]
    latest = {k: (last[k] if k == "date" else float(last[k]))
              for k in ["date", "temp_max", "temp_min", "temp_mean", "humidity_mean",
                        "precip_sum", "sunshine_hours", "wind_speed_max"]}
    model = read_json(C.PROCESSED_DIR / "model_result.json")
    return jsonify({"overview": res["overview"], "latest": latest,
                    "predict": predict_next_day(df), "metrics": model["metrics"]})


@app.route("/api/monthly")
def api_monthly():
    return jsonify(read_json(C.PROCESSED_DIR / "analysis_result.json")["monthly"])


@app.route("/api/yearly")
def api_yearly():
    return jsonify(read_json(C.PROCESSED_DIR / "analysis_result.json")["yearly"])


@app.route("/api/seasonal")
def api_seasonal():
    return jsonify(read_json(C.PROCESSED_DIR / "analysis_result.json")["seasonal"])


@app.route("/api/corr")
def api_corr():
    cm = load_df()[CORR_COLS].corr().round(2)
    return jsonify({"labels": CORR_LABELS, "values": cm.values.tolist()})


@app.route("/api/series")
def api_series():
    days = min(int(request.args.get("days", 90)), 2507)
    tail = load_df().tail(days)
    return jsonify({"dates": tail["date"].tolist(),
                    "temp_max": tail["temp_max"].astype(float).tolist(),
                    "temp_min": tail["temp_min"].astype(float).tolist(),
                    "temp_mean": tail["temp_mean"].astype(float).tolist()})


@app.route("/api/predict")
def api_predict():
    return jsonify(predict_next_day())


@app.route("/api/predictions")
def api_predictions():
    n = min(int(request.args.get("n", 120)), 679)
    tail = pd.read_csv(C.PROCESSED_DIR / "model_predictions.csv", encoding="utf-8-sig").tail(n)
    return jsonify({"dates": tail["date"].tolist(), "actual": tail["actual"].astype(float).tolist(),
                    "pred_ridge": tail["pred_ridge"].astype(float).tolist(),
                    "pred_rf": tail["pred_rf"].astype(float).tolist()})


@app.route("/api/logs")
def api_logs():
    con = sqlite3.connect(C.DB_PATH)
    con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute(
        "SELECT run_time, source, n_records, start_date, end_date, status FROM collect_log ORDER BY id DESC")]
    con.close()
    return jsonify(rows)


@app.route("/api/model")
def api_model():
    return jsonify(read_json(C.PROCESSED_DIR / "model_result.json"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
