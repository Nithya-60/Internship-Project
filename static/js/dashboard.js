// static/js/dashboard.js
// Dashboard JavaScript for Supply Chain Digital Twin
// Handles KPI updates, chart rendering, and data fetching.

'use strict';

// ============================================================
// Configuration
// ============================================================

const API_BASE = '/api';
const REFRESH_INTERVAL = 60000; // 60 seconds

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
 * Format a number as percentage
 */
function formatPercent(val) {
    if (val === undefined || val === null) return '0%';
    return (Number(val) * 100).toFixed(1) + '%';
}

/**
 * Format a number with one decimal place
 */
function formatOneDecimal(val) {
    if (val === undefined || val === null) return '0.0';
    return Number(val).toFixed(1);
}

/**
 * Update text content of an element by ID
 */
function updateElement(id, value) {
    const el = document.getElementById(id);
    if (el) el.textContent = value;
}

// ============================================================
// KPI Fetching and Update
// ============================================================

async function fetchKPIs() {
    try {
        const response = await fetch(`${API_BASE}/dashboard/kpis`);
        if (!response.ok) throw new Error('Failed to fetch KPIs');
        const kpis = await response.json();
        
        // Update KPI cards
        updateElement('kpiRevenue', formatCurrency(kpis.total_revenue));
        updateElement('kpiOrders', kpis.total_orders?.toLocaleString() || '0');
        updateElement('kpiProfit', formatCurrency(kpis.total_profit));
        updateElement('kpiDelayed', kpis.delayed_shipments?.toLocaleString() || '0');
        updateElement('kpiAvgDelay', formatOneDecimal(kpis.average_delay_hours));
        updateElement('kpiAccuracy', formatPercent(kpis.forecast_accuracy));
        
        return kpis;
    } catch (error) {
        console.error('Error fetching KPIs:', error);
        return null;
    }
}

// ============================================================
// Shipment Trends Chart
// ============================================================

let trendChartInstance = null;

async function fetchTrendsAndRenderChart() {
    try {
        const response = await fetch(`${API_BASE}/dashboard/trends?days=30`);
        if (!response.ok) throw new Error('Failed to fetch trends');
        const data = await response.json();
        
        const labels = data.map(d => d.date);
        const shipments = data.map(d => d.shipments);
        const delayed = data.map(d => d.delayed);
        
        const ctx = document.getElementById('trendChart');
        if (!ctx) return;
        
        // Destroy existing chart
        if (trendChartInstance) {
            trendChartInstance.destroy();
        }
        
        trendChartInstance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Total Shipments',
                        data: shipments,
                        borderColor: '#4facfe',
                        backgroundColor: 'rgba(79, 172, 254, 0.1)',
                        fill: true,
                        tension: 0.3,
                        pointRadius: 2,
                        borderWidth: 2,
                    },
                    {
                        label: 'Delayed',
                        data: delayed,
                        borderColor: '#f87171',
                        backgroundColor: 'rgba(248, 113, 113, 0.1)',
                        fill: true,
                        tension: 0.3,
                        pointRadius: 2,
                        borderWidth: 2,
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
                    }
                },
                scales: {
                    x: { 
                        ticks: { color: '#94a3b8', maxTicksLimit: 15, font: { size: 10 } }, 
                        grid: { color: '#1e2a3a' } 
                    },
                    y: { 
                        ticks: { color: '#94a3b8', font: { size: 10 } }, 
                        grid: { color: '#1e2a3a' },
                        beginAtZero: true
                    }
                }
            }
        });
    } catch (error) {
        console.error('Error rendering trend chart:', error);
    }
}

// ============================================================
// Inventory Status Chart (Doughnut)
// ============================================================

let inventoryChartInstance = null;

