// web/static/js/ui.js
/**
 * UI Utility Functions for OWAIS-ROOT
 */

// Theme management
let currentTheme = 'light';

function toggleTheme() {
    const themeStyle = document.getElementById('theme-style');
    const themeIcon = document.querySelector('#theme-toggle i');
    
    if (currentTheme === 'light') {
        themeStyle.href = '/static/css/dark.css';
        themeIcon.className = 'fas fa-sun';
        currentTheme = 'dark';
        localStorage.setItem('theme', 'dark');
        toastr.info('Switched to dark theme');
    } else {
        themeStyle.href = '/static/css/style.css';
        themeIcon.className = 'fas fa-moon';
        currentTheme = 'light';
        localStorage.setItem('theme', 'light');
        toastr.info('Switched to light theme');
    }
}

function loadTheme() {
    const savedTheme = localStorage.getItem('theme') || 'light';
    if (savedTheme === 'dark') {
        const themeStyle = document.getElementById('theme-style');
        const themeIcon = document.querySelector('#theme-toggle i');
        themeStyle.href = '/static/css/dark.css';
        if (themeIcon) themeIcon.className = 'fas fa-sun';
        currentTheme = 'dark';
    }
}

// Fullscreen management
function toggleFullscreen() {
    if (!document.fullscreenElement) {
        document.documentElement.requestFullscreen().catch(err => {
            console.error(`Error attempting to enable fullscreen: ${err.message}`);
        });
        toastr.info('Entered fullscreen mode');
    } else {
        if (document.exitFullscreen) {
            document.exitFullscreen();
            toastr.info('Exited fullscreen mode');
        }
    }
}

// Toastr configuration
toastr.options = {
    "closeButton": true,
    "debug": false,
    "newestOnTop": true,
    "progressBar": true,
    "positionClass": "toast-top-right",
    "preventDuplicates": true,
    "onclick": null,
    "showDuration": "300",
    "hideDuration": "1000",
    "timeOut": "5000",
    "extendedTimeOut": "1000",
    "showEasing": "swing",
    "hideEasing": "linear",
    "showMethod": "fadeIn",
    "hideMethod": "fadeOut"
};

// Modal management
class ModalManager {
    constructor() {
        this.modals = {};
    }
    
    showModal(id, options = {}) {
        const modal = document.getElementById(id);
        if (!modal) {
            console.error(`Modal with id ${id} not found`);
            return;
        }
        
        // Store options
        this.modals[id] = options;
        
        // Show modal
        modal.style.display = 'block';
        document.body.style.overflow = 'hidden';
        
        // Call onShow callback if provided
        if (options.onShow) {
            options.onShow();
        }
    }
    
    hideModal(id) {
        const modal = document.getElementById(id);
        if (!modal) return;
        
        // Hide modal
        modal.style.display = 'none';
        document.body.style.overflow = 'auto';
        
        // Call onHide callback if provided
        const options = this.modals[id];
        if (options && options.onHide) {
            options.onHide();
        }
        
        // Clear options
        delete this.modals[id];
    }
    
