
from flask import Flask, jsonify, request
import requests
from flask_cors import CORS
import logging

app = Flask(__name__)
CORS(app)  # Enable CORS for all domains

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy", "message": "VBB Proxy Server is running"})

@app.route('/departures', methods=['GET'])
def get_departures():
    try:
        # VBB API URL for Jungfernheide station
        station_id = request.args.get('station_id', '900020201')  # Default to Jungfernheide
        duration = request.args.get('duration', '30')  # Duration in minutes

        url = f"https://v6.vbb.transport.rest/stops/{station_id}/departures"
        params = {
            'duration': duration,
            'results': 10  # Limit results for ESP8266 memory constraints
        }

        logger.info(f"Fetching data from VBB API: {url}")

        # Make HTTPS request to VBB API
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()

        data = response.json()

        # Filter for S41 line specifically if requested
        line_filter = request.args.get('line')
        if line_filter:
            filtered_departures = []
            for departure in data.get('departures', []):
                if departure.get('line', {}).get('name') == line_filter:
                    filtered_departures.append(departure)
            data['departures'] = filtered_departures[:5]  # Limit to 5 results

        logger.info(f"Successfully fetched {len(data.get('departures', []))} departures")
        return jsonify(data)

    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching data from VBB API: {str(e)}")
        return jsonify({
            "error": "Failed to fetch data from VBB API",
            "message": str(e)
        }), 500
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return jsonify({
            "error": "Internal server error",
            "message": str(e)
        }), 500

@app.route('/departures/simple', methods=['GET'])
def get_simple_departures():
    """Simplified endpoint that returns only essential data for ESP8266"""
    try:
        station_id = request.args.get('station_id', '900020201')
        line_filter = request.args.get('line', 'S41')

        url = f"https://v6.vbb.transport.rest/stops/{station_id}/departures"
        params = {'duration': '30', 'results': 5}

        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        # Simplify data structure for ESP8266
        simplified_departures = []
        for dep in data.get('departures', []):
            if dep.get('line', {}).get('name') == line_filter:
                simplified_departures.append({
                    'time': dep.get('when', 'Unknown'),
                    'direction': dep.get('direction', 'Unknown'),
                    'delay': dep.get('delay', 0),
                    'line': dep.get('line', {}).get('name', line_filter)
                })

        return jsonify({
            'departures': simplified_departures[:3],  # Limit to 3 for OLED display
            'station': 'Jungfernheide',
            'updated': data.get('realtimeDataUpdatedAt', 'Unknown')
        })

    except Exception as e:
        logger.error(f"Error in simple departures: {str(e)}")
        return jsonify({
            'departures': [],
            'error': str(e)
        }), 500

if __name__ == '__main__':
    # For Railway/Render deployment
    import os
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
