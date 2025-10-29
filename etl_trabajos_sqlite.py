
# -*- coding: utf-8 -*-
"""
ETL para hojas de costos de trabajos (formato PLANTILLA)
- Lee todas las hojas de un Excel con la estructura mostrada.
- Extrae fecha, mina, nombre del trabajo, parámetros y todas las secciones (1..13).
- Normaliza los items en una tabla genérica "line_items".
- Crea una carpeta por trabajo con CSV y JSON de resumen.
- Carga todo a una base SQLite.
Requisitos: pandas, openpyxl (para leer .xlsx)
Uso rápido:
    python etl_trabajos_sqlite.py "/ruta/archivo.xlsx" "/ruta/salida" 
"""
import os, re, json, sqlite3, math, sys
from pathlib import Path
from datetime import datetime

import pandas as pd

def to_str(x):
    if pd.isna(x): 
        return None
    return str(x).strip()

def to_float(x):
    try:
        if pd.isna(x): return None
        return float(x)
    except Exception:
        return None

def read_sheet(excel_path, sheet_name):
    return pd.read_excel(excel_path, sheet_name=sheet_name, header=None)

def find_sections(df):
    anchors = []
    for idx, val in df[0].items():
        s = to_str(val)
        if s and re.match(r"^\d+\.-?$|^\d+-$", s):
            anchors.append((idx, s))
    return anchors

def extract_header_info(df):
    fecha = df.iat[0,2] if len(df.columns)>2 else None
    mina = to_str(df.iat[1,3]) if len(df.columns)>3 else None
    trabajo = to_str(df.iat[4,0])
    if hasattr(fecha, "date"):
        fecha = fecha.date().isoformat()
    return fecha, mina, trabajo

def extract_trabajos_realizados(df):
    rows = []
    for r in range(5,8):
        actividad = to_str(df.iat[r,0])
        if actividad:
            dias = to_float(df.iat[r,3])
            unidad = to_str(df.iat[r,4])
            actividad = re.sub(r"^\d+\-\s*", "", actividad).strip("- ").strip()
            rows.append({"item": r-4, "actividad": actividad or None, "dias": dias, "unidad": unidad})
    params = {}
    for r in [9,10,11]:
        label = to_str(df.iat[r,0]) or ""
        value = to_float(df.iat[r,3])
        if "Total de dias" in label:
            params["total_dias_trabajados"] = value
        elif "Trabajadores" in label:
            params["trabajadores_por_dia"] = value
        elif "Tareas" in label:
            params["tareas_por_dia"] = value
    return rows, params

def normalize_line_item(row, section, subgroup=None):
    return {
        "section": section,
        "subgroup": subgroup,
        "codigo": to_str(row.get(0)),
        "descripcion": to_str(row.get(1)),
        "unidad": to_str(row.get(3)),
        "cantidad": to_float(row.get(4)),
        "precio_unitario": to_float(row.get(5)),
        "dias": to_float(row.get(6)),
        "importe": to_float(row.get(7)),
        "total": to_float(row.get(8)),
    }

def parse_section_1_mano_de_obra(df, start, end):
    items, resumen = [], {}
    i, subgroup = start, None
    while i <= end:
        val0, val1 = to_str(df.iat[i,0]), to_str(df.iat[i,1])
        if val0 and re.match(r"^1\.\d\.$", val0):
            subgroup = f"{val0} {val1}"; i += 1; continue
        if val0 == "DESCRIPCION":
            i += 1; continue
        if val1 in ("TOTAL MANO DE OBRA",):
            resumen["TOTAL MANO DE OBRA"] = to_float(df.iat[i,8]); i += 1; continue
        if val1 in ("Alimentación","Leyes Sociales 104.08%","Leyes Sociales 65.33%","Cantidad de Personal","TOTAL"):
            row = {0: None, 1: val1, 3: to_str(df.iat[i,3]), 4: to_float(df.iat[i,4]), 5: to_float(df.iat[i,5]), 6: to_float(df.iat[i,6]), 7: to_float(df.iat[i,7]), 8: to_float(df.iat[i,8])}
            items.append(normalize_line_item(row, "mano_obra", subgroup)); i += 1; continue
        if val1 and val1 not in ("MANO DE OBRA","SUPERVISION"):
            row = {0: df.iat[i,0], 1: df.iat[i,1], 3: df.iat[i,3], 4: df.iat[i,4], 5: df.iat[i,5], 6: df.iat[i,6], 7: df.iat[i,7], 8: df.iat[i,8]}
            items.append(normalize_line_item(row, "mano_obra", subgroup))
        i += 1
    return items, resumen

