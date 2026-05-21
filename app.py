from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
import pandas as pd
from datetime import datetime

app = Flask(__name__)
DATABASE = 'encuestas.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db_connection() as conn:
        with open('schema.sql', 'r', encoding='utf-8') as f:
            conn.executescript(f.read())
        
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM departamentos")
        if cursor.fetchone()[0] == 0:
            conn.execute("INSERT INTO departamentos (nombre) VALUES ('Valle del Cauca')")
            conn.execute("INSERT INTO departamentos (nombre) VALUES ('Antioquia')")
            
            conn.execute("INSERT INTO ciudades (nombre, id_departamento) VALUES ('Cali', 1)")
            conn.execute("INSERT INTO ciudades (nombre, id_departamento) VALUES ('Palmira', 1)")
            conn.execute("INSERT INTO ciudades (nombre, id_departamento) VALUES ('Medellín', 2)")
            
            conn.execute("INSERT INTO niveles_escolaridad (descripcion) VALUES ('Primaria')")
            conn.execute("INSERT INTO niveles_escolaridad (descripcion) VALUES ('Secundaria')")
            conn.execute("INSERT INTO niveles_escolaridad (descripcion) VALUES ('Universitario')")
            conn.execute("INSERT INTO niveles_escolaridad (descripcion) VALUES ('Postgrado')")
            
            conn.execute("INSERT INTO usuarios (nombre, rol) VALUES ('Juan Pérez', 'Encuestador')")
            conn.execute("INSERT INTO usuarios (nombre, rol) VALUES ('María López', 'Encuestador')")
            conn.execute("INSERT INTO usuarios (nombre, rol) VALUES ('Carlos Ruiz', 'Encuestador')")
            conn.execute("INSERT INTO usuarios (nombre, rol) VALUES ('Ana Gómez', 'Encuestador')")
            conn.execute("INSERT INTO usuarios (nombre, rol) VALUES ('Diego Marín', 'Supervisor')")
            conn.commit()

@app.route('/')
def index():
    conn = get_db_connection()
    ciudades = conn.execute("SELECT * FROM ciudades").fetchall()
    escolaridades = conn.execute("SELECT * FROM niveles_escolaridad").fetchall()
    encuestadores = conn.execute("SELECT * FROM usuarios WHERE rol = 'Encuestador'").fetchall()
    total_encuestas = conn.execute("SELECT COUNT(*) FROM encuestas").fetchone()[0]
    conn.close()
    return render_template('formulario.html', ciudades=ciudades, escolaridades=escolaridades, encuestadores=encuestadores, total=total_encuestas)

