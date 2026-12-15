// static/js/inventory.js
// Inventory Management - Frontend Logic

'use strict';

// ============================================================
// DOM References
// ============================================================

const inventoryTableBody = document.getElementById('inventoryTableBody');
const alertsTableBody = document.getElementById('alertsTableBody');
const totalItemsEl = document.getElementById('totalItems');
const totalValueEl = document.getElementById('totalValue');
const alertCountEl = document.getElementById('alertCount');

// ============================================================
// Utility Functions
// ============================================================

/**
 * Format a number as currency (USD)
 */
function formatCurrency(val) {
    if (val === undefined || val === null) return '$0';
    return '$' + Number(val).toLocaleString('en-US', { 
        maximumFractionDigits: 2,
        minimumFractionDigits: 2
    });
}

/**
 * Get stock status badge based on quantity vs thresholds
 */
function getStockStatus(quantity, reorderPoint, safetyStock) {
    if (quantity <= safetyStock) {
        return '<span class="badge-danger-custom">Critical</span>';
    } else if (quantity <= reorderPoint) {
        return '<span class="badge-warning-custom">Low</span>';
    } else {
        return '<span class="badge-success-custom">OK</span>';
    }
}

/**
 * Get urgency class for alerts
 */
function getUrgencyClass(urgency) {
    if (urgency === 'Critical') return 'badge-danger-custom';
    return 'badge-warning-custom';
}

// ============================================================
// API Calls
// ============================================================

/**
 * Fetch inventory data from the API
 */
async function fetchInventory() {
    try {
        const response = await fetch('/api/inventory');
        if (!response.ok) throw new Error('Failed to fetch inventory');
        return await response.json();
    } catch (error) {
        console.error('Error fetching inventory:', error);
        throw error;
    }
}

/**
 * Update inventory quantity for a product
 */