def parse_generic_table(df, start, end, section_name):
    items = []
    for i in range(start, end+1):
        if to_str(df.iat[i,0]) == "DESCRIPCION":
            hdr = i
            for r in range(hdr+1, end+1):
                desc = to_str(df.iat[r,1])
                if not desc: 
                    continue
                row = {0: df.iat[r,0], 1: df.iat[r,1], 3: df.iat[r,3], 4: df.iat[r,4], 5: df.iat[r,5], 6: df.iat[r,6], 7: df.iat[r,7], 8: df.iat[r,8]}
                items.append(normalize_line_item(row, section_name))
            break
    return items

def parse_materias(df, start, end):
    items = []
    for i in range(start, end+1):
        if to_str(df.iat[i,0]) == "DESCRIPCION":
            hdr = i
            for r in range(hdr+1, end+1):
                if to_str(df.iat[r,0]) and re.match(r"^7\.-$", to_str(df.iat[r,0])):
                    break
                desc = to_str(df.iat[r,1])
                if not desc: 
                    continue
                row = {0: df.iat[r,0], 1: df.iat[r,1], 3: df.iat[r,3], 4: to_str(df.iat[r,4]), 5: df.iat[r,5], 6: df.iat[r,6], 7: df.iat[r,7], 8: df.iat[r,8]}
                items.append(normalize_line_item(row, "materiales"))
            break
    return items

def parse_costos_indirectos(df, start, end):
    resumen = {}
    for i in range(start, end+1):
        label = to_str(df.iat[i,1]) or ""
        if "Utilidad" in label:
            resumen["utilidad_pct"] = to_float(df.iat[i,3])
            resumen["utilidad_monto"] = to_float(df.iat[i,8])
        elif "otros" in label.lower():
            resumen["otros_pct"] = to_float(df.iat[i,3])
            resumen["otros_monto"] = to_float(df.iat[i,8])
        elif "SUBTOTAL" in label:
            resumen["subtotal_indirectos"] = to_float(df.iat[i,8])
    return resumen

