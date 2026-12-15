// static/js/suppliers.js
// Supplier Analytics - Frontend Logic

'use strict';

// ============================================================
// DOM References
// ============================================================

const supplierTableBody = document.getElementById('supplierTableBody');
const totalSuppliersEl = document.getElementById('totalSuppliers');
const avgRiskScoreEl = document.getElementById('avgRiskScore');
const highRiskCountEl = document.getElementById('highRiskCount');
const avgLeadTimeEl = document.getElementById('avgLeadTime');

// ============================================================
// Utility Functions
// ============================================================

/**
 * Format a number as percentage
 */
function formatPercent(val) {
    if (val === undefined || val === null) return '0%';
    return (Number(val) * 100).toFixed(0) + '%';
}

/**
 * Get risk badge class based on risk level
 */
function getRiskBadge(riskLevel) {
    const classes = {
        'Low': 'badge-risk-low',
        'Medium': 'badge-risk-medium',
        'High': 'badge-risk-high'
    };
    return classes[riskLevel] || 'badge-risk-medium';
}

/**
 * Get risk bar fill class based on risk score
 */
function getRiskBarClass(riskScore) {
    if (riskScore > 60) return 'fill-high';
    if (riskScore > 30) return 'fill-medium';
    return 'fill-low';
}

// ============================================================
// API Call
// ============================================================

async function fetchSuppliers() {
    try {
        const response = await fetch('/api/suppliers');
        if (!response.ok) throw new Error('Failed to fetch supplier data');
        return await response.json();
    } catch (error) {
        console.error('Error fetching suppliers:', error);
        throw error;
    }
}

// ============================================================
// Render Functions
// ============================================================

/**
 * Render the supplier table
 */
function renderSupplierTable(suppliers) {
    if (!supplierTableBody) return;
    
    if (!suppliers || suppliers.length === 0) {
        supplierTableBody.innerHTML = '<tr><td colspan="7" class="text-center text-muted">No supplier data available</td></tr>';
        return;
    }
    
    let html = '';
    suppliers.forEach(s => {
        const riskBadge = `<span class="${getRiskBadge(s.risk_level)}">${s.risk_level}</span>`;
        const barClass = getRiskBarClass(s.risk_score);
        const onTimeRate = s.on_time_delivery_rate !== undefined ? formatPercent(s.on_time_delivery_rate) : 'N/A';
        
        html += `<tr>
            <td><strong>${s.supplier_name}</strong></td>
            <td>
                <span class="risk-score-bar"><span class="fill ${barClass}" style="width:${s.risk_score}%;"></span></span>
                ${s.risk_score.toFixed(0)}
            </td>
            <td>${riskBadge}</td>
            <td>${s.lead_time_days}</td>
            <td>${s.average_delay_hours.toFixed(1)}</td>
            <td>${onTimeRate}</td>
            <td><div class="rec-box">${s.recommendation}</div></td>
        </tr>`;
    });
    supplierTableBody.innerHTML = html;
}

/**
 * Update KPI summary cards
 */
function updateSupplierKPIs(suppliers) {
    if (!suppliers || suppliers.length === 0) {
        if (totalSuppliersEl) totalSuppliersEl.textContent = '0';
        if (avgRiskScoreEl) avgRiskScoreEl.textContent = '0';
        if (highRiskCountEl) highRiskCountEl.textContent = '0';
        if (avgLeadTimeEl) avgLeadTimeEl.textContent = '0';
        return;
    }
    
    const total = suppliers.length;
    const avgRisk = suppliers.reduce((sum, s) => sum + s.risk_score, 0) / total;
    const highRisk = suppliers.filter(s => s.risk_level === 'High').length;
    const avgLead = suppliers.reduce((sum, s) => sum + s.lead_time_days, 0) / total;
    
    if (totalSuppliersEl) totalSuppliersEl.textContent = total;
    if (avgRiskScoreEl) avgRiskScoreEl.textContent = avgRisk.toFixed(1);
    if (highRiskCountEl) highRiskCountEl.textContent = highRisk;
    if (avgLeadTimeEl) avgLeadTimeEl.textContent = avgLead.toFixed(1);
}

// ============================================================
// Main Load Function
// ============================================================

async function loadSuppliers() {
    try {
        const suppliers = await fetchSuppliers();
        renderSupplierTable(suppliers);
        updateSupplierKPIs(suppliers);
    } catch (error) {
        console.error('Error loading suppliers:', error);
        if (supplierTableBody) {
            supplierTableBody.innerHTML = '<tr><td colspan="7" class="text-center text-danger">Failed to load supplier data</td></tr>';
        }
    }
}

// ============================================================
// Auto-Refresh
// ============================================================

let refreshInterval = null;

function startAutoRefresh(intervalMs = 60000) {
    if (refreshInterval) {
        clearInterval(refreshInterval);
    }
    refreshInterval = setInterval(loadSuppliers, intervalMs);
    console.log(`Suppliers auto-refresh started (${intervalMs / 1000}s interval)`);
}

function stopAutoRefresh() {
    if (refreshInterval) {
        clearInterval(refreshInterval);
        refreshInterval = null;
        console.log('Suppliers auto-refresh stopped');
    }
}

// ============================================================
// Initialize
// ============================================================

document.addEventListener('DOMContentLoaded', function() {
    // Load supplier data
    loadSuppliers();
    
    // Start auto-refresh every 60 seconds
    startAutoRefresh(60000);
    
    // Clean up on page unload
    window.addEventListener('beforeunload', function() {
        stopAutoRefresh();
    });
    
    console.log('Suppliers page initialized.');
});