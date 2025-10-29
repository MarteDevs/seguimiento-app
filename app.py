#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Aplicación web para gestión de trabajos de campo
Sistema de seguimiento y análisis de costos de trabajos mineros
"""

import os
import json
from datetime import datetime
from pathlib import Path
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
import plotly
import plotly.graph_objs as go
import plotly.express as px
import pandas as pd

from app.etl_processor import ETLProcessor

# Configuración de la aplicación
app = Flask(__name__)
app.config['SECRET_KEY'] = 'tu_clave_secreta_aqui'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Asegurar que existe la carpeta de uploads
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Inicializar el procesador ETL
# Usar la base de datos ubicada en el directorio 'db'
etl_processor = ETLProcessor(db_path=os.path.join('db', 'trabajos_campo_setiembre.db'))

def allowed_file(filename):
    """Verifica si el archivo tiene una extensión permitida"""
    ALLOWED_EXTENSIONS = {'xlsx', 'xls'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Página principal con dashboard"""
    try:
        dashboard_data = etl_processor.get_dashboard_data()
        jobs = etl_processor.get_all_jobs()

        # Construir 'stats' esperado por la plantilla
        summary = dashboard_data.get('summary', {})
        total_trabajos = summary.get('total_trabajos') or 0
        total_costo = summary.get('costo_total_general') or 0
        stats = {
            'total_jobs': int(total_trabajos or 0),
            'completed_jobs': 0,  # No existe estado en la BD actual
            'pending_jobs': int(total_trabajos or 0),
            'total_cost': float(total_costo or 0)
        }

        # Adaptar trabajos recientes al formato esperado por la plantilla
        recent_jobs = []
        for job in jobs[:10]:
            fecha_dt = None
            try:
                if job.get('fecha'):
                    fecha_dt = datetime.fromisoformat(str(job.get('fecha')))
            except Exception:
                fecha_dt = None
            recent_jobs.append({
                'id': job.get('id'),
                'descripcion': job.get('trabajo'),
                'estado': 'Pendiente',
                'costo_total': job.get('costo_total') or 0,
                'fecha_inicio': fecha_dt
            })

        # Crear gráficos (para uso futuro si se requieren en server-side)
        charts = create_dashboard_charts(dashboard_data)

        return render_template('index.html', 
                             stats=stats,
                             recent_jobs=recent_jobs,
                             charts=charts)
    except Exception as e:
        flash(f'Error cargando dashboard: {str(e)}', 'error')
        return render_template('index.html', 
                             stats={'total_jobs': 0, 'completed_jobs': 0, 'pending_jobs': 0, 'total_cost': 0}, 
                             recent_jobs=[], 
                             charts={})

@app.route('/upload', methods=['GET', 'POST'])
def upload_file():
    """Maneja la carga y procesamiento de archivos Excel"""
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No se seleccionó ningún archivo', 'error')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No se seleccionó ningún archivo', 'error')
            return redirect(request.url)
        
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{timestamp}_{filename}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            
            try:
                file.save(filepath)
                
                # Procesar el archivo Excel
                results = etl_processor.process_excel_file(filepath)
                
                if results:
                    flash(f'Archivo procesado exitosamente. {len(results)} trabajos agregados.', 'success')
                    return redirect(url_for('jobs_list'))
                else:
                    flash('No se encontraron trabajos válidos en el archivo.', 'warning')
                    
            except Exception as e:
                flash(f'Error procesando archivo: {str(e)}', 'error')
            finally:
                # Limpiar archivo temporal
                if os.path.exists(filepath):
                    os.remove(filepath)
        else:
            flash('Tipo de archivo no permitido. Solo se aceptan archivos .xlsx y .xls', 'error')
    
    return render_template('upload.html')

@app.route('/jobs')
def jobs_list():
    """Lista todos los trabajos"""
    try:
        jobs = etl_processor.get_all_jobs()
        return render_template('jobs_list.html', jobs=jobs)
    except Exception as e:
        flash(f'Error cargando trabajos: {str(e)}', 'error')
        return render_template('jobs_list.html', jobs=[])

