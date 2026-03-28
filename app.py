from flask import Flask, request, jsonify, send_from_directory
import requests

app = Flask(__name__, static_folder='public', static_url_path='')

@app.route('/')
def index():
    return send_from_directory('public', 'index.html')

@app.route('/suggestions', methods=['GET'])
def suggestions():
    query = request.args.get('q', '').strip()
    if not query or len(query) < 2:
        return jsonify([])
    
    try:
        # Chiama Nominatim per ottenere suggerimenti
        geocode_url = 'https://nominatim.openstreetmap.org/search'
        geo_resp = requests.get(geocode_url, params={'q': query, 'format': 'json', 'limit': 10}, headers={'User-Agent': 'meteoraz-app'})
        geo_resp.raise_for_status()
        geo_data = geo_resp.json()
        
        # Estrai nome, lat, lon
        suggestions = []
        for item in geo_data:
            suggestions.append({
                'name': item.get('display_name', ''),
                'lat': float(item.get('lat')),
                'lon': float(item.get('lon'))
            })
        return jsonify(suggestions)
    except requests.exceptions.RequestException:
        return jsonify([])

@app.route('/weather', methods=['POST'])
def weather():
    data = request.get_json()
    city = data.get('city') if data else None

    if not city:
        return jsonify({'error': 'Città richiesta'}), 400

    try:
        # Geocoding da Nominatim
        geocode_url = 'https://nominatim.openstreetmap.org/search'
        geo_resp = requests.get(geocode_url, params={'q': city, 'format': 'json', 'limit': 1}, headers={'User-Agent': 'meteoraz-app'})
        geo_resp.raise_for_status()
        geo_data = geo_resp.json()

        if not geo_data:
            return jsonify({'error': 'Città non trovata'}), 404

        if city=='1':
            lat = 39.303333
            lon = 9.127806
        else:
            lat = geo_data[0]['lat']
            lon = geo_data[0]['lon']

        # Chiamata open-meteo
        weather_url = 'https://api.open-meteo.com/v1/forecast'
        params = {
            'latitude': lat,
            'longitude': lon,
            'current_weather': True,
            'hourly': 'temperature_2m,relative_humidity_2m,dewpoint_2m,precipitation_probability,wind_speed_10m,wind_direction_10m,precipitation,rain,soil_temperature_0cm,soil_temperature_6cm,soil_moisture_0_1cm,soil_moisture_1_3cm,soil_moisture_3_9cm'
        }
        weather_resp = requests.get(weather_url, params=params)
        weather_resp.raise_for_status()
        weather_data = weather_resp.json()

        return jsonify(weather_data)

    except requests.exceptions.RequestException:
        return jsonify({'error': 'Errore nel recupero dati'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=3000, debug=True)
