const API_BASE = window.location.origin + "/api/v1";

// 1. Fetch Countries dynamically and populate Select dropdowns and Checkbox Pills
async function fetchCountries() {
    try {
        const res = await fetch(`${API_BASE}/countries`);
        const countries = await res.json();
        
        const predictSel = document.getElementById('predict-country');
        const riskSel = document.getElementById('risk-country');
        const compGroup = document.getElementById('compare-countries');
        
        let optHtml = '';
        let checkHtml = '';
        countries.forEach(c => {
            optHtml += `<option value="${c}">${c}</option>`;
            checkHtml += `
            <input type="checkbox" id="chk-${c.replace(/\s+/g, '')}" value="${c}" name="comp-country">
            <label for="chk-${c.replace(/\s+/g, '')}">${c}</label>
            `;
        });
        
        predictSel.innerHTML = optHtml;
        riskSel.innerHTML = optHtml;
        compGroup.innerHTML = checkHtml;
        
        // Setup smart defaults
        predictSel.value = "Brazil" || countries[0];
        riskSel.value = "Brazil" || countries[0];
        
        const chkBrazil = document.getElementById('chk-Brazil');
        const chkChina = document.getElementById('chk-China');
        if(chkBrazil) chkBrazil.checked = true;
        if(chkChina) chkChina.checked = true;
    } catch (e) {
        console.error("Failed to load country list from API", e);
    }
}

// 2. Fetch Alerts widget
async function fetchAlerts() {
    const container = document.getElementById('alerts-container');
    try {
        const res = await fetch(`${API_BASE}/alerts`);
        const data = await res.json();
        
        if (!data.alerts || data.alerts.length === 0) {
            container.innerHTML = '<p class="text-tertiary">No active alerts at this time.</p>';
            return;
        }
        
        const alertsHtml = data.alerts.map((a, index) => {
            const cls = (a.severity === 'critical' || a.severity === 'high') ? 'alert-critical' : 'alert-high';
            const displayStyle = index >= 6 ? 'display: none;' : '';
            return `
            <div class="alert-item ${cls} hidden-alert-toggle" style="${displayStyle}">
                <div class="alert-meta">${a.date} &mdash; ${a.country} &mdash; ${a.type}</div>
                <div>${a.message}</div>
            </div>
            `;
        }).join('');
        
        let moreBtnHtml = '';
        if (data.alerts.length > 6) {
            moreBtnHtml = `
            <button id="show-more-alerts" class="btn-tertiary" style="width: 100%; margin-top: var(--space-2); padding: 12px 24px;">
                Show ${data.alerts.length - 6} more alerts
            </button>
            `;
        }
        
        container.innerHTML = alertsHtml + moreBtnHtml;
        
        // Attach event listener to "Show more" button if it exists
        const showMoreBtn = document.getElementById('show-more-alerts');
        if (showMoreBtn) {
            showMoreBtn.addEventListener('click', (e) => {
                const hiddenElements = container.querySelectorAll('.hidden-alert-toggle');
                hiddenElements.forEach(el => el.style.display = 'block');
                e.target.style.display = 'none'; // Hide button after clicking
            });
        }
        
    } catch (e) {
        console.error(e);
        container.innerHTML = '<p class="text-tertiary">Could not load alerts. Make sure the API is running.</p>';
    }
}

// 3. Prediction Submission handling
document.getElementById('predict-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button');
    const ogText = btn.innerText;
    btn.innerText = "Computing...";
    const country = document.getElementById('predict-country').value;
    const date = document.getElementById('predict-date').value;
    const resBox = document.getElementById('predict-result');
    resBox.innerHTML = '<div class="loading" style="margin-top:24px">Running inference model...</div>';
    
    try {
        const res = await fetch(`${API_BASE}/predict-price`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({country, target_date: date})
        });
        const data = await res.json();
        
        if(res.ok) {
            let eventsHtml = '';
            if(data.geopolitical_events && data.geopolitical_events.length > 0) {
                eventsHtml = `<div class="result-divider"></div>
                              <div class="result-label">Geopolitical Context</div>
                              <div class="editorial-text" style="font-size: 20px; margin-top: 8px;">Active Events: ${data.geopolitical_events.join(', ')}</div>`;
            }
            resBox.innerHTML = `
                <div class="result-box">
                    <div class="result-label">Predicted Price / Liter</div>
                    <div class="result-stat">$${data.predicted_price_usd.toFixed(3)}</div>
                    <div class="text-tertiary">95% Confidence Interval: $${data.confidence_interval[0].toFixed(3)} – $${data.confidence_interval[1].toFixed(3)}</div>
                    ${eventsHtml}
                </div>
            `;
        } else {
            resBox.innerHTML = `<div class="result-box text-tertiary" style="color:var(--accent-orange)">Error: ${data.detail}</div>`;
        }
    } catch (err) {
        resBox.innerHTML = `<div class="result-box text-tertiary">Failed to fetch output from the API engine.</div>`;
    } finally {
        btn.innerText = ogText;
    }
});