    createModal(title, content, buttons = []) {
        const modalId = 'modal-' + Date.now();
        const modalHTML = `
            <div class="modal" id="${modalId}">
                <div class="modal-dialog">
                    <div class="modal-header">
                        <h3>${title}</h3>
                        <button class="btn btn-icon" onclick="modalManager.hideModal('${modalId}')">
                            <i class="fas fa-times"></i>
                        </button>
                    </div>
                    <div class="modal-body">
                        ${content}
                    </div>
                    <div class="modal-footer">
                        ${buttons.map(btn => `
                            <button class="btn btn-${btn.type || 'secondary'}" 
                                    onclick="${btn.onclick || `modalManager.hideModal('${modalId}')`}">
                                ${btn.text}
                            </button>
                        `).join('')}
                    </div>
                </div>
            </div>
        `;
        
        // Add to DOM
        const modalContainer = document.getElementById('modal-container') || (() => {
            const container = document.createElement('div');
            container.id = 'modal-container';
            document.body.appendChild(container);
            return container;
        })();
        
        modalContainer.innerHTML += modalHTML;
        
        // Add modal styles if not already added
        if (!document.getElementById('modal-styles')) {
            const style = document.createElement('style');
            style.id = 'modal-styles';
            style.textContent = `
                .modal {
                    display: none;
                    position: fixed;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    background: rgba(0, 0, 0, 0.5);
                    z-index: 2000;
                    align-items: center;
                    justify-content: center;
                }
                .modal-dialog {
                    background: var(--card-bg);
                    border-radius: 10px;
                    max-width: 500px;
                    width: 90%;
                    max-height: 80vh;
                    overflow-y: auto;
                }
                .modal-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    padding: 20px;
                    border-bottom: 1px solid var(--border-color);
                }
                .modal-body {
                    padding: 20px;
                }
                .modal-footer {
                    padding: 20px;
                    border-top: 1px solid var(--border-color);
                    display: flex;
                    justify-content: flex-end;
                    gap: 10px;
                }
            `;
            document.head.appendChild(style);
        }
        
        return modalId;
    }
}

// Create global modal manager instance
window.modalManager = new ModalManager();

// Loading indicators
class LoadingManager {
    constructor() {
        this.loaders = new Set();
    }
    
    show(id = 'global', message = 'Loading...') {
        const loaderId = `loader-${id}`;
        
        // Create loader if it doesn't exist
        if (!document.getElementById(loaderId)) {
            const loader = document.createElement('div');
            loader.id = loaderId;
            loader.className = 'loader-overlay';
            loader.innerHTML = `
                <div class="loader-content">
                    <div class="loader-spinner"></div>
                    <div class="loader-text">${message}</div>
                </div>
            `;
            document.body.appendChild(loader);
            
            // Add loader styles if not already added
            if (!document.getElementById('loader-styles')) {
                const style = document.createElement('style');
                style.id = 'loader-styles';
                style.textContent = `
                    .loader-overlay {
                        position: fixed;
                        top: 0;
                        left: 0;
                        width: 100%;
                        height: 100%;
                        background: rgba(0, 0, 0, 0.7);
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        z-index: 3000;
                    }
                    .loader-content {
                        background: var(--card-bg);
                        padding: 30px;
                        border-radius: 10px;
                        text-align: center;
                        min-width: 200px;
                    }
                    .loader-spinner {
                        width: 50px;
                        height: 50px;
                        border: 4px solid var(--border-color);
                        border-top: 4px solid var(--primary-color);
                        border-radius: 50%;
                        animation: spin 1s linear infinite;
                        margin: 0 auto 15px;
                    }
                    .loader-text {
                        color: var(--text-color);
                        font-size: 14px;
                    }
                    @keyframes spin {
                        0% { transform: rotate(0deg); }
                        100% { transform: rotate(360deg); }
                    }
                `;
                document.head.appendChild(style);
            }
        }
        
        this.loaders.add(loaderId);
    }
    
    hide(id = 'global') {
        const loaderId = `loader-${id}`;
        const loader = document.getElementById(loaderId);
        if (loader) {
            loader.remove();
            this.loaders.delete(loaderId);
        }
    }
    
    hideAll() {
        this.loaders.forEach(loaderId => {
            const loader = document.getElementById(loaderId);
            if (loader) loader.remove();
        });
        this.loaders.clear();
    }
}

window.loadingManager = new LoadingManager();

// Form validation
class FormValidator {
    constructor(formId) {
        this.form = document.getElementById(formId);
        this.fields = {};
        this.errors = {};
    }
    
    addField(name, rules) {
        this.fields[name] = rules;
    }
    
