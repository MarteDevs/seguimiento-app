# -*- coding: utf-8 -*-
"""
Módulo ETL mejorado para la aplicación web de gestión de trabajos de campo
Basado en el ETL original pero adaptado para uso en aplicación web
"""
import os, re, json, sqlite3, math
from pathlib import Path
from datetime import datetime
import pandas as pd

class ETLProcessor:
    def __init__(self, db_path="trabajos_campo_setiembre.db"):
        self.db_path = db_path
        self.ensure_db()
    
    def ensure_db(self):
        """Asegura que la base de datos existe y tiene las tablas necesarias"""
        conn = sqlite3.connect(self.db_path)
        self.init_db(conn)
        conn.close()
    
    def to_str(self, x):
        if pd.isna(x): 
            return None
        return str(x).strip()

    def to_float(self, x):
        try:
            if pd.isna(x): return None
            return float(x)
        except Exception:
            return None

    def read_sheet(self, excel_path, sheet_name):
        return pd.read_excel(excel_path, sheet_name=sheet_name, header=None)

    def find_sections(self, df):
        anchors = []
        for idx, val in df[0].items():
            s = self.to_str(val)
            if s and re.match(r"^\d+\.-?$|^\d+-$", s):
                anchors.append((idx, s))
        return anchors

    def extract_header_info(self, df):
        fecha = df.iat[0,2] if len(df.columns)>2 else None
        mina = self.to_str(df.iat[1,3]) if len(df.columns)>3 else None
        trabajo = self.to_str(df.iat[4,0])
        if hasattr(fecha, "date"):
            fecha = fecha.date().isoformat()
        return fecha, mina, trabajo

    def extract_trabajos_realizados(self, df):
        rows = []
        for r in range(5,8):
            actividad = self.to_str(df.iat[r,0])
            if actividad:
                dias = self.to_float(df.iat[r,3])
                unidad = self.to_str(df.iat[r,4])
                actividad = re.sub(r"^\d+\-\s*", "", actividad).strip("- ").strip()
                rows.append({"item": r-4, "actividad": actividad or None, "dias": dias, "unidad": unidad})
        params = {}
        for r in [9,10,11]:
            label = self.to_str(df.iat[r,0]) or ""
            value = self.to_float(df.iat[r,3])
            if "Total de dias" in label:
                params["total_dias_trabajados"] = value
            elif "Trabajadores" in label:
                params["trabajadores_por_dia"] = value
            elif "Tareas" in label:
                params["tareas_por_dia"] = value
        return rows, params

    def normalize_line_item(self, row, section, subgroup=None):
        return {
            "section": section,
            "subgroup": subgroup,
            "codigo": self.to_str(row.get(0)),
            "descripcion": self.to_str(row.get(1)),
            "unidad": self.to_str(row.get(3)),
            "cantidad": self.to_float(row.get(4)),
            "precio_unitario": self.to_float(row.get(5)),
            "dias": self.to_float(row.get(6)),
            "importe": self.to_float(row.get(7)),
            "total": self.to_float(row.get(8)),
        }

    def parse_section_1_mano_de_obra(self, df, start, end):
        items, resumen = [], {}
        i, subgroup = start, None
        while i <= end:
            val0, val1 = self.to_str(df.iat[i,0]), self.to_str(df.iat[i,1])
            if val0 and re.match(r"^1\.\d\.$", val0):
                subgroup = f"{val0} {val1}"; i += 1; continue
            if val0 == "DESCRIPCION":
                i += 1; continue
            if val1 in ("TOTAL MANO DE OBRA",):
                resumen["TOTAL MANO DE OBRA"] = self.to_float(df.iat[i,8]); i += 1; continue
            if val1 in ("Alimentación","Leyes Sociales 104.08%","Leyes Sociales 65.33%","Cantidad de Personal","TOTAL"):
                row = {0: None, 1: val1, 3: self.to_str(df.iat[i,3]), 4: self.to_float(df.iat[i,4]), 5: self.to_float(df.iat[i,5]), 6: self.to_float(df.iat[i,6]), 7: self.to_float(df.iat[i,7]), 8: self.to_float(df.iat[i,8])}
                items.append(self.normalize_line_item(row, "mano_obra", subgroup)); i += 1; continue
            if val1 and val1 not in ("MANO DE OBRA","SUPERVISION"):
                row = {0: df.iat[i,0], 1: df.iat[i,1], 3: df.iat[i,3], 4: df.iat[i,4], 5: df.iat[i,5], 6: df.iat[i,6], 7: df.iat[i,7], 8: df.iat[i,8]}
                items.append(self.normalize_line_item(row, "mano_obra", subgroup))
            i += 1
        return items, resumen

    def parse_generic_table(self, df, start, end, section_name):
        items = []
        for i in range(start, end+1):
            if self.to_str(df.iat[i,0]) == "DESCRIPCION":
                hdr = i
                for r in range(hdr+1, end+1):
                    desc = self.to_str(df.iat[r,1])
                    if not desc: 
                        continue
                    row = {0: df.iat[r,0], 1: df.iat[r,1], 3: df.iat[r,3], 4: df.iat[r,4], 5: df.iat[r,5], 6: df.iat[r,6], 7: df.iat[r,7], 8: df.iat[r,8]}
                    items.append(self.normalize_line_item(row, section_name))
                break
        return items

    def parse_materias(self, df, start, end):
        items = []
        for i in range(start, end+1):
            if self.to_str(df.iat[i,0]) == "DESCRIPCION":
                hdr = i
                for r in range(hdr+1, end+1):
                    if self.to_str(df.iat[r,0]) and re.match(r"^7\.-$", self.to_str(df.iat[r,0])):
                        break
                    desc = self.to_str(df.iat[r,1])
                    if not desc: 
                        continue
                    row = {0: df.iat[r,0], 1: df.iat[r,1], 3: df.iat[r,3], 4: self.to_str(df.iat[r,4]), 5: df.iat[r,5], 6: df.iat[r,6], 7: df.iat[r,7], 8: df.iat[r,8]}
                    items.append(self.normalize_line_item(row, "materiales"))
                break
        return items

    def parse_costos_indirectos(self, df, start, end):
        resumen = {}
        for i in range(start, end+1):
            label = self.to_str(df.iat[i,1]) or ""
            if "Utilidad" in label:
                resumen["utilidad_pct"] = self.to_float(df.iat[i,3])
                resumen["utilidad_monto"] = self.to_float(df.iat[i,8])
            elif "otros" in label.lower():
                resumen["otros_pct"] = self.to_float(df.iat[i,3])
                resumen["otros_monto"] = self.to_float(df.iat[i,8])
            elif "SUBTOTAL" in label:
                resumen["subtotal_indirectos"] = self.to_float(df.iat[i,8])
        return resumen

    def build_job_package(self, df, sheet_name):
        fecha, mina, trabajo = self.extract_header_info(df)
        trabajos_realizados, parametros = self.extract_trabajos_realizados(df)
        anchors = []
        for idx, val in df[0].items():
            s = self.to_str(val)
            if s and re.match(r"^\d+\.-?$|^\d+-$", s):
                anchors.append((idx, s))
        sec_map = {int(re.match(r"^(\d+)", s).group(1)): idx for idx, s in anchors}
        sorted_nums = sorted(sec_map.keys())
        ranges = {n: (sec_map[n], (sec_map.get(sorted_nums[i+1]) - 1) if i+1 < len(sorted_nums) else (len(df)-1))
                  for i, n in enumerate(sorted_nums)}
        items_all, resumen = [], {}
        if 1 in ranges:
            items_mo, res_mo = self.parse_section_1_mano_de_obra(df, *ranges[1]); items_all.extend(items_mo); resumen.update(res_mo)
        for n, name in [(2,"local"),(3,"vigilancia"),(4,"energia"),(5,"herramientas_fijo")]:
            if n in ranges: items_all.extend(self.parse_generic_table(df, *ranges[n], section_name=name))
        if 5 in ranges:
            for i in range(ranges[5][0], ranges[5][1]+1):
                if self.to_str(df.iat[i,8]) and self.to_str(df.iat[i,7]) and "TOTAL COSTO FIJO" in self.to_str(df.iat[i,7]): resumen["total_costo_fijo"] = self.to_float(df.iat[i,8]); break
        if 6 in ranges:
            items_all.extend(self.parse_materias(df, *ranges[6]))
            tot = None
            for i in range(ranges[6][0], ranges[6][1]+1):
                val = self.to_float(df.iat[i,8]); 
                if val: tot = val
            resumen["total_materiales"] = tot
        if 7 in ranges:
            items_all.extend(self.parse_generic_table(df, *ranges[7], section_name="implementos_seguridad"))
            for i in range(ranges[7][0], ranges[7][1]+1):
                if self.to_str(df.iat[i,1]) and "TOTAL IMPLEMENTOS" in self.to_str(df.iat[i,1]): resumen["total_implementos_seg"] = self.to_float(df.iat[i,8]); break
        for n, name in [(8,"petroleo"),(9,"gasolina"),(10,"topico"),(11,"equipos_variable")]:
            if n in ranges: items_all.extend(self.parse_generic_table(df, *ranges[n], section_name=name))
        if 11 in ranges:
            for i in range(ranges[11][0], ranges[11][1]+1):
                if self.to_str(df.iat[i,7]) and "TOTAL COSTO VARIABLE" in self.to_str(df.iat[i,7]): resumen["total_costo_variable"] = self.to_float(df.iat[i,8]); break
        if 12 in ranges:
            for i in range(ranges[12][0], ranges[12][1]+1):
                if self.to_str(df.iat[i,1]) and "TOTAL COSTO DIRECTO" in self.to_str(df.iat[i,1]): resumen["total_costo_directo"] = self.to_float(df.iat[i,8]); break
        if 13 in ranges: resumen.update(self.parse_costos_indirectos(df, *ranges[13]))
        for i in range(len(df)-1, -1, -1):
            if self.to_str(df.iat[i,0]) and "COSTO TOTAL" in self.to_str(df.iat[i,0]):
                resumen["costo_total"] = self.to_float(df.iat[i,8]); resumen["precio_unitario"] = self.to_float(df.iat[i,9]); break
        job = {"sheet_name": sheet_name, "fecha": fecha, "mina": mina, "trabajo": trabajo,
               "parametros": parametros, "trabajos_realizados": trabajos_realizados, "resumen": resumen}
        return job, pd.DataFrame(items_all)

    def init_db(self, conn):
        cur = conn.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sheet_name TEXT, fecha TEXT, mina TEXT, trabajo TEXT,
            total_costo_directo REAL, costo_total REAL, utilidad_pct REAL, otros_pct REAL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS parametros (
            job_id INTEGER, total_dias_trabajados REAL, trabajadores_por_dia REAL, tareas_por_dia REAL,
            FOREIGN KEY(job_id) REFERENCES jobs(id)
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS trabajos_realizados (
            job_id INTEGER, item INTEGER, actividad TEXT, dias REAL, unidad TEXT,
            FOREIGN KEY(job_id) REFERENCES jobs(id)
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS line_items (
            job_id INTEGER, section TEXT, subgroup TEXT, codigo TEXT, descripcion TEXT,
            unidad TEXT, cantidad REAL, precio_unitario REAL, dias REAL,
            importe REAL, total REAL,
            FOREIGN KEY(job_id) REFERENCES jobs(id)
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS resumen_costos (
            job_id INTEGER, clave TEXT, valor REAL,
            FOREIGN KEY(job_id) REFERENCES jobs(id)
        )""")
        conn.commit()

    def load_to_sqlite(self, job, items_df):
        conn = sqlite3.connect(self.db_path)
        self.init_db(conn)
        cur = conn.cursor()
        res = job.get("resumen", {})
        cur.execute("""INSERT INTO jobs (sheet_name, fecha, mina, trabajo, total_costo_directo, costo_total, utilidad_pct, otros_pct)
                       VALUES (?,?,?,?,?,?,?,?)""",
                    (job["sheet_name"], job["fecha"], job["mina"], job["trabajo"],
                     res.get("total_costo_directo"), res.get("costo_total"), res.get("utilidad_pct"), res.get("otros_pct")))
        job_id = cur.lastrowid
        p = job.get("parametros", {})
        cur.execute("INSERT INTO parametros (job_id, total_dias_trabajados, trabajadores_por_dia, tareas_por_dia) VALUES (?,?,?,?)",
                    (job_id, p.get("total_dias_trabajados"), p.get("trabajadores_por_dia"), p.get("tareas_por_dia")))
        for tr in job.get("trabajos_realizados", []):
            cur.execute("INSERT INTO trabajos_realizados (job_id, item, actividad, dias, unidad) VALUES (?,?,?,?,?)",
                        (job_id, tr.get("item"), tr.get("actividad"), tr.get("dias"), tr.get("unidad")))
        items_df = items_df.copy()
        items_df.insert(0, "job_id", job_id)
        items_df.to_sql("line_items", conn, if_exists="append", index=False)
        for k, v in res.items():
            cur.execute("INSERT INTO resumen_costos (job_id, clave, valor) VALUES (?,?,?)", (job_id, k, v))
        conn.commit()
        conn.close()
        return job_id

    def process_excel_file(self, excel_path):
        """Procesa un archivo Excel y retorna información de los trabajos procesados"""
        results = []
        xl = pd.ExcelFile(excel_path)
        for sheet in xl.sheet_names:
            try:
                df = self.read_sheet(excel_path, sheet)
                if self.to_str(df.iat[3,0]) != "TRABAJOS  REALIZADOS":
                    continue
                job, items = self.build_job_package(df, sheet)
                job_id = self.load_to_sqlite(job, items)
                results.append({
                    'job_id': job_id,
                    'sheet_name': sheet,
                    'trabajo': job['trabajo'],
                    'mina': job['mina'],
                    'fecha': job['fecha'],
                    'costo_total': job['resumen'].get('costo_total', 0)
                })
            except Exception as e:
                print(f"Error procesando hoja {sheet}: {str(e)}")
                continue
        return results

    def get_all_jobs(self):
        """Obtiene todos los trabajos de la base de datos"""
        conn = sqlite3.connect(self.db_path)
        query = """
        SELECT j.id, j.sheet_name, j.fecha, j.mina, j.trabajo, 
               j.total_costo_directo, j.costo_total, j.utilidad_pct, j.otros_pct, j.created_at
        FROM jobs j
        ORDER BY j.created_at DESC
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df.to_dict('records')

    def get_job_details(self, job_id):
        """Obtiene los detalles completos de un trabajo específico"""
        conn = sqlite3.connect(self.db_path)
        
        # Información básica del trabajo
        job_query = """
        SELECT * FROM jobs WHERE id = ?
        """
        job_info = pd.read_sql_query(job_query, conn, params=[job_id])
        
        # Parámetros
        params_query = """
        SELECT * FROM parametros WHERE job_id = ?
        """
        params = pd.read_sql_query(params_query, conn, params=[job_id])
        
        # Trabajos realizados
        trabajos_query = """
        SELECT * FROM trabajos_realizados WHERE job_id = ?
        """
        trabajos = pd.read_sql_query(trabajos_query, conn, params=[job_id])
        
        # Items de línea
        items_query = """
        SELECT * FROM line_items WHERE job_id = ?
        """
        items = pd.read_sql_query(items_query, conn, params=[job_id])
        
        # Resumen de costos
        resumen_query = """
        SELECT * FROM resumen_costos WHERE job_id = ?
        """
        resumen = pd.read_sql_query(resumen_query, conn, params=[job_id])
        
        conn.close()
        
        return {
            'job_info': job_info.to_dict('records')[0] if not job_info.empty else {},
            'parametros': params.to_dict('records'),
            'trabajos_realizados': trabajos.to_dict('records'),
            'line_items': items.to_dict('records'),
            'resumen_costos': resumen.to_dict('records')
        }

    def get_dashboard_data(self):
        """Obtiene datos para el dashboard"""
        conn = sqlite3.connect(self.db_path)
        
        # Resumen general
        summary_query = """
        SELECT 
            COUNT(*) as total_trabajos,
            SUM(costo_total) as costo_total_general,
            AVG(costo_total) as costo_promedio,
            MIN(fecha) as fecha_inicio,
            MAX(fecha) as fecha_fin
        FROM jobs
        """
        summary = pd.read_sql_query(summary_query, conn)
        
        # Costos por mina
        mina_query = """
        SELECT mina, COUNT(*) as trabajos, SUM(costo_total) as costo_total
        FROM jobs
        GROUP BY mina
        ORDER BY costo_total DESC
        """
        costos_mina = pd.read_sql_query(mina_query, conn)
        
        # Trabajos por mes
        monthly_query = """
        SELECT 
            strftime('%Y-%m', fecha) as mes,
            COUNT(*) as trabajos,
            SUM(costo_total) as costo_total
        FROM jobs
        GROUP BY strftime('%Y-%m', fecha)
        ORDER BY mes
        """
        monthly_data = pd.read_sql_query(monthly_query, conn)
        
        conn.close()
        
        return {
            'summary': summary.to_dict('records')[0] if not summary.empty else {},
            'costos_por_mina': costos_mina.to_dict('records'),
            'datos_mensuales': monthly_data.to_dict('records')
        }