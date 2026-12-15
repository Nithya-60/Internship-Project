// static/js/digital_twin.js
// Digital Twin Simulation - Frontend Logic

'use strict';

// ============================================================
// DOM References
// ============================================================

const simulationForm = document.getElementById('simulationForm');
const simulateBtn = document.getElementById('simulateBtn');
const simRevenue = document.getElementById('simRevenue');
const simProfit = document.getElementById('simProfit');
const simTurnover = document.getElementById('simTurnover');
const simDelay = document.getElementById('simDelay');
const recommendationList = document.getElementById('recommendationList');

// Range slider display elements
const demandDisplay = document.getElementById('demandDisplay');
const fuelDisplay = document.getElementById('fuelDisplay');
const warehouseDisplay = document.getElementById('warehouseDisplay');
const supplierDisplay = document.getElementById('supplierDisplay');
const vehicleDisplay = document.getElementById('vehicleDisplay');

// ============================================================
// Utility Functions
// ============================================================

/**
 * Format a number as currency (USD)
 */
function formatCurrency(val) {
    if (val === undefined || val === null) return '$0';
    return '$' + Number(val).toLocaleString('en-US', { 
        maximumFractionDigits: 0,
        minimumFractionDigits: 0
    });
}

/**
 * Format a number with one decimal place
 */
function formatOneDecimal(val) {
    if (val === undefined || val === null) return '0.0';
    return Number(val).toFixed(1);
}

// ============================================================
// Range Slider Display Updates
// ============================================================

function setupRangeSliders() {
    const sliders = [
        { id: 'demandMultiplier', display: demandDisplay },
        { id: 'fuelMultiplier', display: fuelDisplay },
        { id: 'warehouseMultiplier', display: warehouseDisplay },
        { id: 'supplierMultiplier', display: supplierDisplay },
        { id: 'vehicleAvailability', display: vehicleDisplay }
    ];
    
    sliders.forEach(({ id, display }) => {
        const slider = document.getElementById(id);
        if (slider && display) {
            slider.addEventListener('input', function() {
                display.textContent = parseFloat(this.value).toFixed(2);
            });
        }
    });
}

// ============================================================
// Simulation API Call
// ============================================================

async function runSimulation(payload) {
    const response = await fetch('/api/digital_twin', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
    });
    
    if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.message || 'Simulation failed');
    }
    
    return await response.json();
}

// ============================================================
// Render Results
// ============================================================

function renderResults(result) {
    // Update KPIs
    if (simRevenue) simRevenue.textContent = formatCurrency(result.revenue);
    if (simProfit) simProfit.textContent = formatCurrency(result.profit);
    if (simTurnover) simTurnover.textContent = formatOneDecimal(result.inventory_turnover);
    if (simDelay) simDelay.textContent = formatOneDecimal(result.delay_percentage) + '%';
    
    // Render recommendations
    renderRecommendations(result.recommendations || []);
}

function renderRecommendations(recommendations) {
    if (!recommendationList) return;
    
    if (!recommendations || recommendations.length === 0) {
        recommendationList.innerHTML = '<li><i class="fas fa-info-circle"></i> No specific recommendations.</li>';
        return;
    }
    
    let html = '';
    recommendations.forEach(rec => {
        html += `<li><i class="fas fa-arrow-right"></i> ${rec}</li>`;
    });
    recommendationList.innerHTML = html;
}

// ============================================================
// Form Submission Handler
// ============================================================

async function handleSimulationSubmit(event) {
    event.preventDefault();
    
    // Disable button and show spinner
    simulateBtn.disabled = true;
    simulateBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i> Simulating...';
    
    // Gather form data
    const payload = {
        demand_multiplier: parseFloat(document.getElementById('demandMultiplier').value) || 1.0,
        fuel_price_multiplier: parseFloat(document.getElementById('fuelMultiplier').value) || 1.0,
        traffic_level: document.getElementById('trafficLevel').value,
        weather: document.getElementById('weatherCondition').value,
        warehouse_load_multiplier: parseFloat(document.getElementById('warehouseMultiplier').value) || 1.0,
        supplier_delay_multiplier: parseFloat(document.getElementById('supplierMultiplier').value) || 1.0,
        vehicle_availability: parseFloat(document.getElementById('vehicleAvailability').value) || 1.0
    };
    
    try {
        const result = await runSimulation(payload);
        renderResults(result);
    } catch (error) {
        console.error('Simulation error:', error);
        alert('Error: ' + error.message);
        // Show error state in results
        if (simRevenue) simRevenue.textContent = 'Error';
        if (simProfit) simProfit.textContent = 'Error';
        if (simTurnover) simTurnover.textContent = '—';
        if (simDelay) simDelay.textContent = '—';
        if (recommendationList) {
            recommendationList.innerHTML = '<li><i class="fas fa-exclamation-triangle" style="color:#f87171;"></i> Failed to run simulation. Please try again.</li>';
        }
    } finally {
        // Re-enable button
        simulateBtn.disabled = false;
        simulateBtn.innerHTML = '<i class="fas fa-play me-2"></i> Run Simulation';
    }
}

// ============================================================
// Initialize
// ============================================================

document.addEventListener('DOMContentLoaded', function() {
    // Set up range slider displays
    setupRangeSliders();
    
    // Set up form submit
    if (simulationForm) {
        simulationForm.addEventListener('submit', handleSimulationSubmit);
    }
    
    // Auto-run on load with default values
    setTimeout(() => {
        if (simulationForm) {
            simulationForm.dispatchEvent(new Event('submit'));
        }
    }, 500);
    
    console.log('Digital Twin page initialized.');
});