    validate() {
        this.errors = {};
        let isValid = true;
        
        for (const [fieldName, rules] of Object.entries(this.fields)) {
            const field = this.form.querySelector(`[name="${fieldName}"]`);
            if (!field) continue;
            
            const value = field.value.trim();
            const errors = [];
            
            // Required validation
            if (rules.required && !value) {
                errors.push('This field is required');
            }
            
            // Min length validation
            if (rules.minLength && value.length < rules.minLength) {
                errors.push(`Minimum length is ${rules.minLength} characters`);
            }
            
            // Max length validation
            if (rules.maxLength && value.length > rules.maxLength) {
                errors.push(`Maximum length is ${rules.maxLength} characters`);
            }
            
            // Pattern validation
            if (rules.pattern && value) {
                const regex = new RegExp(rules.pattern);
                if (!regex.test(value)) {
                    errors.push(rules.patternMessage || 'Invalid format');
                }
            }
            
            // Custom validation
            if (rules.validate && value) {
                const customError = rules.validate(value);
                if (customError) {
                    errors.push(customError);
                }
            }
            
            if (errors.length > 0) {
                this.errors[fieldName] = errors;
                this.showFieldError(field, errors[0]);
                isValid = false;
            } else {
                this.clearFieldError(field);
            }
        }
        
        return isValid;
    }
    
    showFieldError(field, message) {
        // Remove existing error
        this.clearFieldError(field);
        
        // Add error class
        field.classList.add('error');
        
        // Create error message element
        const errorElement = document.createElement('div');
        errorElement.className = 'field-error';
        errorElement.textContent = message;
        errorElement.style.color = 'var(--danger-color)';
        errorElement.style.fontSize = '12px';
        errorElement.style.marginTop = '5px';
        
        field.parentNode.appendChild(errorElement);
    }
    
    clearFieldError(field) {
        field.classList.remove('error');
        const errorElement = field.parentNode.querySelector('.field-error');
        if (errorElement) {
            errorElement.remove();
        }
    }
    
    getErrors() {
        return this.errors;
    }
}

// Data table management
class DataTable {
    constructor(tableId, options = {}) {
        this.table = document.getElementById(tableId);
        if (!this.table) {
            console.error(`Table with id ${tableId} not found`);
            return;
        }
        
        this.options = {
            searchable: true,
            sortable: true,
            pagination: true,
            pageSize: 10,
            ...options
        };
        
        this.data = [];
        this.filteredData = [];
        this.currentPage = 1;
        this.sortColumn = null;
        this.sortDirection = 'asc';
        
        this.initialize();
    }
    
    initialize() {
        // Add table wrapper
        const wrapper = document.createElement('div');
        wrapper.className = 'table-wrapper';
        this.table.parentNode.insertBefore(wrapper, this.table);
        wrapper.appendChild(this.table);
        
        // Add controls
        if (this.options.searchable) {
            this.addSearchControl(wrapper);
        }
        
        if (this.options.pagination) {
            this.addPaginationControls(wrapper);
        }
        
        // Make headers sortable
        if (this.options.sortable) {
            this.makeHeadersSortable();
        }
    }
    
    addSearchControl(wrapper) {
        const searchDiv = document.createElement('div');
        searchDiv.className = 'table-search';
        searchDiv.innerHTML = `
            <div class="input-group">
                <input type="text" class="form-control" placeholder="Search..." id="${this.table.id}-search">
                <button class="btn btn-primary">
                    <i class="fas fa-search"></i>
                </button>
            </div>
        `;
        wrapper.insertBefore(searchDiv, this.table);
        
        const searchInput = document.getElementById(`${this.table.id}-search`);
        searchInput.addEventListener('input', (e) => {
            this.search(e.target.value);
        });
    }
    
    addPaginationControls(wrapper) {
        const paginationDiv = document.createElement('div');
        paginationDiv.className = 'table-pagination';
        paginationDiv.id = `${this.table.id}-pagination`;
        wrapper.appendChild(paginationDiv);
    }
    
