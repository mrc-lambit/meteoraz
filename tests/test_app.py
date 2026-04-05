"""
Test suite for the Meteoraz weather application.

Tests cover:
- /weather endpoint (POST): geocoding + weather data retrieval
- /suggestions endpoint (GET): city autocomplete suggestions
- Edge cases: missing input, API failures, empty results
"""

import pytest
from unittest.mock import patch, MagicMock
from app import app


@pytest.fixture
def client():
    """Create a Flask test client."""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


# ---------------------------------------------------------------------------
# Helpers: reusable mock response factories
# ---------------------------------------------------------------------------

def _mock_response(json_data, status_code=200, raise_for_status=None):
    """Build a mock requests.Response."""
    mock = MagicMock()
    mock.json.return_value = json_data
    mock.status_code = status_code
    if raise_for_status:
        mock.raise_for_status.side_effect = raise_for_status
    else:
        mock.raise_for_status.return_value = None
    return mock


NOMINATIM_RESULT = [
    {
        'display_name': 'Roma, Lazio, Italia',
        'lat': '41.8933203',
        'lon': '12.4829321',
    }
]

WEATHER_RESULT = {
    'current_weather': {
        'temperature': 22.5,
        'windspeed': 10.3,
        'winddirection': 180,
    },
    'hourly': {
        'time': [f'2026-04-05T{h:02d}:00' for h in range(24)],
        'temperature_2m': [20 + i * 0.5 for i in range(24)],
        'relative_humidity_2m': [50 + i for i in range(24)],
        'dewpoint_2m': [10 + i * 0.3 for i in range(24)],
        'precipitation_probability': [i * 2 for i in range(24)],
        'wind_speed_10m': [5 + i * 0.2 for i in range(24)],
        'wind_direction_10m': [180 for _ in range(24)],
        'precipitation': [0.0 for _ in range(24)],
        'rain': [0.0 for _ in range(24)],
        'soil_temperature_0cm': [15 for _ in range(24)],
        'soil_temperature_6cm': [14 for _ in range(24)],
        'soil_moisture_0_1cm': [0.3 for _ in range(24)],
        'soil_moisture_1_3cm': [0.28 for _ in range(24)],
        'soil_moisture_3_9cm': [0.25 for _ in range(24)],
    },
}


# ===================================================================
# /weather endpoint tests
# ===================================================================

