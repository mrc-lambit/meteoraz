const express = require('express');
const fetch = require('node-fetch'); // Assicurati di installarlo
const app = express();
const port = 3000;

app.use(express.static('public'));
app.use(express.json());

app.post('/weather', async (req, res) => {
  const { city } = req.body;
  if (!city) {
    return res.status(400).json({ error: 'Città richiesta' });
  }

  try {
    // Geocoding per ottenere lat/lon
    const geoResponse = await fetch(`https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(city)}&format=json&limit=1`);
    const geoData = await geoResponse.json();
    if (geoData.length === 0) {
      return res.status(404).json({ error: 'Città non trovata' });
    }
    const { lat, lon } = geoData[0];

    // Ottieni dati da open.meteo
    const weatherResponse = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}&current_weather=true&hourly=temperature_2m,relative_humidity_2m,wind_speed_10m`);
    const weatherData = await weatherResponse.json();

    res.json(weatherData);
  } catch (error) {
    res.status(500).json({ error: 'Errore nel recupero dati' });
  }
});

app.listen(port, () => {
  console.log(`App listening at http://localhost:${port}`);
});