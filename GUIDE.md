# Hướng dẫn Toàn diện - Hệ thống Tưới nước Thông minh

## Mục lục
1. [Tổng quan Hệ thống](#1-tổng-quan-hệ-thống)
2. [Phần Cứng & Sơ đồ Kết nối](#2-phần-cứng--sơ-đồ-kết-nối)
3. [Cài đặt Adafruit IO](#3-cài-đặt-adafruit-io)
4. [Cơ sở dữ liệu SQLite](#4-cơ-sở-dữ-liệu-sqlite)
5. [Upload Code lên Yolobit](#5-upload-code-lên-yolobit)
6. [Troubleshooting](#6-troubleshooting)

---

## 1. Tổng quan Hệ thống

### Kiến trúc 4 tầng

```
┌─────────────────────────────────────────────────────────────┐
│  TẦNG 1: PHẦN CỨNG (Hardware Layer)                        │
│  - Yolobit ESP32 (MicroPython)                              │
│  - DHT20 Sensor (I2C): Nhiệt độ + Độ ẩm không khí          │
│  - Soil Sensor (Analog P13): Độ ẩm đất                     │
│  - Relay (GPIO P14): Điều khiển máy bơm                    │
└────────────────────┬────────────────────────────────────────┘
                     │
                     │ Serial USB (OhStem protocol)
                     │ !:TEMP:28.5# !:HUMI:65# !:SOIL:450#
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  TẦNG 2: EDGE AI (IoT Gateway)                             │
│  - Nhận dữ liệu Serial từ Yolobit                          │
│  - SmartIrrigationAI (Fuzzy Logic Engine)                  │
│  - Gửi dữ liệu lên Cloud (Adafruit IO MQTT)                │
│  - Lưu local (SQLite database)                             │
└────────────────────┬────────────────────────────────────────┘
                     │
                     │ SQLite + MQTT
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  TẦNG 3: CLOUD STORAGE                                     │
│  - Adafruit IO: MQTT broker + Dashboard                    │
│  - SQLite Local: data/smart_irrigation.db                  │
└────────────────────┬────────────────────────────────────────┘
                     │
                     │ REST API
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  TẦNG 4: WEB DASHBOARD                                     │
│  - Flask Backend API (Port 5000)                            │
│  - Bootstrap + Chart.js Frontend                            │
│  - Real-time Charts & Control                               │
└─────────────────────────────────────────────────────────────┘
```

### Dòng chảy dữ liệu

1. **Yolobit** đọc cảm biến → Serial output format `!:KEY:value#`
2. **IoT Gateway** parse dữ liệu → AI quyết định → MQTT + SQLite
3. **Backend API** query SQLite → JSON response
4. **Web Dashboard** fetch API → Chart.js hiển thị real-time

### Công nghệ sử dụng

| Tầng | Công nghệ |
|------|-----------|
| Hardware | Yolobit ESP32, MicroPython |
| Gateway | Python 3.8+, PySerial, Adafruit_IO, NumPy |
| Database | SQLite 3 (built-in), Adafruit IO |
| Backend | Flask 3.0, Flask-CORS |
| Frontend | Bootstrap 5.3, Chart.js 4.4 |
| AI | Fuzzy Logic (custom) |

---

## 2. Phần Cứng & Sơ đồ Kết nối

### Danh sách linh kiện

| Linh kiện | Số lượng | Mô tả |
|-----------|----------|-------|
| Yolobit | 1 | Bo mạch ESP32 |
| DHT20 | 1 | Cảm biến nhiệt độ/độ ẩm I2C |
| Soil Sensor | 1 | Cảm biến độ ẩm đất analog |
| Relay Module | 1 | 5V DC relay 1 kênh |
| Water Pump | 1 | Máy bơm mini 5V |
| Jumper Wires | 10-15 | Dây nối |
| USB Cable | 1 | Micro USB cho Yolobit |

### Sơ đồ kết nối

```
┌─────────────────────────────────────┐
│           YOLOBIT                   │
│                                     │
│  I2C       Analog     Digital       │
│  SCL SDA   P13        P14           │
│  │   │     │          │             │
└──┼───┼─────┼──────────┼─────────────┘
   │   │     │          │
   ▼   ▼     ▼          ▼
┌───────┐ ┌──────┐  ┌────────┐
│ DHT20 │ │ Soil │  │ Relay  │
│ Temp  │ │Sensor│  │ Module │
│ Humid │ │      │  │        │
└───────┘ └──────┘  └────┬───┘
   │        │            │
   │        │            ▼
   │        │      ┌──────────┐
   │        │      │   Pump   │
   │        │      │  (5V DC) │
   │        │      └──────────┘
   ▼        ▼
┌─────────────────────────┐
│   POWER SUPPLY (5V)     │
└─────────────────────────┘
```

### Bảng kết nối chi tiết

#### DHT20 (I2C)
| DHT20 | Yolobit | Chức năng |
|-------|---------|-----------|
| VCC | 3.3V | Nguồn |
| GND | GND | Mass |
| SCL | Pin 22 | I2C Clock |
| SDA | Pin 21 | I2C Data |

#### Soil Sensor (Analog)
| Sensor | Yolobit | Chức năng |
|--------|---------|-----------|
| VCC | 5V | Nguồn |
| GND | GND | Mass |
| A0 | P13 (GPIO36) | Analog Read |

#### Relay Module (Digital)
| Relay | Yolobit | Chức năng |
|-------|---------|-----------|
| VCC | 5V | Nguồn |
| GND | GND | Mass |
| IN | P14 (GPIO26) | Control Signal |
| NO | Pump + | Normally Open |
| COM | VCC 5V | Common |

---

## 3. Cài đặt Adafruit IO

### Bước 1: Tạo tài khoản

1. Truy cập: **https://io.adafruit.com**
2. Nhấn "Get Started for Free"
3. Đăng ký email → Xác nhận

### Bước 2: Lấy Credentials

1. Đăng nhập → Nhấn biểu tượng 🔑 (góc phải)
2. Copy:
   - **Username**: 
   - **Active Key**:

3. Dán vào file `.env`:
```dotenv
AIO_USERNAME
AIO_KEY=aio
```

### Bước 3: Tạo Feeds

Tạo 5 feeds sau (Feeds > Create New Feed):

| Feed Key | Tên | Mô tả |
|----------|-----|-------|
| `temperature` | Temperature | Nhiệt độ (°C) |
| `humidity` | Humidity | Độ ẩm không khí (%) |
| `soil-moisture` | Soil Moisture | Độ ẩm đất (0-1023) |
| `pump-status` | Pump Status | Trạng thái bơm (0/1) |
| `ai-decision` | AI Decision | Độ tin cậy AI (0-1) |

### Bước 4: Tạo Dashboard

1. **Dashboards** → **Create New Dashboard**
2. Thêm blocks:
   - **Gauge**: temperature, humidity, soil-moisture
   - **Toggle**: pump-status
   - **Line Chart**: tất cả feeds (24h)

---

## 4. Cơ sở dữ liệu SQLite

### File location
```
Ada/
└── data/
    └── smart_irrigation.db  (tự động tạo)
```

### Cấu trúc bảng

#### 1. sensor_data
```sql
CREATE TABLE sensor_data (
    id INTEGER PRIMARY KEY,
    temperature REAL,
    humidity REAL,
    soil_moisture REAL,
    pump_status INTEGER,
    ai_confidence REAL,
    timestamp TEXT UNIQUE
)
```

#### 2. settings
```sql
CREATE TABLE settings (
    id INTEGER PRIMARY KEY,
    key TEXT UNIQUE,
    value TEXT
)
```

#### 3. watering_log
```sql
CREATE TABLE watering_log (
    id INTEGER PRIMARY KEY,
    duration INTEGER,
    reason TEXT,
    start_time TEXT
)
```

### Queries thường dùng

**Lấy dữ liệu mới nhất:**
```sql
SELECT * FROM sensor_data 
ORDER BY timestamp DESC LIMIT 1;
```

**Thống kê 24h:**
```sql
SELECT AVG(temperature), AVG(humidity) 
FROM sensor_data 
WHERE timestamp >= datetime('now', '-24 hours');
```

**Export CSV:**
```python
db.export_to_csv('data/export.csv')
```

---

## 5. Upload Code lên Yolobit

### Bước 1: Truy cập OhStem App
1. Mở trình duyệt → https://app.ohstem.vn
2. Đăng nhập tài khoản OhStem

### Bước 2: Chọn thiết bị
1. Nhấn **"Thiết bị"** → Chọn **"Yolobit"**
2. Chọn mode **"Python"** (không phải Block)

### Bước 3: Copy code
1. Mở file `yolobit_sensor.py`
2. Copy toàn bộ code
3. Paste vào editor OhStem

### Bước 4: Kết nối & Upload
1. Cắm USB Yolobit → PC
2. Nhấn **"Kết nối"** → Chọn COM port
3. Nhấn **"Tải xuống"** (Download)
4. Chờ ~10 giây → Thành công

### Bước 5: Kiểm tra
1. Nhấn **"Serial Monitor"**
2. Xem output:
```
!:TEMP:28.5#
!:HUMI:65.2#
!:SOIL:450#
```

---

## 6. Troubleshooting

### Lỗi Serial Port
**Triệu chứng:** `serial.serialutil.SerialException: could not open port 'COM3'`

**Giải pháp:**
1. Kiểm tra Device Manager → Ports (COM & LPT)
2. Xác định đúng COM port
3. Sửa `SERIAL_PORT = 'COM3'` trong `iot_gateway.py`
4. Cài driver CH340: https://sparks.gogo.co.nz/ch340.html

### Lỗi DHT20 Timeout
**Triệu chứng:** `!:ERROR:DHT20 timeout#`

**Giải pháp:**
1. Kiểm tra kết nối I2C (SCL, SDA)
2. Đảo dây SCL ↔ SDA thử
3. Kiểm tra nguồn 3.3V

### Lỗi Adafruit IO
**Triệu chứng:** `ThrottlingError: Exceeded 30 requests in 60 seconds`

**Giải pháp:**
1. Tăng delay giữa các lần gửi (5-10 giây)
2. Free plan: tối đa 30 data/phút
3. Nâng cấp lên Adafruit IO Plus nếu cần

### Database locked
**Triệu chứng:** `sqlite3.OperationalError: database is locked`

**Giải pháp:**
1. Đóng tất cả tiến trình đang dùng DB
2. Khởi động lại `iot_gateway.py` và `backend_api.py`

### Web Dashboard không hiển thị
**Triệu chứng:** `http://localhost:5000` không load

**Giải pháp:**
1. Kiểm tra Flask đã chạy: `python backend_api.py`
2. Xem log terminal có lỗi gì
3. Kiểm tra port 5000 bị chiếm bởi app khác:
```powershell
netstat -ano | findstr :5000
```

---

## Tham khảo thêm

- **Yolobit Docs:** https://docs.ohstem.vn/yolobit
- **Adafruit IO API:** https://io.adafruit.com/api/docs
- **SQLite Tutorial:** https://www.sqlitetutorial.net
- **Flask Quickstart:** https://flask.palletsprojects.com/quickstart

---

**Phiên bản:** 2.0  
**Cập nhật:** 2024  
**Tác giả:** QofTheGame