class TestWeatherEndpoint:
    """Tests for POST /weather."""

    @patch('app.requests.get')
    def test_valid_city_returns_weather_data(self, mock_get, client):
        """Happy path: valid city -> geocode -> weather data returned."""
        mock_get.side_effect = [
            _mock_response(NOMINATIM_RESULT),   # geocoding call
            _mock_response(WEATHER_RESULT),      # weather call
        ]

        resp = client.post('/weather', json={'city': 'Roma'})

        assert resp.status_code == 200
        data = resp.get_json()
        assert 'current_weather' in data
        assert 'hourly' in data
        assert data['current_weather']['temperature'] == 22.5

    @patch('app.requests.get')
    def test_missing_city_returns_400(self, mock_get, client):
        """POST without city key should return 400."""
        resp = client.post('/weather', json={})
        assert resp.status_code == 400
        assert resp.get_json()['error'] == 'Città richiesta'

    def test_no_json_body_returns_400(self, client):
        """POST with no JSON body at all should return 400."""
        resp = client.post('/weather', content_type='application/json', data='null')
        assert resp.status_code == 400

    @patch('app.requests.get')
    def test_empty_city_string_returns_400(self, mock_get, client):
        """POST with empty string city should return 400."""
        resp = client.post('/weather', json={'city': ''})
        assert resp.status_code == 400

    @patch('app.requests.get')
    def test_city_not_found_returns_404(self, mock_get, client):
        """Geocoding returns empty array -> 404."""
        mock_get.return_value = _mock_response([])

        resp = client.post('/weather', json={'city': 'Xyzzyville123'})

        assert resp.status_code == 404
        assert resp.get_json()['error'] == 'Città non trovata'

    @patch('app.requests.get')
    def test_geocoding_api_failure_returns_500(self, mock_get, client):
        """Network error during geocoding -> 500."""
        import requests as real_requests
        mock_get.side_effect = real_requests.exceptions.ConnectionError('Network error')

        resp = client.post('/weather', json={'city': 'Roma'})

        assert resp.status_code == 500
        assert resp.get_json()['error'] == 'Errore nel recupero dati'

    @patch('app.requests.get')
    def test_geocoding_http_error_returns_500(self, mock_get, client):
        """Geocoding API returns HTTP 500 -> raise_for_status triggers 500."""
        import requests as real_requests
        mock_get.return_value = _mock_response(
            {},
            status_code=500,
            raise_for_status=real_requests.exceptions.HTTPError('Server Error'),
        )

        resp = client.post('/weather', json={'city': 'Roma'})

        assert resp.status_code == 500

    @patch('app.requests.get')
    def test_weather_api_failure_returns_500(self, mock_get, client):
        """Geocoding succeeds but weather API fails -> 500."""
        import requests as real_requests
        mock_get.side_effect = [
            _mock_response(NOMINATIM_RESULT),
            real_requests.exceptions.ConnectionError('Weather API down'),
        ]

        resp = client.post('/weather', json={'city': 'Roma'})

        assert resp.status_code == 500

    @patch('app.requests.get')
    def test_weather_api_http_error_returns_500(self, mock_get, client):
        """Geocoding OK, weather API returns HTTP error -> 500."""
        import requests as real_requests
        mock_get.side_effect = [
            _mock_response(NOMINATIM_RESULT),
            _mock_response(
                {},
                status_code=502,
                raise_for_status=real_requests.exceptions.HTTPError('Bad Gateway'),
            ),
        ]

        resp = client.post('/weather', json={'city': 'Roma'})

        assert resp.status_code == 500

    @patch('app.requests.get')
    def test_easter_egg_city_1_uses_hardcoded_coords(self, mock_get, client):
        """When city=='1', hardcoded Cagliari coords are used."""
        mock_get.side_effect = [
            _mock_response(NOMINATIM_RESULT),   # geocoding still called
            _mock_response(WEATHER_RESULT),      # weather call
        ]

        resp = client.post('/weather', json={'city': '1'})

        assert resp.status_code == 200
        # Verify the weather API was called with hardcoded coords
        weather_call = mock_get.call_args_list[1]
        params = weather_call.kwargs.get('params') or weather_call[1].get('params', {})
        assert float(params['latitude']) == pytest.approx(39.303333, abs=0.01)
        assert float(params['longitude']) == pytest.approx(9.127806, abs=0.01)

    @patch('app.requests.get')
    def test_geocoding_called_with_correct_params(self, mock_get, client):
        """Verify geocoding request uses correct URL and params."""
        mock_get.side_effect = [
            _mock_response(NOMINATIM_RESULT),
            _mock_response(WEATHER_RESULT),
        ]

        client.post('/weather', json={'city': 'Milano'})

        geo_call = mock_get.call_args_list[0]
        assert 'nominatim.openstreetmap.org' in geo_call.args[0]
        params = geo_call.kwargs.get('params') or geo_call[1].get('params', {})
        assert params['q'] == 'Milano'
        assert params['format'] == 'json'
        assert params['limit'] == 1

    @patch('app.requests.get')
    def test_weather_api_called_with_correct_params(self, mock_get, client):
        """Verify weather API request includes expected parameters."""
        mock_get.side_effect = [
            _mock_response(NOMINATIM_RESULT),
            _mock_response(WEATHER_RESULT),
        ]

        client.post('/weather', json={'city': 'Roma'})

        weather_call = mock_get.call_args_list[1]
        assert 'api.open-meteo.com' in weather_call.args[0]
        params = weather_call.kwargs.get('params') or weather_call[1].get('params', {})
        assert params['current_weather'] is True
        assert 'temperature_2m' in params['hourly']


