// Funcionalidades específicas del dashboard

class Dashboard {
    constructor() {
        this.charts = {};
        this.data = {};
        this.refreshInterval = null;
        
        this.init();
    }
    
    async init() {
        try {
            await this.loadData();
            this.createCharts();
            this.updateStats();
            this.setupEventListeners();
            this.startAutoRefresh();
        } catch (error) {
            console.error('Error initializing dashboard:', error);
            Utils.showToast('Error al cargar el dashboard', 'danger');
        }
    }
    
    async loadData() {
        try {
            Utils.showLoader('Cargando datos del dashboard...');
            
            // Cargar datos del API
            this.data = await API.get('/dashboard/data');
            
            Utils.hideLoader();
        } catch (error) {
            Utils.hideLoader();
            throw error;
        }
    }
    
    updateStats() {
        // Actualizar estadísticas principales
        const stats = this.data.stats || {};
        
        this.updateStatCard('total-jobs', stats.total_jobs || 0, 'Trabajos Totales');
        this.updateStatCard('completed-jobs', stats.completed_jobs || 0, 'Completados');
        this.updateStatCard('pending-jobs', stats.pending_jobs || 0, 'Pendientes');
        this.updateStatCard('total-cost', Utils.formatCurrency(stats.total_cost || 0), 'Costo Total');
        
        // Actualizar porcentajes y tendencias
        this.updateTrends(stats);
    }
    
    updateStatCard(elementId, value, label) {
        const element = document.getElementById(elementId);
        if (element) {
            const valueElement = element.querySelector('.stat-value');
            const labelElement = element.querySelector('.stat-label');
            
            if (valueElement) {
                // Animación de conteo
                this.animateValue(valueElement, 0, value, 1000);
            }
            
            if (labelElement) {
                labelElement.textContent = label;
            }
        }
    }
    
    updateTrends(stats) {
        // Calcular y mostrar tendencias
        const completionRate = stats.total_jobs > 0 ? 
            (stats.completed_jobs / stats.total_jobs * 100).toFixed(1) : 0;
        
        const trendElement = document.getElementById('completion-trend');
        if (trendElement) {
            trendElement.innerHTML = `
                <small class="text-muted">
                    Tasa de completitud: ${completionRate}%
                    <i class="fas fa-arrow-up text-success ms-1"></i>
                </small>
            `;
        }
    }
    
    animateValue(element, start, end, duration) {
        const startTime = performance.now();
        const isNumber = typeof end === 'number';
        
        const animate = (currentTime) => {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            
            if (isNumber) {
                const current = Math.floor(start + (end - start) * progress);
                element.textContent = current.toLocaleString();
            } else {
                element.textContent = end; // Para strings como moneda
            }
            
            if (progress < 1) {
                requestAnimationFrame(animate);
            }
        };
        
        requestAnimationFrame(animate);
    }
    
    createCharts() {
        this.createStatusChart();
        this.createCostChart();
        this.createTimelineChart();
        this.createProgressChart();
    }
    
