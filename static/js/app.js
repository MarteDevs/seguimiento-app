// Funcionalidades comunes de la aplicación

// Configuración global
const AppConfig = {
    apiBaseUrl: '/api',
    dateFormat: 'DD/MM/YYYY',
    currencySymbol: '$',
    locale: 'es-ES'
};

// Utilidades generales
const Utils = {
    // Formatear números como moneda
    formatCurrency: function(amount) {
        return new Intl.NumberFormat(AppConfig.locale, {
            style: 'currency',
            currency: 'USD',
            minimumFractionDigits: 2
        }).format(amount || 0);
    },

    // Formatear fechas
    formatDate: function(date, format = AppConfig.dateFormat) {
        if (!date) return 'N/A';
        const d = new Date(date);
        return d.toLocaleDateString(AppConfig.locale);
    },

    // Mostrar notificaciones toast
    showToast: function(message, type = 'info') {
        const toastContainer = document.getElementById('toast-container') || this.createToastContainer();
        
        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-white bg-${type} border-0`;
        toast.setAttribute('role', 'alert');
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    <i class="fas fa-${this.getToastIcon(type)} me-2"></i>
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" 
                        data-bs-dismiss="toast"></button>
            </div>
        `;
        
        toastContainer.appendChild(toast);
        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();
        
        // Remover el toast después de que se oculte
        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    },

    createToastContainer: function() {
        const container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'toast-container position-fixed top-0 end-0 p-3';
        container.style.zIndex = '1055';
        document.body.appendChild(container);
        return container;
    },

    getToastIcon: function(type) {
        const icons = {
            'success': 'check-circle',
            'danger': 'exclamation-triangle',
            'warning': 'exclamation-circle',
            'info': 'info-circle'
        };
        return icons[type] || 'info-circle';
    },

    // Mostrar loader
    showLoader: function(message = 'Cargando...') {
        const loader = document.createElement('div');
        loader.id = 'global-loader';
        loader.className = 'loading-overlay';
        loader.innerHTML = `
            <div class="text-center">
                <div class="loading-spinner"></div>
                <p class="mt-3">${message}</p>
            </div>
        `;
        document.body.appendChild(loader);
    },

    hideLoader: function() {
        const loader = document.getElementById('global-loader');
        if (loader) {
            loader.remove();
        }
    },

    // Confirmar acciones
    confirmAction: function(message, callback) {
        if (confirm(message)) {
            callback();
        }
    },

    // Debounce para búsquedas
    debounce: function(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },

    // Validar archivos Excel
    validateExcelFile: function(file) {
        const allowedTypes = [
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'application/vnd.ms-excel'
        ];
        
        if (!allowedTypes.includes(file.type)) {
            throw new Error('Por favor selecciona un archivo Excel válido (.xlsx o .xls)');
        }
        
        const maxSize = 10 * 1024 * 1024; // 10MB
        if (file.size > maxSize) {
            throw new Error('El archivo es demasiado grande. Máximo 10MB permitido.');
        }
        
        return true;
    }
};