def build_job_package(df, sheet_name):
    fecha, mina, trabajo = extract_header_info(df)
    trabajos_realizados, parametros = extract_trabajos_realizados(df)
    anchors = []
    for idx, val in df[0].items():
        s = to_str(val)
        if s and re.match(r"^\d+\.-?$|^\d+-$", s):
            anchors.append((idx, s))
    sec_map = {int(re.match(r"^(\d+)", s).group(1)): idx for idx, s in anchors}
    sorted_nums = sorted(sec_map.keys())
    ranges = {n: (sec_map[n], (sec_map.get(sorted_nums[i+1]) - 1) if i+1 < len(sorted_nums) else (len(df)-1))
              for i, n in enumerate(sorted_nums)}
    items_all, resumen = [], {}
    if 1 in ranges:
        items_mo, res_mo = parse_section_1_mano_de_obra(df, *ranges[1]); items_all.extend(items_mo); resumen.update(res_mo)
    for n, name in [(2,"local"),(3,"vigilancia"),(4,"energia"),(5,"herramientas_fijo")]:
        if n in ranges: items_all.extend(parse_generic_table(df, *ranges[n], section_name=name))
    if 5 in ranges:
        for i in range(ranges[5][0], ranges[5][1]+1):
            if to_str(df.iat[i,8]) and to_str(df.iat[i,7]) and "TOTAL COSTO FIJO" in to_str(df.iat[i,7]): resumen["total_costo_fijo"] = to_float(df.iat[i,8]); break
    if 6 in ranges:
        items_all.extend(parse_materias(df, *ranges[6]))
        tot = None
        for i in range(ranges[6][0], ranges[6][1]+1):
            val = to_float(df.iat[i,8]); 
            if val: tot = val
        resumen["total_materiales"] = tot
    if 7 in ranges:
        items_all.extend(parse_generic_table(df, *ranges[7], section_name="implementos_seguridad"))
        for i in range(ranges[7][0], ranges[7][1]+1):
            if to_str(df.iat[i,1]) and "TOTAL IMPLEMENTOS" in to_str(df.iat[i,1]): resumen["total_implementos_seg"] = to_float(df.iat[i,8]); break
    for n, name in [(8,"petroleo"),(9,"gasolina"),(10,"topico"),(11,"equipos_variable")]:
        if n in ranges: items_all.extend(parse_generic_table(df, *ranges[n], section_name=name))
    if 11 in ranges:
        for i in range(ranges[11][0], ranges[11][1]+1):
            if to_str(df.iat[i,7]) and "TOTAL COSTO VARIABLE" in to_str(df.iat[i,7]): resumen["total_costo_variable"] = to_float(df.iat[i,8]); break
    if 12 in ranges:
        for i in range(ranges[12][0], ranges[12][1]+1):
            if to_str(df.iat[i,1]) and "TOTAL COSTO DIRECTO" in to_str(df.iat[i,1]): resumen["total_costo_directo"] = to_float(df.iat[i,8]); break
    if 13 in ranges: resumen.update(parse_costos_indirectos(df, *ranges[13]))
    for i in range(len(df)-1, -1, -1):
        if to_str(df.iat[i,0]) and "COSTO TOTAL" in to_str(df.iat[i,0]):
            resumen["costo_total"] = to_float(df.iat[i,8]); resumen["precio_unitario"] = to_float(df.iat[i,9]); break
    job = {"sheet_name": sheet_name, "fecha": fecha, "mina": mina, "trabajo": trabajo,
           "parametros": parametros, "trabajos_realizados": trabajos_realizados, "resumen": resumen}
    return job, pd.DataFrame(items_all)

def ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)

def sanitize_filename(s):
    if not s: return "sin_nombre"
    s = re.sub(r"[^\w\-]+", "_", s, flags=re.UNICODE)
    return re.sub(r"_+", "_", s).strip("_")

def export_job(job, items_df, base_out: Path):
    trabajo_name = sanitize_filename(job["trabajo"])
    job_dir = base_out / trabajo_name
    ensure_dir(job_dir)
    items_df.to_csv(job_dir / f"{trabajo_name}_items.csv", index=False)
    with open(job_dir / f"{trabajo_name}_resumen.json", "w", encoding="utf-8") as f:
        json.dump(job, f, ensure_ascii=False, indent=2)
    return job_dir

def init_db(conn):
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

def load_to_sqlite(job, items_df, db_path: Path):
    conn = sqlite3.connect(str(db_path))
    init_db(conn)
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

def run(excel_path, out_dir):
    base_out = Path(out_dir); base_out.mkdir(parents=True, exist_ok=True)
    db_path = base_out / "trabajos_campo.db"
    xl = pd.ExcelFile(excel_path)
    for sheet in xl.sheet_names:
        df = read_sheet(excel_path, sheet)
        if to_str(df.iat[3,0]) != "TRABAJOS  REALIZADOS":
            continue
        job, items = build_job_package(df, sheet)
        export_job(job, items, base_out)
        load_to_sqlite(job, items, db_path)
    return str(db_path)

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Uso: python etl_trabajos_sqlite.py <excel_path> <out_dir>")
        sys.exit(1)
    db = run(sys.argv[1], sys.argv[2])
    print("Base SQLite creada en:", db)
