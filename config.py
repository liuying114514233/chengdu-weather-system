# -*- coding: utf-8 -*-
"""项目全局配置：成都天气数据分析与气温预测系统"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
DB_DIR = DATA_DIR / "db"
FIG_DIR = BASE_DIR / "figures"
DOCS_DIR = BASE_DIR / "docs"

# 数据源：Open-Meteo 免费历史天气 API（无需 API Key）
CITY = "成都"
LAT = 30.67
LON = 104.06
TIMEZONE = "Asia/Shanghai"
API_URL = "https://archive-api.open-meteo.com/v1/archive"
START_DATE = "2020-01-01"
END_DATE = "2026-11-11"

# 采集字段（日级）
DAILY_FIELDS = [
    "temperature_2m_max", "temperature_2m_min", "temperature_2m_mean",
    "relative_humidity_2m_mean", "precipitation_sum", "precipitation_hours",
    "wind_speed_10m_max", "wind_direction_10m_dominant", "shortwave_radiation_sum",
    "et0_fao_evapotranspiration", "sunshine_duration",
]

# 数据文件与本地演示数据库（SQLite；生产可切 MySQL，见 etl/init_mysql.sql）
DB_PATH = DB_DIR / "weather.db"
RAW_JSON = RAW_DIR / "chengdu_weather_raw.json"
RAW_CSV = RAW_DIR / "chengdu_weather_raw.csv"
CLEAN_CSV = PROCESSED_DIR / "chengdu_weather_clean.csv"
QUALITY_REPORT = PROCESSED_DIR / "quality_report.json"

# 演示账号
ADMIN_USER = "admin"
ADMIN_PWD = "admin123"
