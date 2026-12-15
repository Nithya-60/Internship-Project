// static/js/forecast.js
// Demand Forecast - Frontend Logic

'use strict';

// ============================================================
// DOM References
// ============================================================

const forecastBtn = document.getElementById('forecastBtn');
const productSelect = document.getElementById('productSelect');
const warehouseSelect = document.getElementById('warehouseSelect');
const daysAheadSelect = document.getElementById('daysAhead');
const forecastChartCanvas = document.getElementById('forecastChart');
const forecastTableBody = document.getElementById('forecastTableBody');

// ============================================================
// State
// ============================================================

let forecastChartInstance = null;

// ============================================================
// Utility Functions
// ============================================================

/**
 * Format a date string (YYYY-MM-DD) to a more readable format
 */
function formatDate(dateStr) {
    const parts = dateStr.split('-');
    if (parts.length === 3) {
        return `${parts[2]}/${parts[1]}/${parts[0]}`;
    }
    return dateStr;
}

// ============================================================
// Chart Rendering
// ============================================================

function renderForecastChart(data) {
    if (!forecastChartCanvas) return;
    
    // Historical data (last 30 points)
    const hist = data.historical_trend || [];
    const histDates = hist.map(d => d.date);
    const histQuantities = hist.map(d => d.quantity);
    
    // Forecast data
    const forecast = data.forecast || [];
    const forecastDates = forecast.map(f => f.date);
    const forecastQuantities = forecast.map(f => f.predicted_quantity);
    const lowerBounds = forecast.map(f => f.confidence_lower);
    const upperBounds = forecast.map(f => f.confidence_upper);
    
    // Combine all dates for labels
    const allLabels = [...histDates, ...forecastDates];
    
    // Destroy existing chart
    if (forecastChartInstance) {
        forecastChartInstance.destroy();
        forecastChartInstance = null;
    }
    
    // Create dataset arrays with null padding
    const histData = [...histQuantities, ...Array(forecast.length).fill(null)];
    const forecastData = [...Array(hist.length).fill(null), ...forecastQuantities];
    const upperData = [...Array(hist.length).fill(null), ...upperBounds];
    const lowerData = [...Array(hist.length).fill(null), ...lowerBounds];
    
    forecastChartInstance = new Chart(forecastChartCanvas, {
        type: 'line',
        data: {
            labels: allLabels,
            datasets: [
                {
                    label: 'Historical Demand',
                    data: histData,
                    borderColor: '#94a3b8',
                    backgroundColor: 'transparent',
                    borderDash: [4, 4],
                    pointRadius: 2,
                    tension: 0.3,
                    borderWidth: 2,
                },
                {
                    label: 'Forecast',
                    data: forecastData,
                    borderColor: '#4facfe',
                    backgroundColor: 'rgba(79, 172, 254, 0.15)',
                    fill: true,
                    tension: 0.3,
                    pointRadius: 3,
                    borderWidth: 2,
                },
                {
                    label: 'Confidence Interval (Upper)',
                    data: upperData,
                    borderColor: 'rgba(79, 172, 254, 0.2)',
                    backgroundColor: 'rgba(79, 172, 254, 0.05)',
                    fill: '+1',
                    tension: 0.3,
                    pointRadius: 0,
                    borderDash: [2, 2],
                    borderWidth: 1,
                },
                {
                    label: 'Confidence Interval (Lower)',
                    data: lowerData,
                    borderColor: 'rgba(79, 172, 254, 0.2)',
                    backgroundColor: 'transparent',
                    fill: false,
                    tension: 0.3,
                    pointRadius: 0,
                    borderDash: [2, 2],
                    borderWidth: 1,
                    hidden: true, // hide from legend
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { 
                        color: '#94a3b8', 
                        boxWidth: 12, 
                        padding: 10,
                        font: { size: 11 }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            let label = context.dataset.label || '';
                            if (context.parsed.y !== null) {
                                label += ': ' + Math.round(context.parsed.y);
                            }
                            return label;
                        }
                    }
                }
            },
            scales: {
                x: {
                    ticks: { 
                        color: '#94a3b8', 
                        maxTicksLimit: 20,
                        font: { size: 10 }
                    },
                    grid: { color: '#1e2a3a' }
                },
                y: {
                    ticks: { 
                        color: '#94a3b8',
                        font: { size: 10 }
                    },
                    grid: { color: '#1e2a3a' },
                    beginAtZero: true
                }
            }
        }
    });
}

// ============================================================
// Forecast Table Rendering
// ============================================================

function renderForecastTable(forecastData) {
    if (!forecastTableBody) return;
    
    if (!forecastData || forecastData.length === 0) {
        forecastTableBody.innerHTML = '<tr><td colspan="3" class="text-center text-muted">No forecast data available</td></tr>';
        return;
    }
    
    let html = '';
    forecastData.forEach(f => {
        html += `<tr>
            <td><strong>${formatDate(f.date)}</strong></td>
            <td><span class="forecast-badge">${f.predicted_quantity}</span></td>
            <td>${f.confidence_lower} – ${f.confidence_upper}</td>
        </tr>`;
    });
    forecastTableBody.innerHTML = html;
}

// ============================================================
// API Call
// ============================================================

async function generateForecast() {
    const productId = parseInt(productSelect.value);
    const warehouseId = parseInt(warehouseSelect.value);
    const daysAhead = parseInt(daysAheadSelect.value);
    
    // Validate inputs
    if (isNaN(productId) || productId < 1) {
        alert('Please select a valid product.');
        return;
    }
    
    // Disable button and show loading
    forecastBtn.disabled = true;
    forecastBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i> Loading...';
    
    try {
        const response = await fetch('/api/forecast', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                product_id: productId,
                warehouse_id: warehouseId,
                days_ahead: daysAhead
            })
        });
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.message || 'Forecast generation failed');
        }
        
        const data = await response.json();
        
        // Render chart
        renderForecastChart(data);
        
        // Render table
        renderForecastTable(data.forecast);
        
    } catch (error) {
        console.error('Forecast error:', error);
        alert('Error generating forecast: ' + error.message);
        // Show error in table
        if (forecastTableBody) {
            forecastTableBody.innerHTML = `<tr><td colspan="3" class="text-center text-danger">Failed to load forecast: ${error.message}</td></tr>`;
        }
    } finally {
        // Re-enable button
        forecastBtn.disabled = false;
        forecastBtn.innerHTML = '<i class="fas fa-chart-bar me-2"></i> Generate Forecast';
    }
}

// ============================================================
// Initialize
// ============================================================

document.addEventListener('DOMContentLoaded', function() {
    // Set up generate button
    if (forecastBtn) {
        forecastBtn.addEventListener('click', generateForecast);
    }
    
    // Also trigger on Enter key in selects (optional)
    [productSelect, warehouseSelect, daysAheadSelect].forEach(el => {
        if (el) {
            el.addEventListener('keydown', function(e) {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    generateForecast();
                }
            });
        }
    });
    
    // Auto-generate on load
    generateForecast();
    
    console.log('Forecast page initialized.');
});