# Sistema de Gestión de Trabajos de Campo

Una aplicación web moderna para gestionar y hacer seguimiento de trabajos de campo, desarrollada con Flask y tecnologías web modernas.

## 🚀 Características

- **Carga de Archivos Excel**: Interfaz drag & drop para subir archivos Excel con validación automática
- **Dashboard Interactivo**: Visualización de estadísticas y métricas en tiempo real
- **Gestión de Trabajos**: Lista completa de trabajos con filtros, búsqueda y ordenamiento
- **Gráficos Dinámicos**: Visualizaciones interactivas con Chart.js y Plotly
- **Diseño Responsivo**: Interfaz moderna que se adapta a cualquier dispositivo
- **API RESTful**: Backend robusto para todas las operaciones

## 📋 Requisitos

- Python 3.8+
- SQLite (incluido con Python)
- Navegador web moderno

## 🛠️ Instalación

1. **Clonar o descargar el proyecto**
   ```bash
   cd d:\Portafolio\TAREADOR_TALLER
   ```

2. **Crear entorno virtual**
   ```bash
   python -m venv venv
   ```

3. **Activar entorno virtual**
   ```bash
   # Windows
   venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   ```

4. **Instalar dependencias**
   ```bash
   pip install -r requirements.txt
   ```

## 🚀 Uso

1. **Iniciar la aplicación**
   ```bash
   python app.py
   ```

2. **Abrir en el navegador**
   ```
   http://localhost:5000
   ```

## 📁 Estructura del Proyecto

```
TAREADOR_TALLER/
├── app/
│   ├── __init__.py
│   └── etl_processor.py      # Procesador ETL mejorado
├── static/
│   ├── css/
│   │   └── custom.css        # Estilos personalizados
│   └── js/
│       ├── app.js           # Funcionalidades generales
│       ├── dashboard.js     # Dashboard interactivo
│       └── upload.js        # Carga de archivos
├── templates/
│   ├── base.html           # Plantilla base
│   ├── index.html          # Dashboard principal
│   ├── upload.html         # Página de carga
│   ├── jobs_list.html      # Lista de trabajos
│   └── job_detail.html     # Detalle de trabajo
├── uploads/                # Archivos subidos
├── app.py                  # Aplicación principal
├── etl_trabajos_sqlite.py  # ETL original
├── trabajos_campo_setiembre.db  # Base de datos
└── requirements.txt        # Dependencias
```

## 🎯 Funcionalidades Principales

### Dashboard
- Estadísticas generales (trabajos totales, completados, pendientes, costos)
- Gráficos de distribución por estado
- Análisis de costos por trabajo
- Timeline de creación de trabajos
- Indicadores de progreso

### Carga de Archivos
- Drag & drop para archivos Excel
- Validación automática de formato y tamaño
- Barra de progreso en tiempo real
- Procesamiento automático con ETL
- Feedback inmediato de resultados

### Gestión de Trabajos
- Lista completa con paginación
- Filtros por estado, fecha y costo
- Búsqueda en tiempo real
- Ordenamiento por columnas
- Acciones masivas (completar, eliminar)

### Detalles de Trabajo
- Información completa del trabajo
- Gráficos específicos del trabajo
- Historial de cambios
- Acciones rápidas (editar, duplicar, exportar)
- Navegación entre trabajos

## 🔧 API Endpoints

### Dashboard
- `GET /api/dashboard/data` - Datos del dashboard
- `POST /api/dashboard/export` - Exportar reporte

### Trabajos
- `GET /api/jobs` - Lista de trabajos
- `GET /api/jobs/<id>` - Detalle de trabajo
- `POST /api/jobs/update-status` - Actualizar estado
- `POST /api/jobs/delete` - Eliminar trabajo
- `GET /api/jobs/<id>/export` - Exportar trabajo

### Archivos
- `POST /api/upload` - Subir archivo Excel

