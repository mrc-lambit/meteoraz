// Debounce function per limitare le chiamate API
function debounce(func, wait) {
  let timeout;
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout);
      func(...args);
    };
    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
  };
}

const cityInput = document.getElementById('cityInput');
const suggestionsDropdown = document.getElementById('suggestionsDropdown');

// Funzione per cercare suggerimenti
const fetchSuggestions = debounce(async (query) => {
  if (query.length < 2) {
    suggestionsDropdown.classList.remove('active');
    suggestionsDropdown.innerHTML = '';
    return;
  }

  try {
    const response = await fetch(`/suggestions?q=${encodeURIComponent(query)}`);
    const data = await response.json();

    if (data.length > 0) {
      suggestionsDropdown.innerHTML = data.map((item, index) => `
        <div class="suggestion-item" data-index="${index}" data-name="${item.name}" data-lat="${item.lat}" data-lon="${item.lon}">
          ${item.name}
        </div>
      `).join('');
      suggestionsDropdown.classList.add('active');

      // Aggiungi event listeners ai suggestion items
      document.querySelectorAll('.suggestion-item').forEach(item => {
        item.addEventListener('click', () => {
          const name = item.getAttribute('data-name');
          cityInput.value = name;
          suggestionsDropdown.classList.remove('active');
          suggestionsDropdown.innerHTML = '';
        });
      });
    } else {
      suggestionsDropdown.classList.remove('active');
      suggestionsDropdown.innerHTML = '';
    }
  } catch (error) {
    console.error('Errore nel recupero suggerimenti:', error);
    suggestionsDropdown.classList.remove('active');
  }
}, 300);

// Event listener per l'input della città
cityInput.addEventListener('input', (e) => {
  fetchSuggestions(e.target.value.trim());
});

// Chiudi il dropdown quando clicki fuori
document.addEventListener('click', (e) => {
  if (e.target !== cityInput && e.target !== suggestionsDropdown) {
    suggestionsDropdown.classList.remove('active');
  }
});

document.getElementById('getWeatherBtn').addEventListener('click', async () => {
  const city = cityInput.value.trim();
  if (!city) {
    alert('Inserisci una città');
    return;
  }

  const resultDiv = document.getElementById('weatherResult');
  resultDiv.innerHTML = 'Caricamento...';

  try {
    const response = await fetch('/weather', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ city })
    });

    const data = await response.json();
    if (response.ok) {
      const current = data.current_weather;
      const hourly = data.hourly;
      const times = hourly.time.slice(0, 24);
      const temperatures = hourly.temperature_2m.slice(0, 24);
      const humidities = hourly.relative_humidity_2m.slice(0, 24);
      const dewpoints = hourly.dewpoint_2m.slice(0, 24);
      const precipProbs = hourly.precipitation_probability.slice(0, 24);
      const windSpeeds = hourly.wind_speed_10m.slice(0, 24);
      const windDirs = hourly.wind_direction_10m.slice(0, 24);
      const precipitations = hourly.precipitation.slice(0, 24);
      const rains = hourly.rain.slice(0, 24);
      const soilTemp0 = hourly.soil_temperature_0cm.slice(0, 24);
      const soilTemp6 = hourly.soil_temperature_6cm.slice(0, 24);
      const soilMoist01 = hourly.soil_moisture_0_1cm.slice(0, 24);
      const soilMoist13 = hourly.soil_moisture_1_3cm.slice(0, 24);
      const soilMoist39 = hourly.soil_moisture_3_9cm.slice(0, 24);

      let tableHTML = `
        <h2>Meteo attuale per ${city}</h2>
        <p>Temperatura: ${current.temperature}°C, Vento: ${current.windspeed} km/h, Direzione: ${current.winddirection}°</p>
        <h3>Previsioni orarie (prossime 24 ore)</h3>
        <table border="1" style="width:100%; border-collapse:collapse;">
          <thead>
            <tr>
              <th>Ora</th>
              <th>Temperatura (°C)</th>
              <th>Umidità (%)</th>
              <th>Punto di rugiada (°C)</th>
              <th>Prob. Precipitazioni (%)</th>
              <th>Vento (km/h)</th>
              <th>Direzione (°)</th>
              <th>Precipitation (mm)</th>
              <th>Rain (mm)</th>
              <th>Soil Temp 0cm (°C)</th>
              <th>Soil Temp 6cm (°C)</th>
              <th>Soil Moisture 0-1cm (m³/m³)</th>
              <th>Soil Moisture 1-3cm (m³/m³)</th>
              <th>Soil Moisture 3-9cm (m³/m³)</th>
            </tr>
          </thead>
          <tbody>
      `;

      for (let i = 0; i < 24; i++) {
        const hour = new Date(times[i]).getHours();
        tableHTML += `
          <tr>
            <td>${hour}:00</td>
            <td>${temperatures[i]}</td>
            <td>${humidities[i]}</td>
            <td>${dewpoints[i]}</td>
            <td>${precipProbs[i]}</td>
            <td>${windSpeeds[i]}</td>
            <td>${windDirs[i]}</td>
            <td>${precipitations[i]}</td>
            <td>${rains[i]}</td>
            <td>${soilTemp0[i]}</td>
            <td>${soilTemp6[i]}</td>
            <td>${soilMoist01[i]}</td>
            <td>${soilMoist13[i]}</td>
            <td>${soilMoist39[i]}</td>
          </tr>
        `;
      }

      tableHTML += `
          </tbody>
        </table>
      `;

      resultDiv.innerHTML = tableHTML;
    } else {
      resultDiv.innerHTML = `<p>Errore: ${data.error}</p>`;
    }
  } catch (error) {
    resultDiv.innerHTML = '<p>Errore di connessione</p>';
  }
});