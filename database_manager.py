"""SQLite Database Manager for Smart Irrigation System"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path

class DatabaseManager:
    """SQLite database abstraction layer"""
    
    def __init__(self, db_path='data/smart_irrigation.db'):
        """Initialize database connection"""
        self.db_path = db_path
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.init_database()
    
    def init_database(self):
        """Create tables if not exist"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sensor_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                temperature REAL NOT NULL,
                humidity REAL NOT NULL,
                soil_moisture REAL NOT NULL,
                pump_status INTEGER DEFAULT 0,
                ai_confidence REAL DEFAULT 0.0,
                timestamp TEXT NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT NOT NULL UNIQUE,
                value TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS watering_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                duration INTEGER NOT NULL,
                reason TEXT,
                start_time TEXT NOT NULL,
                end_time TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        print(f" Database initialized: {self.db_path}")
    
    def insert_sensor_data(self, temperature, humidity, soil_moisture, pump_status=0, ai_confidence=0.0):
        """Insert sensor data record"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        timestamp = datetime.now().isoformat()
        
        try:
            cursor.execute('''
                INSERT INTO sensor_data 
                (temperature, humidity, soil_moisture, pump_status, ai_confidence, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (temperature, humidity, soil_moisture, pump_status, ai_confidence, timestamp))
            conn.commit()
            print(f" Data inserted: {timestamp}")
        except sqlite3.IntegrityError:
            pass
        except Exception as e:
            print(f" Insert error: {e}")
        finally:
            conn.close()
    
    def get_latest_data(self):
        """Get most recent sensor data"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT temperature, humidity, soil_moisture, pump_status, ai_confidence, timestamp
                FROM sensor_data ORDER BY timestamp DESC LIMIT 1
            ''')
            row = cursor.fetchone()
            if row:
                return {
                    'temperature': row['temperature'],
                    'humidity': row['humidity'],
                    'soil_moisture': row['soil_moisture'],
                    'pump_status': row['pump_status'],
                    'ai_confidence': row['ai_confidence'],
                    'timestamp': row['timestamp']
                }
            return None
        except Exception as e:
            print(f" Query error: {e}")
            return None
        finally:
            conn.close()
    
    def get_history(self, hours=24, limit=100):
        """Get historical sensor data"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT temperature, humidity, soil_moisture, pump_status, ai_confidence, timestamp
                FROM sensor_data WHERE timestamp >= datetime('now', ? || ' hours')
                ORDER BY timestamp DESC LIMIT ?
            ''', (-hours, limit))
            rows = cursor.fetchall()
            data = [dict(row) for row in rows]
            return list(reversed(data))
        except Exception as e:
            print(f" Query error: {e}")
            return []
        finally:
            conn.close()
    
    def get_statistics(self, hours=24):
        """Get statistical summary"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT AVG(temperature), MAX(temperature), MIN(temperature),
                       AVG(humidity), AVG(soil_moisture),
                       SUM(CASE WHEN pump_status = 1 THEN 1 ELSE 0 END), COUNT(*)
                FROM sensor_data WHERE timestamp >= datetime('now', ? || ' hours')
            ''', (-hours,))
            row = cursor.fetchone()
            
            if row:
                return {
                    'avg_temperature': row[0] or 0,
                    'max_temperature': row[1] or 0,
                    'min_temperature': row[2] or 0,
                    'avg_humidity': row[3] or 0,
                    'avg_soil_moisture': row[4] or 0,
                    'total_watering': row[5] or 0,
                    'total_records': row[6] or 0
                }
            return {}
        except Exception as e:
            print(f" Statistics error: {e}")
            return {}
        finally:
            conn.close()
    
    def get_setting(self, key):
        """Get configuration value by key"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
            row = cursor.fetchone()
            if row:
                try:
                    return json.loads(row['value'])
                except:
                    return row['value']
            return None
        except Exception as e:
            print(f" Get setting error: {e}")
            return None
        finally:
            conn.close()
    
    def set_setting(self, key, value):
        """Save configuration value"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            else:
                value = str(value)
            cursor.execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)', (key, value))
            conn.commit()
            print(f" Setting saved: {key}")
        except Exception as e:
            print(f" Set setting error: {e}")
        finally:
            conn.close()
    
    def get_all_settings(self):
        """Get all configuration values"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute('SELECT key, value FROM settings')
            rows = cursor.fetchall()
            settings = {}
            for row in rows:
                try:
                    settings[row['key']] = json.loads(row['value'])
                except:
                    settings[row['key']] = row['value']
            return settings
        except Exception as e:
            print(f" Get all settings error: {e}")
            return {}
        finally:
            conn.close()
    
    def log_watering(self, duration, reason=None, end_time=None):
        """Record watering event"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            start_time = datetime.now().isoformat()
            cursor.execute('''
                INSERT INTO watering_log (duration, reason, start_time, end_time)
                VALUES (?, ?, ?, ?)
            ''', (duration, reason, start_time, end_time))
            conn.commit()
            print(f" Watering logged: {duration}s - {reason}")
        except Exception as e:
            print(f" Log watering error: {e}")
        finally:
            conn.close()
    
    def get_watering_history(self, days=7):
        """Get watering history"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT duration, reason, start_time, end_time, created_at
                FROM watering_log WHERE created_at >= datetime('now', ? || ' days')
                ORDER BY created_at DESC
            ''', (-days,))
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f" Get watering history error: {e}")
            return []
        finally:
            conn.close()
    
    def cleanup_old_data(self, days=30):
        """Delete data older than specified days"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('DELETE FROM sensor_data WHERE timestamp < datetime(''now'', ? || '' days'')', (-days,))
            deleted = cursor.rowcount
            conn.commit()
            print(f" Cleaned up {deleted} old records")
        except Exception as e:
            print(f" Cleanup error: {e}")
        finally:
            conn.close()
    
    def export_to_csv(self, output_file='data/export.csv'):
        """Export data to CSV file"""
        import csv
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM sensor_data ORDER BY timestamp')
            rows = cursor.fetchall()
            
            Path(output_file).parent.mkdir(parents=True, exist_ok=True)
            with open(output_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['Temperature', 'Humidity', 'Soil Moisture', 'Pump Status', 'AI Confidence', 'Timestamp'])
                writer.writerows(rows)
            print(f" Exported to {output_file}")
            conn.close()
        except Exception as e:
            print(f" Export error: {e}")
    
    def get_db_size(self):
        """Get database file size"""
        try:
            return f"{Path(self.db_path).stat().st_size / 1024:.2f} KB"
        except:
            return "Unknown"
    
    def get_db_info(self):
        """Get database information"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('SELECT COUNT(*) FROM sensor_data')
            record_count = cursor.fetchone()[0]
            cursor.execute('SELECT timestamp FROM sensor_data ORDER BY timestamp DESC LIMIT 1')
            latest = cursor.fetchone()
            
            return {
                'path': self.db_path,
                'size': self.get_db_size(),
                'records': record_count,
                'latest_data': latest[0] if latest else "N/A"
            }
        except Exception as e:
            print(f" Info error: {e}")
            return {}
        finally:
            conn.close()


if __name__ == '__main__':
    db = DatabaseManager()
    print(db.get_db_info())
