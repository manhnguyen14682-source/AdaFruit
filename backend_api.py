"""
Flask REST API Backend for Smart Irrigation System
Provides endpoints for sensor data, pump control, settings, and system statistics.
"""

from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
from datetime import datetime, timedelta
from database_manager import DatabaseManager
from Adafruit_IO import Client
import json


app = Flask(__name__)
CORS(app)

db = DatabaseManager()

ADAFRUIT_IO_USERNAME = 'your_username'
ADAFRUIT_IO_KEY = 'your_key'
aio = Client(ADAFRUIT_IO_USERNAME, ADAFRUIT_IO_KEY)


@app.route('/')
def index():
    """Render the main dashboard page."""
    return render_template('index.html')


@app.route('/api/sensor/current', methods=['GET'])
def get_current_sensor_data():
    """
    Get the most recent sensor readings.
    Returns: JSON with temperature, humidity, soil_moisture, light, timestamp
    """
    try:
        data = db.get_latest_sensor_data()
        
        if data:
            return jsonify({
                'success': True,
                'data': {
                    'temperature': data['temperature'],
                    'humidity': data['humidity'],
                    'soil_moisture': data['soil_moisture'],
                    'light': data['light'],
                    'timestamp': data['timestamp']
                }
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': 'No sensor data available'
            }), 404
    
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/sensor/history', methods=['GET'])
def get_sensor_history():
    """
    Get historical sensor data.
    Query params:
        - hours: number of hours to retrieve (default: 24)
        - limit: max number of records (default: 100)
    """
    try:
        hours = request.args.get('hours', default=24, type=int)
        limit = request.args.get('limit', default=100, type=int)
        
        start_time = datetime.now() - timedelta(hours=hours)
        
        history = db.get_sensor_data_range(
            start_time=start_time.isoformat(),
            limit=limit
        )
        
        return jsonify({
            'success': True,
            'data': history,
            'count': len(history)
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/pump/control', methods=['POST'])
def control_pump():
    """
    Control the irrigation pump.
    Request body:
        {
            "action": "on" | "off",
            "mode": "manual" | "auto" (optional)
        }
    """
    try:
        data = request.get_json()
        
        if not data or 'action' not in data:
            return jsonify({
                'success': False,
                'message': 'Missing action parameter'
            }), 400
        
        action = data['action'].lower()
        
        if action not in ['on', 'off']:
            return jsonify({
                'success': False,
                'message': 'Invalid action. Use "on" or "off"'
            }), 400
        
        pump_value = 1 if action == 'on' else 0
        
        aio.send('pump-status', pump_value)
        
        if 'mode' in data:
            mode = data['mode'].lower()
            if mode in ['manual', 'auto']:
                aio.send('irrigation-mode', mode)
        
        return jsonify({
            'success': True,
            'message': f'Pump turned {action}',
            'pump_status': pump_value
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/settings', methods=['GET', 'POST'])
def manage_settings():
    """
    Get or update system settings.
    GET: Returns current settings
    POST: Updates settings with provided values
    """
    try:
        if request.method == 'GET':
            settings = db.get_settings()
            
            if settings:
                return jsonify({
                    'success': True,
                    'settings': settings
                }), 200
            else:
                return jsonify({
                    'success': True,
                    'settings': {
                        'auto_mode': True,
                        'irrigation_threshold': 30,
                        'update_interval': 60
                    }
                }), 200
        
        elif request.method == 'POST':
            data = request.get_json()
            
            if not data:
                return jsonify({
                    'success': False,
                    'message': 'No settings provided'
                }), 400
            
            db.save_settings(data)
            
            if 'auto_mode' in data:
                mode = 'auto' if data['auto_mode'] else 'manual'
                aio.send('irrigation-mode', mode)
            
            return jsonify({
                'success': True,
                'message': 'Settings updated successfully',
                'settings': data
            }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    """
    Get system statistics and analytics.
    Query params:
        - period: 'day' | 'week' | 'month' (default: 'day')
    """
    try:
        period = request.args.get('period', default='day', type=str)
        
        if period == 'day':
            hours = 24
        elif period == 'week':
            hours = 168
        elif period == 'month':
            hours = 720
        else:
            hours = 24
        
        start_time = datetime.now() - timedelta(hours=hours)
        
        history = db.get_sensor_data_range(
            start_time=start_time.isoformat(),
            limit=1000
        )
        
        if not history:
            return jsonify({
                'success': True,
                'statistics': {
                    'period': period,
                    'data_points': 0,
                    'averages': {},
                    'min_values': {},
                    'max_values': {}
                }
            }), 200
        
        temp_values = [d['temperature'] for d in history]
        humidity_values = [d['humidity'] for d in history]
        soil_values = [d['soil_moisture'] for d in history]
        light_values = [d['light'] for d in history]
        
        statistics = {
            'period': period,
            'data_points': len(history),
            'start_time': history[-1]['timestamp'] if history else None,
            'end_time': history[0]['timestamp'] if history else None,
            'averages': {
                'temperature': sum(temp_values) / len(temp_values),
                'humidity': sum(humidity_values) / len(humidity_values),
                'soil_moisture': sum(soil_values) / len(soil_values),
                'light': sum(light_values) / len(light_values)
            },
            'min_values': {
                'temperature': min(temp_values),
                'humidity': min(humidity_values),
                'soil_moisture': min(soil_values),
                'light': min(light_values)
            },
            'max_values': {
                'temperature': max(temp_values),
                'humidity': max(humidity_values),
                'soil_moisture': max(soil_values),
                'light': max(light_values)
            }
        }
        
        return jsonify({
            'success': True,
            'statistics': statistics
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/health', methods=['GET'])
def health_check():
    """
    System health check endpoint.
    Returns status of database, Adafruit IO, and sensor data freshness.
    """
    try:
        health_status = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'components': {}
        }
        
        try:
            latest_data = db.get_latest_sensor_data()
            
            if latest_data:
                data_age = datetime.now() - datetime.fromisoformat(latest_data['timestamp'])
                
                if data_age.total_seconds() < 300:
                    health_status['components']['database'] = 'healthy'
                    health_status['components']['sensor_data'] = 'fresh'
                else:
                    health_status['components']['database'] = 'healthy'
                    health_status['components']['sensor_data'] = 'stale'
                    health_status['status'] = 'degraded'
            else:
                health_status['components']['database'] = 'healthy'
                health_status['components']['sensor_data'] = 'no_data'
                health_status['status'] = 'degraded'
        
        except Exception as e:
            health_status['components']['database'] = 'unhealthy'
            health_status['status'] = 'unhealthy'
        
        try:
            aio.receive('pump-status')
            health_status['components']['adafruit_io'] = 'healthy'
        except Exception as e:
            health_status['components']['adafruit_io'] = 'unhealthy'
            health_status['status'] = 'degraded'
        
        status_code = 200 if health_status['status'] == 'healthy' else 503
        
        return jsonify(health_status), status_code
    
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'message': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({
        'success': False,
        'message': 'Endpoint not found'
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    return jsonify({
        'success': False,
        'message': 'Internal server error'
    }), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