@app.route('/job/<int:job_id>')
def job_detail(job_id):
    """Muestra los detalles de un trabajo específico"""
    try:
        job_details = etl_processor.get_job_details(job_id)
        
        # Crear gráficos específicos del trabajo
        charts = create_job_charts(job_details)
        # Mapear datos al objeto 'job' esperado por la plantilla
        ji = job_details.get('job_info', {})
        fecha_inicio = None
        try:
            if ji.get('fecha'):
                fecha_inicio = datetime.fromisoformat(str(ji.get('fecha')))
        except Exception:
            fecha_inicio = None

        job = {
            'id': ji.get('id'),
            'estado': 'Pendiente',
            'descripcion': ji.get('trabajo'),
            'fecha_inicio': fecha_inicio,
            'fecha_fin': None,
            'ubicacion': ji.get('mina'),
            'costo_total': ji.get('costo_total') or 0
        }

        # Calcular prev/next y relacionados de forma simple
        all_jobs = etl_processor.get_all_jobs()
        # Ordenar por id
        try:
            all_jobs_sorted = sorted(all_jobs, key=lambda x: x.get('id'))
        except Exception:
            all_jobs_sorted = all_jobs
        ids = [j.get('id') for j in all_jobs_sorted]
        idx = ids.index(job_id) if job_id in ids else -1
        prev_job = {'id': ids[idx-1]} if idx > 0 else None
        next_job = {'id': ids[idx+1]} if idx >= 0 and idx+1 < len(ids) else None

        # Trabajos relacionados: mismos campos básicos
        related_jobs = []
        for j in all_jobs_sorted:
            if j.get('id') == job_id:
                continue
            related_jobs.append({
                'id': j.get('id'),
                'descripcion': j.get('trabajo')
            })
            if len(related_jobs) >= 5:
                break

        # Estadísticas del trabajo: ranking y progreso ficticio
        try:
            df_jobs = pd.DataFrame(all_jobs_sorted)
            df_jobs['costo_total'] = pd.to_numeric(df_jobs['costo_total'], errors='coerce').fillna(0)
            df_jobs = df_jobs.sort_values('costo_total', ascending=False).reset_index(drop=True)
            rank = None
            if job_id in df_jobs['id'].tolist():
                rank = df_jobs.index[df_jobs['id'] == job_id].tolist()[0] + 1
        except Exception:
            rank = None

        job_stats = {
            'rank': rank,
            'completion_percentage': 0
        }

        return render_template('job_detail.html', 
                             job=job,
                             charts=charts,
                             related_jobs=related_jobs,
                             job_stats=job_stats,
                             prev_job=prev_job,
                             next_job=next_job)
    except Exception as e:
        flash(f'Error cargando detalles del trabajo: {str(e)}', 'error')
        return redirect(url_for('jobs_list'))

@app.route('/api/dashboard-data')
def api_dashboard_data():
    """API endpoint para datos del dashboard"""
    try:
        dashboard_data = etl_processor.get_dashboard_data()
        jobs = etl_processor.get_all_jobs()

        # Stats
        summary = dashboard_data.get('summary', {})
        total_trabajos = summary.get('total_trabajos') or 0
        total_costo = summary.get('costo_total_general') or 0
        stats = {
            'total_jobs': int(total_trabajos or 0),
            'completed_jobs': 0,
            'pending_jobs': int(total_trabajos or 0),
            'total_cost': float(total_costo or 0)
        }

        # Charts
        df = pd.DataFrame(jobs)
        charts = {
            'status_distribution': [],
            'cost_by_job': [],
            'timeline_data': []
        }

        # Status distribution (sin campo estado, marcar como 'Pendiente')
        charts['status_distribution'] = [{ 'status': 'Pendiente', 'count': int(len(df)) }]

        # Cost by job
        if not df.empty:
            charts['cost_by_job'] = [
                { 'job_id': int(row['id']), 'cost': float(row['costo_total'] or 0) }
                for _, row in df.iterrows()
            ]

            # Timeline cumulative jobs por fecha
            if 'fecha' in df.columns:
                df['fecha'] = pd.to_datetime(df['fecha'], errors='coerce')
                ts = df['fecha'].dropna().dt.date.value_counts().sort_index()
                cum = ts.cumsum()
                charts['timeline_data'] = [
                    { 'date': d.isoformat(), 'cumulative_jobs': int(cum.loc[d]) }
                    for d in cum.index
                ]

        return jsonify({ 'stats': stats, 'charts': charts })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/jobs')
def api_jobs():
    """API endpoint para lista de trabajos"""
    try:
        jobs = etl_processor.get_all_jobs()
        return jsonify(jobs)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/job/<int:job_id>')
