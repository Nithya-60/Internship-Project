// static/js/app.js
// Main Application JavaScript - Shared Utilities & Global Functions
// For the Supply Chain Digital Twin application.

'use strict';

// ============================================================
// Namespace
// ============================================================

const App = {
    // Configuration
    config: {
        apiBase: '/api',
        refreshInterval: 60000, // 60 seconds
        debug: false,
        version: '1.0.0'
    },
    
    // State
    state: {
        initialized: false,
        user: null,
        token: null
    }
};

// ============================================================
// Logging
// ============================================================

App.log = function(message, level = 'info') {
    if (App.config.debug || level === 'error') {
        const prefix = '[SupplyChain AI]';
        switch (level) {
            case 'error':
                console.error(prefix, message);
                break;
            case 'warn':
                console.warn(prefix, message);
                break;
            case 'info':
            default:
                console.log(prefix, message);
                break;
        }
    }
};

// ============================================================
// API Helpers
// ============================================================

App.api = {
    /**
     * Make a GET request to the API
     */
    async get(endpoint, options = {}) {
        return this.request('GET', endpoint, null, options);
    },
    
    /**
     * Make a POST request to the API
     */
    async post(endpoint, data = null, options = {}) {
        return this.request('POST', endpoint, data, options);
    },
    
    /**
     * Make a PUT request to the API
     */
    async put(endpoint, data = null, options = {}) {
        return this.request('PUT', endpoint, data, options);
    },
    
    /**
     * Make a DELETE request to the API
     */
    async delete(endpoint, options = {}) {
        return this.request('DELETE', endpoint, null, options);
    },
    
    /**
     * Generic request handler
     */
    async request(method, endpoint, data = null, options = {}) {
        const url = `${App.config.apiBase}${endpoint}`;
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers
        };
        
        // Add auth token if available
        if (App.state.token) {
            headers['Authorization'] = `Bearer ${App.state.token}`;
        }
        
        const config = {
            method: method,
            headers: headers,
            credentials: 'same-origin',
            ...options
        };
        
        if (data && (method === 'POST' || method === 'PUT')) {
            config.body = JSON.stringify(data);
        }
        
        try {
            App.log(`${method} ${url}`, 'info');
            const response = await fetch(url, config);
            
            // Check if response is JSON
            const contentType = response.headers.get('content-type');
            if (contentType && contentType.includes('application/json')) {
                const result = await response.json();
                if (!response.ok) {
                    throw new Error(result.message || `Request failed: ${response.status}`);
                }
                return result;
            } else {
                // Handle non-JSON responses (e.g., file downloads)
                if (!response.ok) {
                    throw new Error(`Request failed: ${response.status}`);
                }
                return response;
            }
        } catch (error) {
            App.log(`API Error: ${error.message}`, 'error');
            throw error;
        }
    }
};

// ============================================================
// Toast Notification System
// ============================================================

App.toast = {
    container: null,
    
    init() {
        if (this.container) return;
        
        this.container = document.createElement('div');
        this.container.id = 'toast-container';
        this.container.style.cssText = `
            position: fixed;
            bottom: 20px;
            right: 20px;
            z-index: 9999;
            display: flex;
            flex-direction: column;
            gap: 10px;
            max-width: 400px;
            width: 100%;
        `;
        document.body.appendChild(this.container);
    },
    
    show(message, type = 'info', duration = 5000) {
        this.init();
        
        const toast = document.createElement('div');
        const colors = {
            success: '#34d399',
            error: '#f87171',
            warning: '#facc15',
            info: '#4facfe'
        };
        const bgColor = colors[type] || colors.info;
        
        toast.style.cssText = `
            background: #13202e;
            border: 1px solid ${bgColor};
            border-left: 4px solid ${bgColor};
            border-radius: 12px;
            padding: 12px 16px;
            color: #e2e8f0;
            font-family: 'Inter', sans-serif;
            font-size: 0.9rem;
            box-shadow: 0 10px 30px rgba(0,0,0,0.5);
            animation: slideIn 0.3s ease forwards;
            display: flex;
            justify-content: space-between;
            align-items: center;
        `;
        
        const textSpan = document.createElement('span');
        textSpan.textContent = message;
        toast.appendChild(textSpan);
        
        const closeBtn = document.createElement('button');
        closeBtn.innerHTML = '&times;';
        closeBtn.style.cssText = `
            background: transparent;
            border: none;
            color: #94a3b8;
            font-size: 1.2rem;
            cursor: pointer;
            padding: 0 4px;
        `;
        closeBtn.addEventListener('click', () => {
            this.dismiss(toast);
        });
        toast.appendChild(closeBtn);
        
        this.container.appendChild(toast);
        
        // Auto-dismiss
        if (duration > 0) {
            setTimeout(() => {
                this.dismiss(toast);
            }, duration);
        }
        
        return toast;
    },
    
    success(message, duration = 4000) {
        return this.show(message, 'success', duration);
    },
    
    error(message, duration = 6000) {
        return this.show(message, 'error', duration);
    },
    
    warning(message, duration = 5000) {
        return this.show(message, 'warning', duration);
    },
    
    info(message, duration = 4000) {
        return this.show(message, 'info', duration);
    },
    
    dismiss(toast) {
        if (toast && toast.parentNode) {
            toast.style.animation = 'fadeOut 0.3s ease forwards';
            setTimeout(() => {
                if (toast.parentNode) {
                    toast.parentNode.removeChild(toast);
                }
            }, 300);
        }
    }
};