// 4. Risk Profile evaluation submission
document.getElementById('risk-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button');
    const ogText = btn.innerText;
    btn.innerText = "Analyzing...";
    const country = document.getElementById('risk-country').value;
    const resBox = document.getElementById('risk-result');
    resBox.innerHTML = '<div class="loading" style="margin-top:24px">Extracting macro indicators...</div>';
    
    try {
        const res = await fetch(`${API_BASE}/risk-score?country=${country}`);
        
        let trendHtml = '';
        try {
            const trendRes = await fetch(`${API_BASE}/trend-analysis?country=${country}&months=6`);
            if(trendRes.ok) {
                const trendData = await trendRes.json();
                trendHtml = `<div class="result-divider"></div>
                             <div class="result-label">Trend Insight</div>
                             <div class="editorial-text" style="font-size: 20px; margin-top: 8px;">${trendData.economic_insight}</div>`;
            }
        } catch(e) {}
        
        const data = await res.json();
        
        if(res.ok) {
            resBox.innerHTML = `
                <div class="result-box">
                    <div class="result-label">Fuel Instability Score (FIS)</div>
                    <div class="result-stat">${data.fuel_instability_score.toFixed(1)} <span style="font-size: 24px; color: var(--text-black)">/ 100</span></div>
                    <div style="margin-top: 8px;">
                        <span class="badge ${data.stress_level === 'CRISIS' ? 'crisis' : ''}">${data.stress_level}</span>
                    </div>
                    <div style="margin-top: 16px; font-weight: 500;">${data.alert}</div>
                    ${trendHtml}
                </div>
            `;
        } else {
            resBox.innerHTML = `<div class="result-box text-tertiary" style="color:var(--accent-orange)">Error: ${data.detail}</div>`;
        }
    } catch (err) {
        resBox.innerHTML = `<div class="result-box text-tertiary">Failed to analyze risk data.</div>`;
    } finally {
        btn.innerText = ogText;
    }
});

// 5. Compare submission via Selected checkmarks
document.getElementById('compare-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const checkedBoxes = Array.from(document.querySelectorAll('input[name="comp-country"]:checked'));
    if(checkedBoxes.length < 2) {
        alert("Please select at least 2 countries to compare.");
        return;
    }
    const countries = checkedBoxes.map(cb => cb.value).join(',');
    
    const btn = e.target.querySelector('button');
    const ogText = btn.innerText;
    btn.innerText = "Processing...";
    const resBox = document.getElementById('compare-result');
    resBox.innerHTML = '<div class="loading" style="margin-top:24px">Running comparative analysis...</div>';
    
    try {
        // use encodeURIComponent because countries string contains commas
        const res = await fetch(`${API_BASE}/country-compare?countries=${encodeURIComponent(countries)}`);
        const data = await res.json();
        
        if(res.ok) {
            let tableRows = data.comparison.map(c => `
                <tr>
                    <td style="font-weight: 500">${c.country}</td>
                    <td>$${c.avg_price_usd.toFixed(3)}</td>
                    <td>${c.fis_score.toFixed(1)}</td>
                    <td><span class="badge ${c.stress_level === 'CRISIS' ? 'crisis' : ''}">${c.stress_level}</span></td>
                    <td style="text-transform: capitalize;">${c.trend}</td>
                </tr>
            `).join('');
            
            resBox.innerHTML = `
                <div class="result-box" style="padding: 0; overflow: hidden;">
                    <table>
                        <thead style="background: var(--bg-off-white)">
                            <tr>
                                <th>Country</th>
                                <th>Avg Price</th>
                                <th>FIS Score</th>
                                <th>Stress Level</th>
                                <th>Trend</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${tableRows}
                        </tbody>
                    </table>
                    <div style="padding: var(--space-3); background: var(--bg-cream);">
                        <div class="result-label">Comparison Summary</div>
                        <div class="editorial-text" style="font-size: 20px; margin-top: 8px;">
                            <strong>${data.most_stable}</strong> presents the most stable fuel economy, while <strong>${data.most_volatile}</strong> shows the highest volatility in this set.
                        </div>
                    </div>
                </div>
            `;
        } else {
            resBox.innerHTML = `<div class="result-box text-tertiary" style="color:var(--accent-orange)">Error: ${data.detail}</div>`;
        }
    } catch (err) {
        resBox.innerHTML = `<div class="result-box text-tertiary">Comparative analysis failed. Check connection.</div>`;
    } finally {
        btn.innerText = ogText;
    }
});

// Init sequence!
fetchCountries();
fetchAlerts();
