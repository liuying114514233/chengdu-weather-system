# 成都天气数据分析与气温预测系统

> 课程：《专业综合实战-2》　|　数据源：Open-Meteo 公开历史天气 API（免 Key）

## 一、项目简介

以成都市 2020-01-01 至 2026-11-11 的逐日天气数据为研究对象，构建一套覆盖
**数据采集 → 清洗预处理 → 入库建模 → 数据分析 → 气温预测 → 可视化 → 系统管理** 的 Web 应用系统。

- 数据量：2507 条日级记录（无缺失、无重复）
- 预测目标：次日最高气温（℃，残差建模：今日最高 + 预测变化量）
- 技术栈：Python 3.13 + Pandas + scikit-learn + Flask + ECharts + SQLite（可切换 MySQL）

## 二、目录结构

```
chengdu_weather_system/
├── config.py                 # 全局配置（坐标、字段、路径）
├── requirements.txt
├── collect/
│   └── fetch_weather.py      # 数据采集：调用 Open-Meteo API
├── etl/
│   ├── clean.py              # 数据清洗 + 派生字段 + 入库
│   └── init_mysql.sql        # MySQL 建表脚本（生产库参考）
├── analysis/
│   ├── analyze.py            # 统计分析与相关性分析
│   └── charts.py             # 报告图表（matplotlib）
├── model/
│   ├── features.py           # 特征工程（滞后特征、滑动均值、季节编码）
│   ├── train.py              # 训练岭回归 / 随机森林，输出评估指标与模型文件
│   ├── predict.py            # 次日最高气温预测入口（命令行 / Web 共用）
│   └── plots.py              # 模型评估图与特征重要性图
├── web/
│   ├── app.py                # Flask 入口（登录、页面路由、数据接口）
│   ├── templates/            # base / login / dashboard / predict / admin
│   └── static/               # style.css、echarts.min.js
├── data/
│   ├── raw/                  # 原始数据（json / csv）
│   ├── processed/            # 清洗数据、质量报告、分析/建模结果
│   └── db/weather.db         # SQLite 数据库
├── figures/                  # 分析图表、模型评估图（01~07）
├── docs/                     # 开发日志、部署说明、用户手册
└── tests/                    # 测试用例
```

## 三、数据字典（dwd_daily_weather）

| 字段 | 含义 | 单位 |
|---|---|---|
| date | 日期 | — |
| year / month / day | 年 / 月 / 日 | — |
| season | 季节（春/夏/秋/冬） | — |
| temp_max | 日最高气温 | ℃ |
| temp_min | 日最低气温 | ℃ |
| temp_mean | 日平均气温 | ℃ |
| temp_range | 昼夜温差（最高-最低） | ℃ |
| humidity_mean | 日平均相对湿度 | % |
| precip_sum | 日降水量 | mm |
| precip_hours | 降水时长 | h |
| wind_speed_max | 日最大风速 | km/h |
| wind_dir | 主导风向 | ° |
| radiation_sum | 太阳短波辐射 | MJ/m² |
| et0 | 参考蒸散量 | mm |
| sunshine_hours | 日照时长 | h |
| is_rain | 是否降水（>0.1mm 记为 1） | — |

## 四、快速开始

```bash
# 1. 安装依赖（建议在虚拟环境内）
pip install -r requirements.txt

# 2. 采集数据（默认抓取 2020-01-01 至 2026-11-11）
python collect/fetch_weather.py

# 3. 清洗并入库
python etl/clean.py

# 4. 数据分析与图表
python analysis/analyze.py
python analysis/charts.py

# 5. 模型训练与预测
python model/train.py
python model/predict.py
python model/plots.py

# 6. 启动 Web 系统（http://127.0.0.1:5000）
python web/app.py
```

- 演示账号：`admin` / `admin123`（配置见 `config.py`）
- 页面：数据大屏（`/`）、气温预测（`/predict`）、系统管理（`/admin`）
- 依赖安装需联网，项目内已内置 ECharts 本地文件，页面不依赖外网 CDN

## 五、数据来源说明

- 来源：Open-Meteo Historical Weather API（https://open-meteo.com），免费开放、无需 API Key
- 坐标：成都市中心附近（30.67°N, 104.06°E），时区 Asia/Shanghai
- 采集时间：见 `data/raw/chengdu_weather_raw.json` 的 `meta.fetched_at`
