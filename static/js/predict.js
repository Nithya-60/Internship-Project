// static/js/predict.js
// Prediction page JavaScript for Supply Chain Digital Twin
// Handles form submission, API calls, and result display.

'use strict';

// ============================================================
// Configuration
// ============================================================

const API_BASE = '/api';

// ============================================================
// DOM References
// ============================================================

const form = document.getElementById('predictForm');
const predictBtn = document.getElementById('predictBtn');
const resultPlaceholder = document.getElementById('resultPlaceholder');
const resultContent = document.getElementById('resultContent');
const predictionBadge = document.getElementById('predictionBadge');
const confidenceText = document.getElementById('confidenceText');
const confidenceFill = document.getElementById('confidenceFill');
const featureImportanceList = document.getElementById('featureImportanceList');
const recommendationText = document.getElementById('recommendationText');

// ============================================================
// Utility Functions
// ============================================================

/**
 * Get form values as a payload object
 */
function getFormPayload() {
    return {
        distance_km: parseFloat(document.getElementById('distance').value) || 0,
        weather: document.getElementById('weather').value,
        traffic_level: document.getElementById('traffic').value,
        fuel_price: parseFloat(document.getElementById('fuelPrice').value) || 0,
        driver_experience: parseFloat(document.getElementById('driverExp').value) || 0,
        vehicle_age: parseInt(document.getElementById('vehicleAge').value) || 0,
        package_weight: parseFloat(document.getElementById('packageWeight').value) || 0,
        warehouse_load: document.getElementById('warehouseLoad').value,
        delivery_priority: document.getElementById('deliveryPriority').value
    };
}

/**
 * Validate form inputs
 */
function validateForm(payload) {
    if (payload.distance_km <= 0) {
        alert('Distance must be greater than 0.');
        return false;
    }
    if (payload.fuel_price <= 0) {
        alert('Fuel price must be greater than 0.');
        return false;
    }
    if (payload.driver_experience < 0) {
        alert('Driver experience cannot be negative.');
        return false;
    }
    if (payload.vehicle_age < 0) {
        alert('Vehicle age cannot be negative.');
        return false;
    }
    if (payload.package_weight < 0) {
        alert('Package weight cannot be negative.');
        return false;
    }
    return true;
}

/**
 * Display prediction results
 */
function displayResults(result) {
    // Show result panel
    resultPlaceholder.style.display = 'none';
    resultContent.style.display = 'block';

    // Prediction badge
    if (result.prediction === 'Yes') {
        predictionBadge.className = 'prediction-badge delayed';
        predictionBadge.innerText = '⚠️ Delayed';
    } else {
        predictionBadge.className = 'prediction-badge ontime';
        predictionBadge.innerText = '✅ On Time';
    }

    // Confidence
    const conf = (result.confidence * 100).toFixed(1);
    confidenceText.innerText = conf + '%';
    confidenceFill.style.width = conf + '%';

    // Feature importance
    const importance = result.feature_importance || {};
    const sorted = Object.entries(importance).sort((a, b) => b[1] - a[1]);
    
    featureImportanceList.innerHTML = '';
    if (sorted.length === 0) {
        featureImportanceList.innerHTML = '<div class="text-muted small">No feature importance data available.</div>';
    } else {
        sorted.forEach(([key, val]) => {
            const pct = (val * 100).toFixed(1);
            const div = document.createElement('div');
            div.className = 'feature-item';
            div.innerHTML = `
                <span style="min-width:80px;">${key.replace(/_/g, ' ')}</span>
                <div class="bar-bg"><div class="bar-fill" style="width:${pct}%;"></div></div>
                <span style="min-width:40px; text-align:right;">${pct}%</span>
            `;
            featureImportanceList.appendChild(div);
        });
    }

    // Recommendation
    recommendationText.innerText = result.recommendation || 'No specific recommendation.';
}

/**
 * Handle prediction error
 */
function handleError(message) {
    alert('Error: ' + message);
    console.error(message);
    // Reset button
    predictBtn.disabled = false;
    predictBtn.innerHTML = '<i class="fas fa-brain me-2"></i> Predict Delay';
}

// ============================================================
// Prediction API Call
// ============================================================

async function submitPrediction() {
    const payload = getFormPayload();
    
    if (!validateForm(payload)) {
        return;
    }

    // Show loading state
    predictBtn.disabled = true;
    predictBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i> Predicting...';

    try {
        const response = await fetch(`${API_BASE}/predict`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.message || `HTTP error ${response.status}`);
        }

        const result = await response.json();
        displayResults(result);
    } catch (error) {
        handleError(error.message);
    } finally {
        predictBtn.disabled = false;
        predictBtn.innerHTML = '<i class="fas fa-brain me-2"></i> Predict Delay';
    }
}

// ============================================================
// Event Listeners
// ============================================================

form.addEventListener('submit', function(e) {
    e.preventDefault();
    submitPrediction();
});

// ============================================================
// Auto-submit with demo data (optional)
// ============================================================

// Uncomment the following line to auto-submit on page load with defaults
// document.addEventListener('DOMContentLoaded', function() {
//     // Optionally auto-predict with default values
//     // submitPrediction();
// });

console.log('Predict.js loaded successfully.');