    makeHeadersSortable() {
        const headers = this.table.querySelectorAll('thead th[data-sortable="true"]');
        headers.forEach(header => {
            header.style.cursor = 'pointer';
            header.addEventListener('click', () => {
                const column = header.getAttribute('data-column');
                this.sort(column);
            });
        });
    }
    
    setData(data) {
        this.data = data;
        this.filteredData = [...data];
        this.render();
    }
    
    search(query) {
        if (!query) {
            this.filteredData = [...this.data];
        } else {
            this.filteredData = this.data.filter(row => {
                return Object.values(row).some(value => 
                    String(value).toLowerCase().includes(query.toLowerCase())
                );
            });
        }
        this.currentPage = 1;
        this.render();
    }
    
    sort(column) {
        if (this.sortColumn === column) {
            this.sortDirection = this.sortDirection === 'asc' ? 'desc' : 'asc';
        } else {
            this.sortColumn = column;
            this.sortDirection = 'asc';
        }
        
        this.filteredData.sort((a, b) => {
            const aValue = a[column];
            const bValue = b[column];
            
            if (aValue < bValue) return this.sortDirection === 'asc' ? -1 : 1;
            if (aValue > bValue) return this.sortDirection === 'asc' ? 1 : -1;
            return 0;
        });
        
        this.render();
    }
    
    render() {
        // Clear table body
        const tbody = this.table.querySelector('tbody');
        tbody.innerHTML = '';
        
        // Calculate pagination
        const start = (this.currentPage - 1) * this.options.pageSize;
        const end = start + this.options.pageSize;
        const pageData = this.filteredData.slice(start, end);
        
        // Render rows
        pageData.forEach(row => {
            const tr = document.createElement('tr');
            Object.values(row).forEach(value => {
                const td = document.createElement('td');
                td.textContent = value;
                tr.appendChild(td);
            });
            tbody.appendChild(tr);
        });
        
        // Update pagination
        if (this.options.pagination) {
            this.updatePagination();
        }
    }
    
    updatePagination() {
        const totalPages = Math.ceil(this.filteredData.length / this.options.pageSize);
        const paginationDiv = document.getElementById(`${this.table.id}-pagination`);
        
        if (!paginationDiv) return;
        
        let html = `
            <div class="pagination-info">
                Showing ${Math.min(this.filteredData.length, (this.currentPage - 1) * this.options.pageSize + 1)} 
                to ${Math.min(this.filteredData.length, this.currentPage * this.options.pageSize)} 
                of ${this.filteredData.length} entries
            </div>
            <div class="pagination-controls">
        `;
        
        // Previous button
        html += `
            <button class="btn btn-sm ${this.currentPage === 1 ? 'disabled' : ''}" 
                    onclick="dataTables['${this.table.id}'].goToPage(${this.currentPage - 1})">
                <i class="fas fa-chevron-left"></i>
            </button>
        `;
        
        // Page numbers
        for (let i = 1; i <= totalPages; i++) {
            if (i === 1 || i === totalPages || Math.abs(i - this.currentPage) <= 2) {
                html += `
                    <button class="btn btn-sm ${i === this.currentPage ? 'btn-primary' : ''}" 
                            onclick="dataTables['${this.table.id}'].goToPage(${i})">
                        ${i}
                    </button>
                `;
            } else if (i === 2 && this.currentPage > 4) {
                html += `<span class="pagination-ellipsis">...</span>`;
            } else if (i === totalPages - 1 && this.currentPage < totalPages - 3) {
                html += `<span class="pagination-ellipsis">...</span>`;
            }
        }
        
        // Next button
        html += `
            <button class="btn btn-sm ${this.currentPage === totalPages ? 'disabled' : ''}" 
                    onclick="dataTables['${this.table.id}'].goToPage(${this.currentPage + 1})">
                <i class="fas fa-chevron-right"></i>
            </button>
        `;
        
        html += `</div>`;
        paginationDiv.innerHTML = html;
    }
    
    goToPage(page) {
        const totalPages = Math.ceil(this.filteredData.length / this.options.pageSize);
        if (page >= 1 && page <= totalPages) {
            this.currentPage = page;
            this.render();
        }
    }
}