@app.route('/guardar_encuesta', methods=['POST'])
def guardar_encuesta():
    nombre = request.form['nombre']
    fecha_nacimiento = request.form['fecha_nacimiento']
    ciudad_nac = request.form['ciudad_nacimiento']
    ciudad_res = request.form['ciudad_residencia']
    escolaridad = request.form['escolaridad']
    encuestador_id = request.form['encuestador']
    jornada = request.form['jornada']
    fecha_captura = datetime.now().strftime('%Y-%m-%d')

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        q1 = "INSERT INTO encuestados (nombre, fecha_nacimiento, id_ciudad_nacimiento, id_ciudad_residencia, id_escolaridad) VALUES (?, ?, ?, ?, ?)"
        cursor.execute(q1, (nombre, fecha_nacimiento, ciudad_nac, ciudad_res, escolaridad))
        id_encuestado = cursor.lastrowid

        q2 = "INSERT INTO encuestas (id_encuestado, id_encuestador, fecha_captura, jornada) VALUES (?, ?, ?, ?)"
        conn.execute(q2, (id_encuestado, encuestador_id, fecha_captura, jornada))
        conn.commit()
    except Exception as e:
        conn.rollback()
        return f"Error al guardar los datos: {e}", 400
    finally:
        conn.close()
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    conn = get_db_connection()
    total_encuestas = conn.execute("SELECT COUNT(*) FROM encuestas").fetchone()[0]
    
    query_ubicacion = "SELECT d.nombre AS departamento, c.nombre AS ciudad, COUNT(e.id_encuestado) AS cantidad FROM encuestados e JOIN ciudades c ON e.id_ciudad_residencia = c.id_ciudad JOIN departamentos d ON c.id_departamento = d.id_departamento GROUP BY d.nombre, c.nombre"
    datos_ubicacion = conn.execute(query_ubicacion).fetchall()
    
    query_fechas = "SELECT fecha_captura, COUNT(*) AS cantidad FROM encuestas GROUP BY fecha_captura ORDER BY fecha_captura ASC"
    datos_fechas = conn.execute(query_fechas).fetchall()
    
    query_etarios = "SELECT d.nombre AS departamento, c.nombre AS ciudad, esc.descripcion AS escolaridad, CASE WHEN (strftime('%Y', 'now') - strftime('%Y', e.fecha_nacimiento)) BETWEEN 18 AND 24 THEN '18-24' WHEN (strftime('%Y', 'now') - strftime('%Y', e.fecha_nacimiento)) BETWEEN 25 AND 35 THEN '25-35' WHEN (strftime('%Y', 'now') - strftime('%Y', e.fecha_nacimiento)) BETWEEN 36 AND 55 THEN '36-55' ELSE '56+' END AS grupo_etario, COUNT(e.id_encuestado) AS cantidad FROM encuestados e JOIN ciudades c ON e.id_ciudad_residencia = c.id_ciudad JOIN departamentos d ON c.id_departamento = d.id_departamento JOIN niveles_escolaridad esc ON e.id_escolaridad = esc.id_escolaridad GROUP BY d.nombre, c.nombre, esc.descripcion, grupo_etario"
    datos_etarios = conn.execute(query_etarios).fetchall()
    conn.close()
    
    return render_template('dashboard.html', total=total_encuestas, ubicaciones=datos_ubicacion, fechas=datos_fechas, etarios=datos_etarios)

@app.route('/api/datos_graficos')
def api_datos_graficos():
    conn = get_db_connection()
    jornadas = conn.execute("SELECT jornada, COUNT(*) FROM encuestas GROUP BY jornada").fetchall()
    escolaridades = conn.execute("SELECT esc.descripcion, COUNT(*) FROM encuestados e JOIN niveles_escolaridad esc ON e.id_escolaridad = esc.id_escolaridad GROUP BY esc.descripcion").fetchall()
    conn.close()
    
    return jsonify({
        "jornadas_labels": [j[0] for j in jornadas],
        "jornadas_valores": [j[1] for j in jornadas],
        "escolaridad_labels": [e[0] for e in escolaridades],
        "escolaridad_valores": [e[1] for e in escolaridades]
    })

@app.route('/exportar/<tipo>')
def exportar_datos(tipo):
    conn = get_db_connection()
    query = "SELECT e.id_encuesta, p.nombre, p.fecha_nacimiento, c_nac.nombre AS ciudad_nacimiento, c_res.nombre AS ciudad_residencia, esc.descripcion AS escolaridad, u.nombre AS encuestador, e.fecha_captura, e.jornada FROM encuestas e JOIN encuestados p ON e.id_encuestado = p.id_encuestado JOIN ciudades c_nac ON p.id_ciudad_nacimiento = c_nac.id_ciudad JOIN ciudades c_res ON p.id_ciudad_residencia = c_res.id_ciudad JOIN niveles_escolaridad esc ON p.id_escolaridad = esc.id_escolaridad JOIN usuarios u ON e.id_encuestador = u.id_usuario"
    df = pd.read_sql_query(query, conn)
    conn.close()

    if tipo == 'csv':
        response = app.response_class(df.to_csv(index=False), mimetype='text/csv')
        response.headers["Content-Disposition"] = "attachment; filename=reporte_encuestas.csv"
        return response
    elif tipo == 'excel':
        import io
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Encuestas')
        output.seek(0)
        
        response = app.response_class(output.read(), mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response.headers["Content-Disposition"] = "attachment; filename=reporte_encuestas.xlsx"
        return response
    
    return "Formato no soportado", 400

if __name__ == '__main__':
    init_db()
    app.run(debug=True)