    createStatusChart() {
        const ctx = document.getElementById('status-chart');
        if (!ctx) return;
        
        const statusData = this.data.status_distribution || {};
        
        this.charts.status = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: Object.keys(statusData),
                datasets: [{
                    data: Object.values(statusData),
                    backgroundColor: [
                        '#28a745', // Completado - Verde
                        '#ffc107', // En progreso - Amarillo
                        '#dc3545', // Pendiente - Rojo
                        '#6c757d'  // Otros - Gris
                    ],
                    borderWidth: 2,
                    borderColor: '#fff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 20,
                            usePointStyle: true
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = ((context.parsed / total) * 100).toFixed(1);
                                return `${context.label}: ${context.parsed} (${percentage}%)`;
                            }
                        }
                    }
                },
                animation: {
                    animateRotate: true,
                    duration: 1000
                }
            }
        });
    }
    
    createCostChart() {
        const ctx = document.getElementById('cost-chart');
        if (!ctx) return;
        
        const costData = this.data.cost_by_job || [];
        
        this.charts.cost = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: costData.map(item => item.descripcion || `Trabajo ${item.id}`),
                datasets: [{
                    label: 'Costo',
                    data: costData.map(item => item.costo || 0),
                    backgroundColor: 'rgba(54, 162, 235, 0.8)',
                    borderColor: 'rgba(54, 162, 235, 1)',
                    borderWidth: 1,
                    borderRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return `Costo: ${Utils.formatCurrency(context.parsed.y)}`;
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return Utils.formatCurrency(value);
                            }
                        }
                    },
                    x: {
                        ticks: {
                            maxRotation: 45,
                            minRotation: 0
                        }
                    }
                },
                animation: {
                    duration: 1000,
                    easing: 'easeOutQuart'
                }
            }
        });
    }
    
    createTimelineChart() {
        const ctx = document.getElementById('timeline-chart');
        if (!ctx) return;
        
        const timelineData = this.data.timeline || [];
        
        this.charts.timeline = new Chart(ctx, {
            type: 'line',
            data: {
                labels: timelineData.map(item => Utils.formatDate(item.fecha)),
                datasets: [{
                    label: 'Trabajos Creados',
                    data: timelineData.map(item => item.count || 0),
                    borderColor: 'rgba(75, 192, 192, 1)',
                    backgroundColor: 'rgba(75, 192, 192, 0.2)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4,
                    pointBackgroundColor: 'rgba(75, 192, 192, 1)',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    pointRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                },
                animation: {
                    duration: 1000,
                    easing: 'easeOutQuart'
                }
            }
        });
    }
    
    createProgressChart() {
        const progressData = this.data.stats || {};
        const total = progressData.total_jobs || 0;
        const completed = progressData.completed_jobs || 0;
        const percentage = total > 0 ? (completed / total * 100) : 0;
        
        const progressElement = document.getElementById('progress-chart');
        if (progressElement) {
            progressElement.innerHTML = `
                <div class="text-center mb-3">
                    <h3 class="mb-0">${percentage.toFixed(1)}%</h3>
                    <small class="text-muted">Progreso General</small>
                </div>
                <div class="progress" style="height: 10px;">
                    <div class="progress-bar bg-success progress-bar-animated" 
                         role="progressbar" 
                         style="width: ${percentage}%" 
                         aria-valuenow="${percentage}" 
                         aria-valuemin="0" 
                         aria-valuemax="100">
                    </div>
                </div>
                <div class="d-flex justify-content-between mt-2">
                    <small class="text-muted">${completed} completados</small>
                    <small class="text-muted">${total - completed} pendientes</small>
                </div>
            `;
        }
    }
    
    setupEventListeners() {
        // Botón de actualizar
        const refreshBtn = document.getElementById('refresh-dashboard');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => this.refresh());
        }
        
        // Filtros de fecha
        const dateFilter = document.getElementById('date-filter');
        if (dateFilter) {
            dateFilter.addEventListener('change', (e) => {
                this.filterByDate(e.target.value);
            });
        }
        
        // Exportar dashboard
        const exportBtn = document.getElementById('export-dashboard');
        if (exportBtn) {
            exportBtn.addEventListener('click', () => this.exportDashboard());
        }
    }
    
    async refresh() {
        try {
            const refreshBtn = document.getElementById('refresh-dashboard');
            if (refreshBtn) {
                refreshBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
                refreshBtn.disabled = true;
            }
            
            await this.loadData();
            this.updateStats();
            this.updateCharts();
            
            Utils.showToast('Dashboard actualizado', 'success');
            
            if (refreshBtn) {
                refreshBtn.innerHTML = '<i class="fas fa-sync-alt"></i>';
                refreshBtn.disabled = false;
            }
            
        } catch (error) {
            console.error('Error refreshing dashboard:', error);
            Utils.showToast('Error al actualizar el dashboard', 'danger');
        }
    }
    
    updateCharts() {
        // Actualizar datos de los gráficos existentes
        Object.keys(this.charts).forEach(chartKey => {
            if (this.charts[chartKey]) {
                this.charts[chartKey].destroy();
            }
        });
        
        this.createCharts();
    }
    
    async filterByDate(period) {
        try {
            Utils.showLoader('Filtrando datos...');
            
            const filteredData = await API.get(`/dashboard/data?period=${period}`);
            this.data = filteredData;
            
            this.updateStats();
            this.updateCharts();
            
            Utils.hideLoader();
            Utils.showToast(`Datos filtrados por ${period}`, 'info');
            
        } catch (error) {
            Utils.hideLoader();
            Utils.showToast('Error al filtrar datos', 'danger');
        }
    }
    
    startAutoRefresh() {
        // Actualizar cada 5 minutos
        this.refreshInterval = setInterval(() => {
            this.refresh();
        }, 5 * 60 * 1000);
    }
    
    stopAutoRefresh() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
            this.refreshInterval = null;
        }
    }
    
    async exportDashboard() {
        try {
            Utils.showLoader('Generando reporte...');
            
            const response = await fetch('/api/dashboard/export', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    format: 'pdf',
                    include_charts: true
                })
            });
            
            if (response.ok) {
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `dashboard_${new Date().toISOString().split('T')[0]}.pdf`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                window.URL.revokeObjectURL(url);
                
                Utils.showToast('Reporte exportado correctamente', 'success');
            } else {
                throw new Error('Error en la exportación');
            }
            
            Utils.hideLoader();
            
        } catch (error) {
            Utils.hideLoader();
            Utils.showToast('Error al exportar el reporte', 'danger');
        }
    }
    
    destroy() {
        // Limpiar recursos
        this.stopAutoRefresh();
        
        Object.keys(this.charts).forEach(chartKey => {
            if (this.charts[chartKey]) {
                this.charts[chartKey].destroy();
            }
        });
    }
}

// Funciones auxiliares para el dashboard
const DashboardUtils = {
    // Crear widget personalizado
    createWidget: function(title, content, icon = 'fas fa-chart-bar') {
        return `
            <div class="card dashboard-widget">
                <div class="card-body">
                    <div class="d-flex align-items-center">
                        <div class="widget-icon">
                            <i class="${icon}"></i>
                        </div>
                        <div class="ms-3">
                            <h6 class="card-title mb-1">${title}</h6>
                            <div class="widget-content">${content}</div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    },
    
    // Formatear métricas
    formatMetric: function(value, type = 'number') {
        switch (type) {
            case 'currency':
                return Utils.formatCurrency(value);
            case 'percentage':
                return `${value.toFixed(1)}%`;
            case 'duration':
                return this.formatDuration(value);
            default:
                return value.toLocaleString();
        }
    },
    
    formatDuration: function(hours) {
        if (hours < 24) {
            return `${hours.toFixed(1)} horas`;
        } else {
            const days = Math.floor(hours / 24);
            const remainingHours = hours % 24;
            return `${days} días ${remainingHours.toFixed(1)} horas`;
        }
    }
};

// Inicializar dashboard cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    // Solo inicializar si estamos en la página del dashboard
    if (document.getElementById('dashboard-container') || document.querySelector('.dashboard-stats')) {
        window.dashboard = new Dashboard();
    }
});

// Limpiar recursos cuando se sale de la página
window.addEventListener('beforeunload', function() {
    if (window.dashboard) {
        window.dashboard.destroy();
    }
});

// Exportar para uso global
window.Dashboard = Dashboard;
window.DashboardUtils = DashboardUtils;