-- 成都天气数据分析与气温预测系统 · MySQL 建表脚本（生产库参考）
CREATE DATABASE IF NOT EXISTS chengdu_weather DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE chengdu_weather;

DROP TABLE IF EXISTS dwd_daily_weather;
CREATE TABLE dwd_daily_weather (
  date         DATE PRIMARY KEY COMMENT '日期',
  year         INT, month INT, day INT,
  season       VARCHAR(8) COMMENT '季节',
  temp_max     DECIMAL(5,2) COMMENT '最高气温 ℃',
  temp_min     DECIMAL(5,2) COMMENT '最低气温 ℃',
  temp_mean    DECIMAL(5,2) COMMENT '平均气温 ℃',
  temp_range   DECIMAL(5,2) COMMENT '昼夜温差 ℃',
  humidity_mean DECIMAL(5,2) COMMENT '平均相对湿度 %',
  precip_sum   DECIMAL(6,2) COMMENT '降水量 mm',
  precip_hours DECIMAL(5,1) COMMENT '降水时长 h',
  wind_speed_max DECIMAL(5,2) COMMENT '最大风速 km/h',
  wind_dir     DECIMAL(5,1) COMMENT '主导风向 °',
  radiation_sum DECIMAL(6,2) COMMENT '太阳辐射 MJ/m²',
  et0          DECIMAL(5,2) COMMENT '参考蒸散量 mm',
  sunshine_hours DECIMAL(5,2) COMMENT '日照时长 h',
  is_rain      TINYINT COMMENT '是否降水'
) COMMENT='成都市逐日天气明细表';

DROP TABLE IF EXISTS collect_log;
CREATE TABLE collect_log (
  id INT AUTO_INCREMENT PRIMARY KEY,
  run_time DATETIME, source VARCHAR(200),
  n_records INT, start_date DATE, end_date DATE, status VARCHAR(16)
);

DROP TABLE IF EXISTS sys_user;
CREATE TABLE sys_user (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(32) UNIQUE NOT NULL,
  password_hash VARCHAR(128) NOT NULL,
  role VARCHAR(16) DEFAULT 'user' COMMENT 'admin / user',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 默认管理员：admin / admin123（由后端脚本写入哈希）