// API Helper
const API = {
    // Realizar peticiones GET
    get: async function(endpoint) {
        try {
            const response = await fetch(`${AppConfig.apiBaseUrl}${endpoint}`);
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return await response.json();
        } catch (error) {
            console.error('API GET Error:', error);
            Utils.showToast('Error al cargar los datos', 'danger');
            throw error;
        }
    },

    // Realizar peticiones POST
    post: async function(endpoint, data) {
        try {
            const response = await fetch(`${AppConfig.apiBaseUrl}${endpoint}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('API POST Error:', error);
            Utils.showToast('Error al enviar los datos', 'danger');
            throw error;
        }
    },

    // Subir archivos
    uploadFile: async function(endpoint, formData, onProgress = null) {
        try {
            const xhr = new XMLHttpRequest();
            
            return new Promise((resolve, reject) => {
                xhr.upload.addEventListener('progress', (e) => {
                    if (e.lengthComputable && onProgress) {
                        const percentComplete = (e.loaded / e.total) * 100;
                        onProgress(percentComplete);
                    }
                });
                
                xhr.addEventListener('load', () => {
                    if (xhr.status === 200) {
                        resolve(JSON.parse(xhr.responseText));
                    } else {
                        reject(new Error(`Upload failed with status: ${xhr.status}`));
                    }
                });
                
                xhr.addEventListener('error', () => {
                    reject(new Error('Upload failed'));
                });
                
                xhr.open('POST', `${AppConfig.apiBaseUrl}${endpoint}`);
                xhr.send(formData);
            });
        } catch (error) {
            console.error('File Upload Error:', error);
            Utils.showToast('Error al subir el archivo', 'danger');
            throw error;
        }
    }
};

// Gestión de estado local
const StateManager = {
    // Guardar en localStorage
    save: function(key, data) {
        try {
            localStorage.setItem(key, JSON.stringify(data));
        } catch (error) {
            console.error('Error saving to localStorage:', error);
        }
    },

    // Cargar desde localStorage
    load: function(key, defaultValue = null) {
        try {
            const item = localStorage.getItem(key);
            return item ? JSON.parse(item) : defaultValue;
        } catch (error) {
            console.error('Error loading from localStorage:', error);
            return defaultValue;
        }
    },

    // Remover de localStorage
    remove: function(key) {
        try {
            localStorage.removeItem(key);
        } catch (error) {
            console.error('Error removing from localStorage:', error);
        }
    }
};

// Funciones de inicialización
const App = {
    init: function() {
        this.setupGlobalEventListeners();
        this.loadUserPreferences();
        this.initializeTooltips();
        this.setupFormValidation();
    },

    setupGlobalEventListeners: function() {
        // Manejar errores globales
        window.addEventListener('error', (e) => {
            console.error('Global error:', e.error);
            Utils.showToast('Ha ocurrido un error inesperado', 'danger');
        });

        // Manejar promesas rechazadas
        window.addEventListener('unhandledrejection', (e) => {
            console.error('Unhandled promise rejection:', e.reason);
            Utils.showToast('Error en la aplicación', 'danger');
        });

        // Confirmar antes de salir si hay cambios sin guardar
        window.addEventListener('beforeunload', (e) => {
            if (this.hasUnsavedChanges()) {
                e.preventDefault();
                e.returnValue = '';
            }
        });
    },

    loadUserPreferences: function() {
        const preferences = StateManager.load('userPreferences', {
            theme: 'light',
            language: 'es',
            itemsPerPage: 10
        });
        
        this.applyPreferences(preferences);
    },

    applyPreferences: function(preferences) {
        // Aplicar tema
        if (preferences.theme === 'dark') {
            document.body.classList.add('dark-theme');
        }
        
        // Aplicar otros ajustes
        AppConfig.itemsPerPage = preferences.itemsPerPage;
    },

    initializeTooltips: function() {
        // Inicializar tooltips de Bootstrap
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    },

    setupFormValidation: function() {
        // Validación personalizada para formularios
        const forms = document.querySelectorAll('.needs-validation');
        
        Array.from(forms).forEach(form => {
            form.addEventListener('submit', (event) => {
                if (!form.checkValidity()) {
                    event.preventDefault();
                    event.stopPropagation();
                    Utils.showToast('Por favor completa todos los campos requeridos', 'warning');
                }
                form.classList.add('was-validated');
            });
        });
    },

    hasUnsavedChanges: function() {
        // Verificar si hay cambios sin guardar
        return document.querySelector('.form-modified') !== null;
    }
};

// Funciones específicas para trabajos
const JobManager = {
    // Actualizar estado de trabajo
    updateStatus: async function(jobId, newStatus) {
        try {
            Utils.showLoader('Actualizando estado...');
            
            const result = await API.post('/jobs/update-status', {
                job_id: jobId,
                status: newStatus
            });
            
            Utils.hideLoader();
            Utils.showToast('Estado actualizado correctamente', 'success');
            
            // Recargar la página o actualizar la UI
            setTimeout(() => {
                window.location.reload();
            }, 1000);
            
        } catch (error) {
            Utils.hideLoader();
            Utils.showToast('Error al actualizar el estado', 'danger');
        }
    },

    // Eliminar trabajo
    delete: async function(jobId) {
        Utils.confirmAction('¿Estás seguro de que deseas eliminar este trabajo?', async () => {
            try {
                Utils.showLoader('Eliminando trabajo...');
                
                await API.post('/jobs/delete', { job_id: jobId });
                
                Utils.hideLoader();
                Utils.showToast('Trabajo eliminado correctamente', 'success');
                
                // Redirigir a la lista
                setTimeout(() => {
                    window.location.href = '/jobs';
                }, 1000);
                
            } catch (error) {
                Utils.hideLoader();
                Utils.showToast('Error al eliminar el trabajo', 'danger');
            }
        });
    },

    // Exportar trabajo
    export: async function(jobId, format = 'pdf') {
        try {
            Utils.showLoader('Generando exportación...');
            
            const response = await fetch(`/api/jobs/${jobId}/export?format=${format}`);
            
            if (response.ok) {
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `trabajo_${jobId}.${format}`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                window.URL.revokeObjectURL(url);
                
                Utils.showToast('Archivo exportado correctamente', 'success');
            } else {
                throw new Error('Error en la exportación');
            }
            
            Utils.hideLoader();
            
        } catch (error) {
            Utils.hideLoader();
            Utils.showToast('Error al exportar el archivo', 'danger');
        }
    }
};

// Inicializar la aplicación cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    App.init();
    
    // Agregar clase fade-in a elementos principales
    document.querySelectorAll('.card, .table, .alert').forEach(element => {
        element.classList.add('fade-in');
    });
});

// Exportar funciones globales
window.Utils = Utils;
window.API = API;
window.StateManager = StateManager;
window.JobManager = JobManager;