// ============================================================
// Loading Overlay
// ============================================================

App.loading = {
    overlay: null,
    counter: 0,
    
    init() {
        if (this.overlay) return;
        
        this.overlay = document.createElement('div');
        this.overlay.id = 'loading-overlay';
        this.overlay.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(11, 17, 32, 0.7);
            backdrop-filter: blur(4px);
            display: none;
            justify-content: center;
            align-items: center;
            z-index: 9998;
        `;
        
        const spinner = document.createElement('div');
        spinner.style.cssText = `
            width: 50px;
            height: 50px;
            border: 4px solid #1e2a3a;
            border-top-color: #4facfe;
            border-radius: 50%;
            animation: spin 0.8s linear infinite;
        `;
        this.overlay.appendChild(spinner);
        document.body.appendChild(this.overlay);
    },
    
    show() {
        this.init();
        this.counter++;
        if (this.counter === 1) {
            this.overlay.style.display = 'flex';
        }
    },
    
    hide() {
        this.counter--;
        if (this.counter <= 0) {
            this.counter = 0;
            if (this.overlay) {
                this.overlay.style.display = 'none';
            }
        }
    },
    
    reset() {
        this.counter = 0;
        if (this.overlay) {
            this.overlay.style.display = 'none';
        }
    }
};

// ============================================================
// Formatting Utilities
// ============================================================

App.format = {
    currency(val, currencySymbol = '$') {
        if (val === undefined || val === null) return `${currencySymbol}0`;
        return `${currencySymbol}${Number(val).toLocaleString('en-US', { 
            maximumFractionDigits: 0,
            minimumFractionDigits: 0
        })}`;
    },
    
    currencyDecimal(val, currencySymbol = '$') {
        if (val === undefined || val === null) return `${currencySymbol}0.00`;
        return `${currencySymbol}${Number(val).toLocaleString('en-US', { 
            maximumFractionDigits: 2,
            minimumFractionDigits: 2
        })}`;
    },
    
    percent(val) {
        if (val === undefined || val === null) return '0%';
        return (Number(val) * 100).toFixed(1) + '%';
    },
    
    percentInt(val) {
        if (val === undefined || val === null) return '0%';
        return (Number(val) * 100).toFixed(0) + '%';
    },
    
    number(val, digits = 0) {
        if (val === undefined || val === null) return '0';
        return Number(val).toLocaleString('en-US', { 
            maximumFractionDigits: digits,
            minimumFractionDigits: digits
        });
    },
    
    date(dateStr) {
        if (!dateStr) return '';
        try {
            const d = new Date(dateStr);
            return d.toLocaleDateString('en-US', { 
                year: 'numeric', 
                month: 'short', 
                day: 'numeric' 
            });
        } catch {
            return dateStr;
        }
    },
    
    dateShort(dateStr) {
        if (!dateStr) return '';
        try {
            const d = new Date(dateStr);
            return d.toLocaleDateString('en-US', { 
                month: 'short', 
                day: 'numeric' 
            });
        } catch {
            return dateStr;
        }
    },
    
    truncate(text, maxLength = 50) {
        if (!text) return '';
        if (text.length <= maxLength) return text;
        return text.slice(0, maxLength) + '...';
    }
};

// ============================================================
// DOM Utilities
// ============================================================

App.dom = {
    /**
     * Get element by ID with error checking
     */
    get(id) {
        const el = document.getElementById(id);
        if (!el) {
            App.log(`Element not found: #${id}`, 'warn');
        }
        return el;
    },
    
    /**
     * Update text content of an element
     */
    text(id, value) {
        const el = this.get(id);
        if (el) el.textContent = value;
        return el;
    },
    
    /**
     * Update HTML content of an element
     */
    html(id, value) {
        const el = this.get(id);
        if (el) el.innerHTML = value;
        return el;
    },
    
    /**
     * Toggle visibility of an element
     */
    toggle(id, show) {
        const el = this.get(id);
        if (el) {
            el.style.display = show ? '' : 'none';
        }
        return el;
    },
    
    /**
     * Add class to element
     */
    addClass(id, className) {
        const el = this.get(id);
        if (el) el.classList.add(className);
        return el;
    },
    
    /**
     * Remove class from element
     */
    removeClass(id, className) {
        const el = this.get(id);
        if (el) el.classList.remove(className);
        return el;
    }
};

// ============================================================
// Initialize Application
// ============================================================

App.init = function() {
    if (this.state.initialized) return;
    
    App.log('Initializing Supply Chain Digital Twin v' + App.config.version);
    
    // Add global CSS animations if not already present
    const styleSheet = document.createElement('style');
    styleSheet.textContent = `
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        @keyframes slideIn {
            from { transform: translateX(100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
        @keyframes fadeOut {
            from { opacity: 1; }
            to { opacity: 0; transform: translateY(10px); }
        }
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
    `;
    document.head.appendChild(styleSheet);
    
    this.state.initialized = true;
    App.log('Application initialized successfully');
    return this;
};

// ============================================================
// Auto-initialize on DOM ready
// ============================================================

document.addEventListener('DOMContentLoaded', function() {
    App.init();
});

// ============================================================
// Expose App globally
// ============================================================

window.App = App;