def api_job_detail(job_id):
    """API endpoint para detalles de un trabajo"""
    try:
        job_details = etl_processor.get_job_details(job_id)
        return jsonify(job_details)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/job-data/<int:job_id>')
def api_job_data(job_id):
    """API para datos analíticos del trabajo usado por la vista de detalle"""
    try:
        job_details = etl_processor.get_job_details(job_id)
        ji = job_details.get('job_info', {})
        all_jobs = etl_processor.get_all_jobs()

        # Progreso ficticio basado en estado (no hay estado en BD, usar 0)
        progress = {
            'completed': 0,
            'remaining': 1,
            'percentage': 0
        }

        # Comparación de costos
        df = pd.DataFrame(all_jobs)
        current = float(ji.get('costo_total') or 0)
        average = float(df['costo_total'].astype(float).mean()) if not df.empty else 0.0
        maximum = float(df['costo_total'].astype(float).max()) if not df.empty else current
        cost_comparison = {
            'average': average,
            'current': current,
            'maximum': maximum
        }

        return jsonify({
            'progress': progress,
            'cost_comparison': cost_comparison
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def create_dashboard_charts(dashboard_data):
    """Crea gráficos para el dashboard"""
    charts = {}
    
    try:
        # Gráfico de costos por mina
        if dashboard_data.get('costos_por_mina'):
            mina_data = dashboard_data['costos_por_mina']
            fig_mina = px.bar(
                x=[item['mina'] for item in mina_data],
                y=[item['costo_total'] for item in mina_data],
                title='Costos Totales por Mina',
                labels={'x': 'Mina', 'y': 'Costo Total (S/)'}
            )
            fig_mina.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
            )
            charts['costos_mina'] = json.dumps(fig_mina, cls=plotly.utils.PlotlyJSONEncoder)
        
        # Gráfico de evolución mensual
        if dashboard_data.get('datos_mensuales'):
            monthly_data = dashboard_data['datos_mensuales']
            fig_monthly = px.line(
                x=[item['mes'] for item in monthly_data],
                y=[item['costo_total'] for item in monthly_data],
                title='Evolución de Costos Mensuales',
                labels={'x': 'Mes', 'y': 'Costo Total (S/)'}
            )
            fig_monthly.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
            )
            charts['evolucion_mensual'] = json.dumps(fig_monthly, cls=plotly.utils.PlotlyJSONEncoder)
        
        # Gráfico de trabajos por mina
        if dashboard_data.get('costos_por_mina'):
            mina_data = dashboard_data['costos_por_mina']
            fig_trabajos = px.pie(
                values=[item['trabajos'] for item in mina_data],
                names=[item['mina'] for item in mina_data],
                title='Distribución de Trabajos por Mina'
            )
            fig_trabajos.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
            )
            charts['trabajos_mina'] = json.dumps(fig_trabajos, cls=plotly.utils.PlotlyJSONEncoder)
            
    except Exception as e:
        print(f"Error creando gráficos del dashboard: {str(e)}")
    
    return charts

def create_job_charts(job_details):
    """Crea gráficos específicos para un trabajo"""
    charts = {}
    
    try:
        # Gráfico de costos por sección
        if job_details.get('line_items'):
            items = job_details['line_items']
            df_items = pd.DataFrame(items)
            
            if not df_items.empty and 'section' in df_items.columns and 'total' in df_items.columns:
                section_costs = df_items.groupby('section')['total'].sum().reset_index()
                
                fig_sections = px.bar(
                    section_costs,
                    x='section',
                    y='total',
                    title='Costos por Sección',
                    labels={'section': 'Sección', 'total': 'Costo Total (S/)'}
                )
                fig_sections.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                )
                charts['costos_seccion'] = json.dumps(fig_sections, cls=plotly.utils.PlotlyJSONEncoder)
        
        # Gráfico de resumen de costos
        if job_details.get('resumen_costos'):
            resumen = job_details['resumen_costos']
            cost_items = [item for item in resumen if 'total' in item['clave'].lower()]
            
            if cost_items:
                fig_resumen = px.pie(
                    values=[item['valor'] for item in cost_items],
                    names=[item['clave'] for item in cost_items],
                    title='Distribución de Costos Principales'
                )
                fig_resumen.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                )
                charts['resumen_costos'] = json.dumps(fig_resumen, cls=plotly.utils.PlotlyJSONEncoder)
                
    except Exception as e:
        print(f"Error creando gráficos del trabajo: {str(e)}")
    
    return charts

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)