async function updateInventoryQuantity(productId, warehouseId, quantity) {
    try {
        const response = await fetch(`/api/inventory/${productId}?warehouse_id=${warehouseId}&quantity=${quantity}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.message || 'Failed to update inventory');
        }
        return await response.json();
    } catch (error) {
        console.error('Error updating inventory:', error);
        throw error;
    }
}

/**
 * Fetch reorder recommendations
 */
async function fetchReorderRecommendations() {
    try {
        const response = await fetch('/api/inventory/reorder');
        if (!response.ok) throw new Error('Failed to fetch reorder recommendations');
        return await response.json();
    } catch (error) {
        console.error('Error fetching reorder recommendations:', error);
        return [];
    }
}

// ============================================================
// Render Functions
// ============================================================

/**
 * Render the inventory table
 */
function renderInventoryTable(items) {
    if (!inventoryTableBody) return;
    
    if (!items || items.length === 0) {
        inventoryTableBody.innerHTML = '<tr><td colspan="8" class="text-center text-muted">No inventory data available</td></tr>';
        return;
    }
    
    let html = '';
    items.forEach(item => {
        const statusBadge = getStockStatus(item.quantity, item.reorder_point, item.safety_stock);
        html += `<tr>
            <td><strong>${item.product_name}</strong></td>
            <td>${item.sku}</td>
            <td>${item.warehouse_name}</td>
            <td>${item.quantity}</td>
            <td>${item.safety_stock}</td>
            <td>${item.reorder_point}</td>
            <td>${statusBadge}</td>
            <td>
                <button class="btn-edit" data-product-id="${item.product_id}" data-warehouse-id="${item.warehouse_id}" data-current-qty="${item.quantity}" title="Edit Quantity">
                    <i class="fas fa-edit"></i>
                </button>
            </td>
        </tr>`;
    });
    inventoryTableBody.innerHTML = html;
    
    // Attach event listeners to edit buttons
    document.querySelectorAll('.btn-edit').forEach(btn => {
        btn.addEventListener('click', function() {
            const productId = parseInt(this.dataset.productId);
            const warehouseId = parseInt(this.dataset.warehouseId);
            const currentQty = parseInt(this.dataset.currentQty);
            handleEditInventory(productId, warehouseId, currentQty);
        });
    });
}

/**
 * Render low stock alerts
 */
function renderAlerts(alerts) {
    if (!alertsTableBody) return;
    
    if (!alerts || alerts.length === 0) {
        alertsTableBody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">No low stock alerts</td></tr>';
        return;
    }
    
    let html = '';
    alerts.forEach(alert => {
        const urgencyClass = getUrgencyClass(alert.urgency);
        html += `<tr>
            <td><strong>${alert.product_name}</strong></td>
            <td>${alert.sku}</td>
            <td>${alert.current_stock}</td>
            <td>${alert.reorder_point}</td>
            <td><span class="${urgencyClass}">${alert.urgency}</span></td>
        </tr>`;
    });
    alertsTableBody.innerHTML = html;
}

/**
 * Update KPI summary cards
 */
function updateKPIs(items, alerts) {
    if (totalItemsEl) {
        totalItemsEl.textContent = items ? items.length : 0;
    }
    
    if (totalValueEl) {
        const totalValue = items ? items.reduce((sum, item) => sum + (item.stock_value || 0), 0) : 0;
        totalValueEl.textContent = formatCurrency(totalValue);
    }
    
    if (alertCountEl) {
        alertCountEl.textContent = alerts ? alerts.length : 0;
    }
}

// ============================================================
// Edit Inventory Handler
// ============================================================

async function handleEditInventory(productId, warehouseId, currentQty) {
    const newQty = prompt(`Enter new quantity for product ID ${productId}:`, currentQty);
    if (newQty === null) return; // User cancelled
    
    const parsedQty = parseInt(newQty);
    if (isNaN(parsedQty) || parsedQty < 0) {
        alert('Please enter a valid non-negative number.');
        return;
    }
    
    try {
        await updateInventoryQuantity(productId, warehouseId, parsedQty);
        alert('Inventory updated successfully!');
        // Refresh the inventory data
        await loadInventory();
    } catch (error) {
        alert('Failed to update inventory: ' + error.message);
    }
}

// ============================================================
// Main Load Function
// ============================================================

async function loadInventory() {
    try {
        // Fetch both inventory and alerts in parallel
        const [inventoryData, reorderData] = await Promise.all([
            fetchInventory(),
            fetchReorderRecommendations()
        ]);
        
        // Extract items and alerts from inventory data
        const items = inventoryData.items || [];
        const alerts = inventoryData.low_stock_alerts || [];
        
        // Update KPIs
        updateKPIs(items, alerts);
        
        // Render tables
        renderInventoryTable(items);
        renderAlerts(alerts);
        
        // Also show reorder recommendations if available (optional)
        if (reorderData && reorderData.length > 0) {
            console.log('Reorder recommendations:', reorderData);
            // Could add a separate section for reorder recommendations if needed
        }
        
    } catch (error) {
        console.error('Error loading inventory:', error);
        if (inventoryTableBody) {
            inventoryTableBody.innerHTML = '<tr><td colspan="8" class="text-center text-danger">Failed to load inventory data</td></tr>';
        }
        if (alertsTableBody) {
            alertsTableBody.innerHTML = '<tr><td colspan="5" class="text-center text-danger">Failed to load alerts</td></tr>';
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
    refreshInterval = setInterval(loadInventory, intervalMs);
    console.log(`Inventory auto-refresh started (${intervalMs / 1000}s interval)`);
}

function stopAutoRefresh() {
    if (refreshInterval) {
        clearInterval(refreshInterval);
        refreshInterval = null;
        console.log('Inventory auto-refresh stopped');
    }
}

// ============================================================
// Initialize
// ============================================================

document.addEventListener('DOMContentLoaded', function() {
    // Load inventory data
    loadInventory();
    
    // Start auto-refresh every 60 seconds
    startAutoRefresh(60000);
    
    // Clean up on page unload
    window.addEventListener('beforeunload', function() {
        stopAutoRefresh();
    });
    
    console.log('Inventory page initialized.');
});