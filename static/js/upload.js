// Funcionalidades específicas para la carga de archivos Excel

class ExcelUploader {
    constructor(dropZoneId, fileInputId, progressBarId) {
        this.dropZone = document.getElementById(dropZoneId);
        this.fileInput = document.getElementById(fileInputId);
        this.progressBar = document.getElementById(progressBarId);
        this.currentFile = null;
        
        this.init();
    }
    
    init() {
        this.setupDropZone();
        this.setupFileInput();
        this.setupEventListeners();
    }
    
    setupDropZone() {
        if (!this.dropZone) return;
        
        // Prevenir comportamiento por defecto
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            this.dropZone.addEventListener(eventName, this.preventDefaults, false);
            document.body.addEventListener(eventName, this.preventDefaults, false);
        });
        
        // Efectos visuales
        ['dragenter', 'dragover'].forEach(eventName => {
            this.dropZone.addEventListener(eventName, () => this.highlight(), false);
        });
        
        ['dragleave', 'drop'].forEach(eventName => {
            this.dropZone.addEventListener(eventName, () => this.unhighlight(), false);
        });
        
        // Manejar drop
        this.dropZone.addEventListener('drop', (e) => this.handleDrop(e), false);
        
        // Click para abrir selector
        this.dropZone.addEventListener('click', () => {
            if (this.fileInput) {
                this.fileInput.click();
            }
        });
    }
    
    setupFileInput() {
        if (!this.fileInput) return;
        
        this.fileInput.addEventListener('change', (e) => {
            const files = e.target.files;
            if (files.length > 0) {
                this.handleFiles(files);
            }
        });
    }
    
    setupEventListeners() {
        // Botón de upload
        const uploadBtn = document.getElementById('upload-btn');
        if (uploadBtn) {
            uploadBtn.addEventListener('click', () => this.uploadFile());
        }
        
        // Botón de cancelar
        const cancelBtn = document.getElementById('cancel-btn');
        if (cancelBtn) {
            cancelBtn.addEventListener('click', () => this.cancelUpload());
        }
        
        // Botón de limpiar
        const clearBtn = document.getElementById('clear-btn');
        if (clearBtn) {
            clearBtn.addEventListener('click', () => this.clearFile());
        }
    }
    
    preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }
    
    highlight() {
        this.dropZone.classList.add('drag-over');
    }
    
    unhighlight() {
        this.dropZone.classList.remove('drag-over');
    }
    
    handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        this.handleFiles(files);
    }
    
    handleFiles(files) {
        if (files.length === 0) return;
        
        const file = files[0];
        
        try {
            // Validar archivo
            Utils.validateExcelFile(file);
            
            this.currentFile = file;
            this.displayFileInfo(file);
            this.showUploadControls();
            
        } catch (error) {
            Utils.showToast(error.message, 'danger');
            this.clearFile();
        }
    }
    
    displayFileInfo(file) {
        const fileInfo = document.getElementById('file-info');
        if (!fileInfo) return;
        
        const fileSize = this.formatFileSize(file.size);
        const fileType = file.name.split('.').pop().toUpperCase();
        
        fileInfo.innerHTML = `
            <div class="d-flex align-items-center">
                <i class="fas fa-file-excel text-success me-3" style="font-size: 2rem;"></i>
                <div>
                    <h6 class="mb-1">${file.name}</h6>
                    <small class="text-muted">
                        Tipo: ${fileType} | Tamaño: ${fileSize}
                    </small>
                </div>
            </div>
        `;
        
        fileInfo.classList.remove('d-none');
        
        // Actualizar texto del drop zone
        const dropText = this.dropZone.querySelector('.drop-text');
        if (dropText) {
            dropText.innerHTML = `
                <i class="fas fa-check-circle text-success mb-2" style="font-size: 3rem;"></i>
                <p class="mb-0">Archivo seleccionado correctamente</p>
                <small class="text-muted">Haz clic en "Procesar Archivo" para continuar</small>
            `;
        }
    }
    
    showUploadControls() {
        const controls = document.getElementById('upload-controls');
        if (controls) {
            controls.classList.remove('d-none');
        }
        
        const uploadBtn = document.getElementById('upload-btn');
        if (uploadBtn) {
            uploadBtn.disabled = false;
        }
    }
    
    hideUploadControls() {
        const controls = document.getElementById('upload-controls');
        if (controls) {
            controls.classList.add('d-none');
        }
    }
    
    async uploadFile() {
        if (!this.currentFile) {
            Utils.showToast('No hay archivo seleccionado', 'warning');
            return;
        }
        
        const formData = new FormData();
        formData.append('file', this.currentFile);
        
        try {
            // Deshabilitar botón y mostrar progreso
            const uploadBtn = document.getElementById('upload-btn');
            if (uploadBtn) {
                uploadBtn.disabled = true;
                uploadBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Procesando...';
            }
            
            this.showProgress(0);
            
            // Subir archivo con seguimiento de progreso
            const result = await API.uploadFile('/upload', formData, (progress) => {
                this.updateProgress(progress);
            });
            
            // Éxito
            this.showProgress(100);
            Utils.showToast('Archivo procesado correctamente', 'success');
            
            // Mostrar resultados
            this.displayResults(result);
            
            // Limpiar después de un tiempo
            setTimeout(() => {
                this.clearFile();
            }, 3000);
            
        } catch (error) {
            console.error('Upload error:', error);
            Utils.showToast('Error al procesar el archivo', 'danger');
            this.resetUploadButton();
        }
    }
    
    showProgress(progress) {
        if (!this.progressBar) return;
        
        const progressContainer = this.progressBar.closest('.progress-container');
        if (progressContainer) {
            progressContainer.classList.remove('d-none');
        }
        
        this.updateProgress(progress);
    }
    
    updateProgress(progress) {
        if (!this.progressBar) return;
        
        const percentage = Math.round(progress);
        this.progressBar.style.width = `${percentage}%`;
        this.progressBar.setAttribute('aria-valuenow', percentage);
        this.progressBar.textContent = `${percentage}%`;
        
        // Cambiar color según progreso
        this.progressBar.className = 'progress-bar';
        if (percentage < 30) {
            this.progressBar.classList.add('bg-danger');
        } else if (percentage < 70) {
            this.progressBar.classList.add('bg-warning');
        } else {
            this.progressBar.classList.add('bg-success');
        }
    }
    
    hideProgress() {
        if (!this.progressBar) return;
        
        const progressContainer = this.progressBar.closest('.progress-container');
        if (progressContainer) {
            progressContainer.classList.add('d-none');
        }
    }
    
    displayResults(result) {
        const resultsDiv = document.getElementById('upload-results');
        if (!resultsDiv) return;
        
        let html = `
            <div class="alert alert-success">
                <h5><i class="fas fa-check-circle me-2"></i>Procesamiento Completado</h5>
                <hr>
        `;
        
        if (result.jobs_created) {
            html += `
                <p><strong>Trabajos creados:</strong> ${result.jobs_created}</p>
            `;
        }
        
        if (result.jobs_updated) {
            html += `
                <p><strong>Trabajos actualizados:</strong> ${result.jobs_updated}</p>
            `;
        }
        
        if (result.total_cost) {
            html += `
                <p><strong>Costo total:</strong> ${Utils.formatCurrency(result.total_cost)}</p>
            `;
        }
        
        html += `
                <div class="mt-3">
                    <a href="/jobs" class="btn btn-primary me-2">
                        <i class="fas fa-list me-1"></i>Ver Trabajos
                    </a>
                    <a href="/" class="btn btn-outline-primary">
                        <i class="fas fa-chart-bar me-1"></i>Ver Dashboard
                    </a>
                </div>
            </div>
        `;
        
        resultsDiv.innerHTML = html;
        resultsDiv.classList.remove('d-none');
    }
    
    cancelUpload() {
        // Aquí podrías implementar la cancelación de la subida si es necesario
        this.clearFile();
        Utils.showToast('Carga cancelada', 'info');
    }
    
    clearFile() {
        this.currentFile = null;
        
        // Limpiar input
        if (this.fileInput) {
            this.fileInput.value = '';
        }
        
        // Ocultar info del archivo
        const fileInfo = document.getElementById('file-info');
        if (fileInfo) {
            fileInfo.classList.add('d-none');
        }
        
        // Ocultar controles
        this.hideUploadControls();
        
        // Ocultar progreso
        this.hideProgress();
        
        // Ocultar resultados
        const resultsDiv = document.getElementById('upload-results');
        if (resultsDiv) {
            resultsDiv.classList.add('d-none');
        }
        
        // Restaurar texto del drop zone
        const dropText = this.dropZone.querySelector('.drop-text');
        if (dropText) {
            dropText.innerHTML = `
                <i class="fas fa-cloud-upload-alt mb-3" style="font-size: 4rem; color: #6c757d;"></i>
                <h4>Arrastra tu archivo Excel aquí</h4>
                <p class="text-muted mb-3">o haz clic para seleccionar un archivo</p>
                <small class="text-muted">
                    Formatos soportados: .xlsx, .xls (máximo 10MB)
                </small>
            `;
        }
        
        // Resetear botón
        this.resetUploadButton();
    }
    
    resetUploadButton() {
        const uploadBtn = document.getElementById('upload-btn');
        if (uploadBtn) {
            uploadBtn.disabled = false;
            uploadBtn.innerHTML = '<i class="fas fa-upload me-2"></i>Procesar Archivo';
        }
    }
    
    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
}

// Funciones de validación adicionales
const UploadValidation = {
    validateExcelStructure: async function(file) {
        // Aquí podrías implementar validación más específica
        // Por ejemplo, leer las primeras filas para verificar columnas esperadas
        return true;
    },
    
    showValidationErrors: function(errors) {
        const errorDiv = document.getElementById('validation-errors');
        if (!errorDiv) return;
        
        let html = '<div class="alert alert-danger"><h6>Errores de validación:</h6><ul>';
        errors.forEach(error => {
            html += `<li>${error}</li>`;
        });
        html += '</ul></div>';
        
        errorDiv.innerHTML = html;
        errorDiv.classList.remove('d-none');
    }
};

// Inicializar uploader cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    // Solo inicializar si estamos en la página de upload
    if (document.getElementById('drop-zone')) {
        window.excelUploader = new ExcelUploader('drop-zone', 'file-input', 'upload-progress');
    }
});

// Exportar para uso global
window.ExcelUploader = ExcelUploader;
window.UploadValidation = UploadValidation;