## 🎨 Tecnologías Utilizadas

### Backend
- **Flask 3.0+**: Framework web
- **Pandas**: Procesamiento de datos
- **OpenPyXL**: Lectura de archivos Excel
- **SQLite**: Base de datos

### Frontend
- **Bootstrap 5**: Framework CSS
- **Chart.js**: Gráficos interactivos
- **Plotly.js**: Visualizaciones avanzadas
- **Font Awesome**: Iconografía
- **JavaScript ES6+**: Funcionalidades dinámicas

## 📊 Base de Datos

La aplicación utiliza SQLite con la siguiente estructura:

```sql
CREATE TABLE trabajos_campo (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    descripcion TEXT,
    fecha_inicio DATE,
    fecha_fin DATE,
    costo REAL,
    ubicacion TEXT,
    estado TEXT DEFAULT 'Pendiente',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## 🔄 Proceso ETL

El sistema incluye un procesador ETL que:

1. **Extrae** datos de archivos Excel
2. **Transforma** y valida la información
3. **Carga** los datos en la base de datos SQLite
4. **Reporta** estadísticas del procesamiento

### Formato de Excel Esperado

| Columna | Descripción | Tipo |
|---------|-------------|------|
| Descripción | Descripción del trabajo | Texto |
| Fecha Inicio | Fecha de inicio | Fecha |
| Fecha Fin | Fecha de finalización | Fecha |
| Costo | Costo del trabajo | Número |
| Ubicación | Ubicación del trabajo | Texto |

## 🚀 Características Avanzadas

### Responsive Design
- Diseño adaptativo para móviles, tablets y desktop
- Navegación optimizada para touch
- Gráficos que se ajustan al tamaño de pantalla

### Validaciones
- Validación de archivos Excel (formato y tamaño)
- Validación de datos antes de insertar
- Manejo de errores con mensajes informativos

### Performance
- Carga asíncrona de datos
- Paginación eficiente
- Caché de consultas frecuentes
- Optimización de gráficos

### UX/UI
- Animaciones suaves
- Feedback visual inmediato
- Tooltips informativos
- Estados de carga
- Notificaciones toast

## 🔧 Configuración Avanzada

### Variables de Entorno
```bash
FLASK_ENV=development
FLASK_DEBUG=True
DATABASE_URL=sqlite:///trabajos_campo_setiembre.db
UPLOAD_FOLDER=uploads
MAX_CONTENT_LENGTH=16777216  # 16MB
```

### Personalización
- Modificar colores en `static/css/custom.css`
- Ajustar configuración de gráficos en `static/js/dashboard.js`
- Personalizar validaciones en `app/etl_processor.py`

## 🐛 Solución de Problemas

### Error de dependencias
```bash
pip install --upgrade pip
pip install -r requirements.txt --force-reinstall
```

### Error de base de datos
```bash
# Verificar que el archivo .db existe
# Ejecutar el ETL original para crear datos de prueba
python etl_trabajos_sqlite.py
```

### Error de puertos
```bash
# Cambiar puerto en app.py
app.run(host='0.0.0.0', port=5001, debug=True)
```

## 📈 Próximas Mejoras

- [ ] Autenticación de usuarios
- [ ] Roles y permisos
- [ ] Notificaciones por email
- [ ] Exportación a múltiples formatos
- [ ] API REST completa
- [ ] Integración con calendarios
- [ ] Reportes automáticos
- [ ] Backup automático de datos

## 🤝 Contribución

1. Fork el proyecto
2. Crear una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abrir un Pull Request

## 📝 Licencia

Este proyecto está bajo la Licencia MIT - ver el archivo [LICENSE](LICENSE) para detalles.

## 👨‍💻 Autor

Desarrollado con ❤️ para la gestión eficiente de trabajos de campo.

---

**¿Necesitas ayuda?** Abre un issue en el repositorio o contacta al desarrollador.