# ===================================================================
# /suggestions endpoint tests
# ===================================================================

class TestSuggestionsEndpoint:
    """Tests for GET /suggestions."""

    @patch('app.requests.get')
    def test_valid_query_returns_suggestions(self, mock_get, client):
        """Query with >= 2 chars returns geocoding suggestions."""
        mock_get.return_value = _mock_response(NOMINATIM_RESULT)

        resp = client.get('/suggestions?q=Roma')

        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data) == 1
        assert data[0]['name'] == 'Roma, Lazio, Italia'
        assert data[0]['lat'] == pytest.approx(41.8933203)
        assert data[0]['lon'] == pytest.approx(12.4829321)

    @patch('app.requests.get')
    def test_empty_query_returns_empty_list(self, mock_get, client):
        """Empty query should return [] without calling the API."""
        resp = client.get('/suggestions?q=')

        assert resp.status_code == 200
        assert resp.get_json() == []
        mock_get.assert_not_called()

    @patch('app.requests.get')
    def test_short_query_returns_empty_list(self, mock_get, client):
        """Single-character query should return [] without calling the API."""
        resp = client.get('/suggestions?q=R')

        assert resp.status_code == 200
        assert resp.get_json() == []
        mock_get.assert_not_called()

    @patch('app.requests.get')
    def test_no_q_param_returns_empty_list(self, mock_get, client):
        """Missing q parameter should return []."""
        resp = client.get('/suggestions')

        assert resp.status_code == 200
        assert resp.get_json() == []
        mock_get.assert_not_called()

    @patch('app.requests.get')
    def test_whitespace_only_query_returns_empty_list(self, mock_get, client):
        """Whitespace-only query should be treated as empty."""
        resp = client.get('/suggestions?q=   ')

        assert resp.status_code == 200
        assert resp.get_json() == []
        mock_get.assert_not_called()

    @patch('app.requests.get')
    def test_api_returns_no_results(self, mock_get, client):
        """Geocoding API returns empty array -> empty suggestions."""
        mock_get.return_value = _mock_response([])

        resp = client.get('/suggestions?q=Xyzzyville')

        assert resp.status_code == 200
        assert resp.get_json() == []

    @patch('app.requests.get')
    def test_api_failure_returns_empty_list(self, mock_get, client):
        """Network error during suggestions -> graceful empty list."""
        import requests as real_requests
        mock_get.side_effect = real_requests.exceptions.ConnectionError('Timeout')

        resp = client.get('/suggestions?q=Roma')

        assert resp.status_code == 200
        assert resp.get_json() == []

    @patch('app.requests.get')
    def test_multiple_suggestions_returned(self, mock_get, client):
        """Multiple geocoding results are all returned."""
        multi_results = [
            {'display_name': 'Roma, Lazio, Italia', 'lat': '41.89', 'lon': '12.48'},
            {'display_name': 'Rome, Georgia, USA', 'lat': '34.25', 'lon': '-85.16'},
        ]
        mock_get.return_value = _mock_response(multi_results)

        resp = client.get('/suggestions?q=Roma')

        data = resp.get_json()
        assert len(data) == 2
        assert data[1]['name'] == 'Rome, Georgia, USA'

    @patch('app.requests.get')
    def test_suggestions_called_with_limit_10(self, mock_get, client):
        """Verify suggestions API is called with limit=10."""
        mock_get.return_value = _mock_response([])

        client.get('/suggestions?q=Roma')

        call_kwargs = mock_get.call_args
        params = call_kwargs.kwargs.get('params') or call_kwargs[1].get('params', {})
        assert params['limit'] == 10


# ===================================================================
# Index / static route tests
# ===================================================================

class TestIndexRoute:
    """Tests for GET /."""

    def test_index_returns_html(self, client):
        """Root route should serve index.html."""
        resp = client.get('/')
        assert resp.status_code == 200
        assert b'html' in resp.data.lower()
