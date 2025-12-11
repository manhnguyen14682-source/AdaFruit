# 🌿 Smart Irrigation System

Hệ thống tưới nước thông minh sử dụng Yolobit, AI fuzzy logic, và IoT cloud.

## 🚀 Quick Start

### 1. Requirements
- Python 3.8+
- Yolobit với DHT20 + Soil Sensor + Relay
- Adafruit IO account (miễn phí)

### 2. Installation

```powershell
pip install -r requirements.txt
```

### 3. Configuration
Vào Ada fruit, tạo 4 feed với tên gọi lần lượt là
-Temperature
-Humidity
-Pump Status
-AI Decision

Chỉnh sửa file .env
# Lấy từ https://io.adafruit.com (click 🔑 icon)
AIO_USERNAME=your_adafruit_io_username
AIO_KEY=your_adafruit_io_active_key

# Xác định COM port của Yolobit
SERIAL_PORT=COM3
```

#### Cách lấy Adafruit IO Credentials

1. Truy cập https://io.adafruit.com
2. Đăng nhập tài khoản
3. Click biểu tượng 🔑 (góc phải)
4. Copy Username và Active Key
5. Paste vào file `.env`

#### Cách xác định SERIAL_PORT

**PowerShell:**
```powershell
[System.IO.Ports.SerialPort]::GetPortNames()
```

**Hoặc Device Manager:**
- Device Manager → Ports (COM & LPT) → Xem COM của Yolobit
- Thay `COM3` nếu khác


### 4. Run System

**Terminal 1** - IoT Gateway (AI Engine):
```powershell
python iot_gateway.py
```

**Terminal 2** - Backend API:
```powershell
python backend_api.py
```

**Terminal 3** - Open Dashboard:
```
http://localhost:5000
```

### 5. Upload Yolobit

1. Vào https://app.ohstem.vn
2. Copy code từ `yolobit_sensor.py`
3. Upload lên Yolobit

## 📊 Architecture

```
Yolobit → Serial → IoT Gateway (AI) → SQLite + Cloud → Web Dashboard
```

## 📂 Project Structure

```
Ada/
├── yolobit_sensor.py       # MicroPython (Yolobit)
├── iot_gateway.py          # AI + Serial parser
├── database_manager.py     # SQLite wrapper
├── backend_api.py          # Flask REST API
├── templates/
│   └── index.html          # Web dashboard
├── data/
│   └── smart_irrigation.db # SQLite database (auto-created)
├── requirements.txt        # Python dependencies
├── .env                    # Configuration (create manually)
├── README.md               # This file
└── GUIDE.md                # Full documentation
```

## 🔗 URLs

- **Dashboard:** http://localhost:5000
- **API Health:** http://localhost:5000/api/health
- **API Current Data:** http://localhost:5000/api/sensor/current
- **Adafruit IO:** https://io.adafruit.com

## 📖 Documentation

Xem hướng dẫn chi tiết trong **GUIDE.md**:
- Sơ đồ phần cứng
- Cấu hình Adafruit IO
- Cấu trúc database SQLite
- Upload code Yolobit
- Troubleshooting

## 🛠️ Features

- ✅ Real-time sensor monitoring
- ✅ Fuzzy logic AI for irrigation decisions
- ✅ Local SQLite database + Cloud backup
- ✅ REST API for data access
- ✅ Web dashboard with live charts
- ✅ Manual pump control
- ✅ Statistics & history tracking

## 📝 License

MIT License

---