// Global data tables registry
window.dataTables = {};

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    // Load saved theme
    loadTheme();
    
    // Setup theme toggle
    const themeToggle = document.getElementById('theme-toggle');
    if (themeToggle) {
        themeToggle.addEventListener('click', toggleTheme);
    }
    
    // Setup fullscreen toggle
    const fullscreenToggle = document.getElementById('fullscreen-toggle');
    if (fullscreenToggle) {
        fullscreenToggle.addEventListener('click', toggleFullscreen);
    }
    
    // Setup escape key to close modals
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            const modals = document.querySelectorAll('.modal');
            modals.forEach(modal => {
                if (modal.style.display === 'block') {
                    const modalId = modal.id;
                    modalManager.hideModal(modalId);
                }
            });
        }
    });
    
    // Setup click outside to close modals
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('modal')) {
            const modalId = e.target.id;
            modalManager.hideModal(modalId);
        }
    });
    
    // Initialize tooltips
    initializeTooltips();
});

function initializeTooltips() {
    // Add tooltip functionality to elements with data-tooltip attribute
    const tooltipElements = document.querySelectorAll('[data-tooltip]');
    tooltipElements.forEach(element => {
        element.addEventListener('mouseenter', showTooltip);
        element.addEventListener('mouseleave', hideTooltip);
    });
}

function showTooltip(e) {
    const element = e.target;
    const tooltipText = element.getAttribute('data-tooltip');
    
    // Create tooltip element
    const tooltip = document.createElement('div');
    tooltip.className = 'tooltip';
    tooltip.textContent = tooltipText;
    tooltip.style.position = 'absolute';
    tooltip.style.background = 'var(--dark-color)';
    tooltip.style.color = 'white';
    tooltip.style.padding = '5px 10px';
    tooltip.style.borderRadius = '3px';
    tooltip.style.fontSize = '12px';
    tooltip.style.zIndex = '10000';
    tooltip.style.whiteSpace = 'nowrap';
    
    // Position tooltip
    const rect = element.getBoundingClientRect();
    tooltip.style.top = (rect.top - 30) + 'px';
    tooltip.style.left = (rect.left + rect.width / 2 - tooltip.offsetWidth / 2) + 'px';
    
    // Add to DOM
    document.body.appendChild(tooltip);
    
    // Store reference
    element._tooltip = tooltip;
}

function hideTooltip(e) {
    const element = e.target;
    if (element._tooltip) {
        element._tooltip.remove();
        delete element._tooltip;
    }
}

// Network utilities
class NetworkUtils {
    static async fetchWithTimeout(url, options = {}, timeout = 10000) {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), timeout);
        
        try {
            const response = await fetch(url, {
                ...options,
                signal: controller.signal
            });
            clearTimeout(timeoutId);
            return response;
        } catch (error) {
            clearTimeout(timeoutId);
            throw error;
        }
    }
    
    static async fetchJSON(url, options = {}) {
        try {
            const response = await this.fetchWithTimeout(url, {
                ...options,
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                }
            });
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('Fetch error:', error);
            throw error;
        }
    }
    
    static async postJSON(url, data) {
        return this.fetchJSON(url, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }
    
    static async putJSON(url, data) {
        return this.fetchJSON(url, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }
    
    static async deleteJSON(url) {
        return this.fetchJSON(url, {
            method: 'DELETE'
        });
    }
}

// Export utilities to window
window.NetworkUtils = NetworkUtils;
window.FormValidator = FormValidator;
window.DataTable = DataTable;

// Auto-initialize data tables
document.addEventListener('DOMContentLoaded', function() {
    const tables = document.querySelectorAll('table[data-table="true"]');
    tables.forEach(table => {
        const tableId = table.id;
        const options = JSON.parse(table.getAttribute('data-options') || '{}');
        window.dataTables[tableId] = new DataTable(tableId, options);
    });
});
