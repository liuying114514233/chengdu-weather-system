# -*- coding: utf-8 -*-
"""
数据采集：调用 Open-Meteo 免费历史天气 API，抓取成都市逐日天气数据。
用法：python collect/fetch_weather.py [--start 2020-01-01] [--end 2026-11-11]
输出：data/raw/chengdu_weather_raw.json（原始数据 + meta）、data/raw/chengdu_weather_raw.csv（便于查看）
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402


def fetch(start_date: str, end_date: str, timeout: int = 30) -> dict:
    """调用接口，组装 {meta, daily} 并落盘原始 JSON/CSV"""
    params = {
        "latitude": C.LAT, "longitude": C.LON,
        "start_date": start_date, "end_date": end_date,
        "daily": ",".join(C.DAILY_FIELDS), "timezone": C.TIMEZONE,
    }
    data = requests.get(C.API_URL, params=params, timeout=timeout).json()
    if "daily" not in data:
        raise RuntimeError(f"接口返回异常: {str(data)[:300]}")

    rows = pd.DataFrame(data["daily"]).rename(columns={"time": "date"}).to_dict("records")
    payload = {
        "meta": {
            "city": C.CITY, "latitude": data["latitude"], "longitude": data["longitude"],
            "elevation": data["elevation"], "timezone": data["timezone"],
            "start_date": start_date, "end_date": end_date,
            "fetched_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source": "Open-Meteo Historical Weather API", "n_records": len(rows),
        },
        "daily": rows,
    }

    C.RAW_DIR.mkdir(parents=True, exist_ok=True)
    C.RAW_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    pd.DataFrame(rows).to_csv(C.RAW_CSV, index=False, encoding="utf-8-sig")
    return payload


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default=C.START_DATE)
    ap.add_argument("--end", default=C.END_DATE)
    args = ap.parse_args()

    print(f"[采集] 成都 ({C.LAT}, {C.LON}) {args.start} ~ {args.end} ...")
    payload = fetch(args.start, args.end)
    rows = payload["daily"]
    print(f"[采集] 完成：{len(rows)} 条，起始 {rows[0]['date']}，结束 {rows[-1]['date']}")
    print(f"[采集] 原始文件：{C.RAW_JSON}")
    print(f"[采集] 原始 CSV：{C.RAW_CSV}")


if __name__ == "__main__":
    main()