async function fetchInventoryAndRenderChart() {
    try {
        const response = await fetch(`${API_BASE}/dashboard/kpis`);
        if (!response.ok) throw new Error('Failed to fetch inventory status');
        const data = await response.json();
        const status = data.inventory_status || { 'In Stock': 0, 'Low Stock': 0, 'Critical': 0 };
        
        const ctx = document.getElementById('inventoryChart');
        if (!ctx) return;
        
        if (inventoryChartInstance) {
            inventoryChartInstance.destroy();
        }
        
        inventoryChartInstance = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['In Stock', 'Low Stock', 'Critical'],
                datasets: [{
                    data: [status['In Stock'] || 0, status['Low Stock'] || 0, status['Critical'] || 0],
                    backgroundColor: ['#34d399', '#facc15', '#f87171'],
                    borderColor: '#13202e',
                    borderWidth: 2,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: { 
                            color: '#94a3b8', 
                            boxWidth: 12, 
                            padding: 10,
                            font: { size: 11 }
                        }
                    }
                },
                cutout: '65%',
            }
        });
    } catch (error) {
        console.error('Error rendering inventory chart:', error);
    }
}

// ============================================================
// Carrier Performance Table
// ============================================================

async function fetchCarriersAndRenderTable() {
    try {
        const response = await fetch(`${API_BASE}/dashboard/carriers`);
        if (!response.ok) throw new Error('Failed to fetch carrier data');
        const carriers = await response.json();
        
        const tbody = document.getElementById('carrierTableBody');
        if (!tbody) return;
        
        if (!carriers || carriers.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted">No carrier data</td></tr>';
            return;
        }
        
        let html = '';
        carriers.forEach(c => {
            const onTimeRate = c.on_time_rate !== undefined ? (c.on_time_rate * 100).toFixed(0) + '%' : 'N/A';
            const avgDelay = c.avg_delay_hours !== undefined ? c.avg_delay_hours.toFixed(1) : '0.0';
            html += `<tr>
                <td><strong>${c.carrier}</strong></td>
                <td>${c.total_shipments}</td>
                <td>${onTimeRate}</td>
                <td>${avgDelay}</td>
            </tr>`;
        });
        tbody.innerHTML = html;
    } catch (error) {
        console.error('Error fetching carriers:', error);
        const tbody = document.getElementById('carrierTableBody');
        if (tbody) {
            tbody.innerHTML = '<tr><td colspan="4" class="text-center text-danger">Failed to load carrier data</td></tr>';
        }
    }
}

// ============================================================
// Recent Shipments Table
// ============================================================

async function fetchRecentShipments() {
    try {
        const response = await fetch(`${API_BASE}/shipments?limit=5`);
        if (!response.ok) throw new Error('Failed to fetch shipments');
        const shipments = await response.json();
        
        const tbody = document.querySelector('#recentShipmentsPlaceholder')?.closest('tbody');
        if (!tbody) return;
        
        if (!shipments || shipments.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted">No shipments</td></tr>';
            return;
        }
        
        let html = '';
        shipments.forEach(s => {
            const status = s.delay_status === 'Yes' 
                ? '<span class="badge-danger-custom">Delayed</span>' 
                : '<span class="badge-success-custom">On Time</span>';
            html += `<tr>
                <td><strong>${s.shipment_id}</strong></td>
                <td>${s.origin_city}</td>
                <td>${s.destination_city}</td>
                <td>${status}</td>
            </tr>`;
        });
        tbody.innerHTML = html;
    } catch (error) {
        console.error('Error fetching recent shipments:', error);
        const tbody = document.querySelector('#recentShipmentsPlaceholder')?.closest('tbody');
        if (tbody) {
            tbody.innerHTML = '<tr><td colspan="4" class="text-center text-danger">Failed to load shipments</td></tr>';
        }
    }
}

// ============================================================
// Full Dashboard Refresh
// ============================================================

async function refreshDashboard() {
    await Promise.all([
        fetchKPIs(),
        fetchTrendsAndRenderChart(),
        fetchInventoryAndRenderChart(),
        fetchCarriersAndRenderTable(),
        fetchRecentShipments()
    ]);
}

// ============================================================
// Initialization
// ============================================================

document.addEventListener('DOMContentLoaded', function() {
    // Initial load
    refreshDashboard();
    
    // Set up periodic refresh (every 60 seconds)
    setInterval(refreshDashboard, REFRESH_INTERVAL);
    
    console.log('Dashboard initialized. Auto-refresh every ' + (REFRESH_INTERVAL / 1000) + ' seconds.');
});