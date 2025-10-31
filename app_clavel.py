import streamlit as st
import mysql.connector
from datetime import date
from pathlib import Path
import os
import pandas as pd
import random # Usado para simular el resultado del modelo CV (Paso 3)

# ----------------------------------------------------------------------
# ⚠️ 1. CONFIGURACIÓN DE LA BASE DE DATOS Y RUTA DE ALMACENAMIENTO ⚠️
# ----------------------------------------------------------------------

DB_CONFIG = {
    'user': 'analista_clavel',
    'password': 'Vale2010', # Clave definida por el usuario
    'host': 'localhost',
    'database': 'db_clavel_produccion'
}

# La ruta BASE donde se guardarán todos los videos.
BASE_VIDEO_DIR = Path('/mnt/c/Mauricio/Agrivision/Prueba_Piloto/Videos')

# Crear el directorio base si no existe
if not BASE_VIDEO_DIR.exists():
    os.makedirs(BASE_VIDEO_DIR)

# ----------------------------------------------------------------------
# 2. FUNCIONES DE CONEXIÓN Y UTILIDADES
# ----------------------------------------------------------------------

@st.cache_resource
def get_db_connection():
    """Establece y retorna la conexión a MySQL."""
    try:
        cnx = mysql.connector.connect(**DB_CONFIG)
        return cnx
    except mysql.connector.Error as err:
        st.error(f"Error de conexión a la base de datos: {err}. Revise la configuración.")
        return None

def get_camas_data(conn):
    """Obtiene la lista de camas activas de la DB."""
    cursor = conn.cursor(dictionary=True)
    # Usando las columnas ajustadas por el usuario: ident_cama, produccion
    cursor.execute("SELECT cama_id, ident_cama, variedad, produccion FROM Camas WHERE estado = 'Activa'")
    camas = cursor.fetchall()
    cursor.close()
    return pd.DataFrame(camas)

def get_variedades_data(conn):
    """Obtiene la lista de todas las variedades disponibles."""
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT nombre_variedad FROM Variedades ORDER BY nombre_variedad")
    variedades = [v['nombre_variedad'] for v in cursor.fetchall()]
    cursor.close()
    return variedades

def get_estados_fisiologicos(conn):
    """Obtiene los 8 estados fisiológicos."""
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT estado_id, nombre_estado FROM EstadosFisiologicos ORDER BY estado_id")
    estados = cursor.fetchall()
    cursor.close()
    return estados

def get_videos_pendientes(conn):
    """Obtiene videos que están en Videos pero no en ConteoDiario."""
    cursor = conn.cursor(dictionary=True)
    query = """
    SELECT 
        v.video_id, v.ruta_archivo, v.fecha, c.ident_cama, c.variedad
    FROM Videos v
    JOIN Camas c ON v.cama_id = c.cama_id
    WHERE v.video_id NOT IN (SELECT DISTINCT video_id FROM ConteoDiario)
    ORDER BY v.fecha DESC
    """
    cursor.execute(query)
    videos = cursor.fetchall()
    cursor.close()
    return pd.DataFrame(videos)

def insertar_video_en_db(conn, cama_id, fecha, semana, ruta_archivo):
    """Inserta el registro del video en la tabla Videos."""
    cursor = conn.cursor()
    
    # Python weekday(): Lunes=1, Domingo=7 (isoweekday)
    dia_semana = fecha.isoweekday() 

    add_video = ("INSERT INTO Videos "
                 "(cama_id, fecha, semana, dia_semana, ruta_archivo) "
                 "VALUES (%s, %s, %s, %s, %s)")
    data_video = (cama_id, fecha, semana, dia_semana, str(ruta_archivo))
    
    try:
        cursor.execute(add_video, data_video)
        conn.commit()
        video_id = cursor.lastrowid
        st.success(f"Metadatos del video registrados con ID: **{video_id}**.")
        return video_id
    except mysql.connector.Error as err:
        if err.errno == 1062:
            st.warning("⚠️ **Error de unicidad:** Ya existe un video cargado para esta cama en la fecha seleccionada.")
        else:
            st.error(f"Error al insertar en la DB: {err}")
        return None
    finally:
        cursor.close()

def insertar_conteo_diario(conn, video_id, conteos):
    """Inserta múltiples registros de conteo en la tabla ConteoDiario."""
    cursor = conn.cursor()
    sql = ("INSERT INTO ConteoDiario "
           "(video_id, estado_id, total_tallos_contados, total_tallos_cortados) "
           "VALUES (%s, %s, %s, %s)")
    
    data_to_insert = []
    
    # conteos es un diccionario: {estado_id: (contados, cortados)}
    for estado_id, (contados, cortados) in conteos.items():
        data_to_insert.append((video_id, estado_id, contados, cortados))

    try:
        cursor.executemany(sql, data_to_insert)
        conn.commit()
        st.success(f"✅ Se registraron {len(data_to_insert)} conteos para el Video ID **{video_id}**.")
        return True
    except mysql.connector.Error as err:
        st.error(f"Error al registrar conteos en DB: {err}")
        return False
    finally:
        cursor.close()

def simular_analisis_cv(num_estados):
    """
    ⚠️ Función TEMPORAL: Simula el resultado del modelo de Visión por Computadora.
    En la implementación real, esta función contendría la lógica para 
    ejecutar YOLOV8 y obtener los conteos reales.
    """
    st.info("💻 **SIMULANDO ANÁLISIS CV:** Generando conteos aleatorios...")
    conteos_simulados = {}
    
    for i in range(1, num_estados + 1):
        # Tallos Contados (ej. entre 50 y 300)
        contados = random.randint(50, 300) 
        # Tallos Cortados (ej. entre 0 y 50) - Solo se simula corte en los últimos 3 estados
        cortados = random.randint(0, 50) if i >= 6 else 0
        conteos_simulados[i] = (contados, cortados)
        
    return conteos_simulados

# ----------------------------------------------------------------------
# 3. INTERFAZ DE STREAMLIT (Con pestañas)
# ----------------------------------------------------------------------

st.set_page_config(page_title="Gestión de Clavel", layout="wide")
st.title("Sistema de Carga, Gestión y Análisis de Clavel 🎥📊")
st.markdown("---")

conn = get_db_connection()
if conn is None:
    st.stop() 

# Crear pestañas para organizar la interfaz (Añadida la pestaña de Análisis)
tab_upload, tab_analisis, tab_gestion = st.tabs([
    "🎥 Carga de Videos", 
    "📊 Análisis CV y Conteo", 
    "🧬 Gestión de Variedades"
])

# ======================================================================
# PESTAÑA 1: CARGA DE VIDEOS (Ajustada para la nueva ruta)
# ======================================================================
with tab_upload:
    st.header("Carga de Video y Metadatos Diarios")
    
    df_camas = get_camas_data(conn)
    if df_camas.empty:
        st.error("No se encontraron camas activas. Por favor, añada camas a la tabla `Camas`.")
    else:
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Datos de Grabación")
            
            # Input 1: Selección de Cama
            camas_options = df_camas['ident_cama'].tolist()
            cama_seleccionada = st.selectbox(
                "Seleccione la Cama:", 
                options=camas_options, 
                index=0
            )
            
            # Filtrar el ID y otros datos de la cama seleccionada
            cama_data = df_camas[df_camas['ident_cama'] == cama_seleccionada].iloc[0]
            cama_id = cama_data['cama_id']
            
            st.info(f"Variedad: **{cama_data['variedad']}** | Ciclo: **{cama_data['produccion']}**")

            # Input 2: Fecha de Grabación
            fecha_grabacion = st.date_input("Fecha de Grabación (Día del video):", value=date.today())
            
            # Input 3: Semana de Grabación
            semana_defecto = fecha_grabacion.isocalendar()[1]
            semana_grabacion = st.number_input(
                "Semana de Grabación (1-53):", 
                min_value=1, 
                max_value=53, 
                value=semana_defecto,
                step=1
            )
            
        with col2:
            st.subheader("Archivo de Video")
            
            # Input 4: Carga del Archivo de Video
            uploaded_file = st.file_uploader(
                "Seleccione el Archivo de Video (Max 200MB recomendado):", 
                type=['mp4', 'avi', 'mov']
            )

            st.markdown("---")

        # --- Lógica de Procesamiento de Carga ---
        if st.button("💾 Procesar y Guardar Video y Metadatos"):
            if uploaded_file is None:
                st.error("Debe cargar un archivo de video para continuar.")
            else:
                # Recuperar variables para el guardado
                variedad_sel = cama_data['variedad']
                
                # 1. Definir la RUTA DE CARPETA DINÁMICA: BASE_VIDEO_DIR / cama{n_cama}
                cama_folder_name = f"cama{cama_seleccionada}"
                folder_path = BASE_VIDEO_DIR / cama_folder_name

                # Crear la carpeta si no existe
                if not folder_path.exists():
                    os.makedirs(folder_path)

                # 2. Definir el nombre y la RUTA FINAL del archivo
                file_extension = Path(uploaded_file.name).suffix
                
                # Nombre del archivo: {dia}{mes}{año}{n_cama}{variedad}.{extension}
                date_part = fecha_grabacion.strftime('%d%m%Y')
                sanitized_variedad = variedad_sel.replace(" ", "") 
                
                new_filename = f"{date_part}{cama_seleccionada}{sanitized_variedad}{file_extension}"
                final_path = folder_path / new_filename

                st.info(f"Se guardará en: `{final_path}`")
                
                try:
                    # 3. Guardar el archivo físico en el disco
                    with open(final_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    
                    st.success(f"Video guardado exitosamente en la ubicación organizada.")
                    
                    # 4. Insertar metadatos en MySQL
                    insertar_video_en_db(
                        conn, 
                        cama_id, 
                        fecha_grabacion, 
                        semana_grabacion, 
                        final_path
                    )
                    # Recargar la aplicación para actualizar la lista de videos pendientes en el Paso 3
                    st.experimental_rerun() 

                except Exception as e:
                    st.error(f"Fallo crítico al guardar el archivo o insertar en DB: {e}")

# ======================================================================
# PESTAÑA 2: ANÁLISIS CV Y CONTEO (NUEVO)
# ======================================================================
with tab_analisis:
    st.header("Análisis de Videos Pendientes y Registro de Conteo")
    
    # 1. Obtener videos pendientes de análisis
    df_pendientes = get_videos_pendientes(conn)
    estados_fisiologicos = get_estados_fisiologicos(conn)

    if df_pendientes.empty:
        st.info("🎉 Todos los videos cargados han sido analizados y registrados.")
        st.stop()

    # Formatear la lista para el selector
    df_pendientes['display_name'] = (
        'ID ' + df_pendientes['video_id'].astype(str) + ' | ' +
        df_pendientes['ident_cama'] + ' | ' + 
        df_pendientes['variedad'] + ' | ' + 
        df_pendientes['fecha'].astype(str)
    )

    # Input 1: Selección de Video
    video_seleccionado_display = st.selectbox(
        "Seleccione el video a analizar:",
        options=df_pendientes['display_name'].tolist(),
        index=0
    )
    
    # Obtener los datos del video seleccionado
    video_data = df_pendientes[df_pendientes['display_name'] == video_seleccionado_display].iloc[0]
    video_id_sel = video_data['video_id']
    ruta_archivo_sel = video_data['ruta_archivo']

    st.markdown(f"**Ruta del archivo:** `{ruta_archivo_sel}`")
    st.markdown("---")

    col_cv, col_input = st.columns(2)

    # LÓGICA DEL MODELO DE CV
    with col_cv:
        st.subheader("Simulación de Análisis (CV)")
        if st.button("▶️ Ejecutar Análisis de Visión por Computadora (CV)"):
            conteos_simulados = simular_analisis_cv(len(estados_fisiologicos))
            st.session_state['conteos_cv'] = conteos_simulados
        
        # Mostrar video (opcional, solo para fines de UX)
        st.caption("Previsualización del Video:")
        try:
            st.video(str(ruta_archivo_sel), format="video/mp4")
        except Exception:
            st.warning("No se puede previsualizar el video. Asegúrese de que la ruta sea correcta.")


    # ENTRADA DE DATOS (Muestra los resultados del CV o permite la entrada manual)
    with col_input:
        st.subheader("Registro de Conteo por Estado")
        
        if 'conteos_cv' not in st.session_state:
            st.session_state['conteos_cv'] = {}

        conteos_finales = {}
        c1, c2 = st.columns(2)
        
        # Generar campos de entrada para cada estado
        for estado in estados_fisiologicos:
            estado_id = estado['estado_id']
            # Usar el valor simulado del CV o 0 si no se ha ejecutado
            default_contados = st.session_state['conteos_cv'].get(estado_id, (0, 0))[0] 
            default_cortados = st.session_state['conteos_cv'].get(estado_id, (0, 0))[1]

            with c1:
                contados = st.number_input(
                    f"Tallos Contados ({estado['nombre_estado']}):",
                    min_value=0, 
                    value=default_contados,
                    key=f'contados_{estado_id}'
                )
            with c2:
                cortados = st.number_input(
                    f"Tallos Cortados ({estado['nombre_estado']}):",
                    min_value=0, 
                    value=default_cortados,
                    key=f'cortados_{estado_id}'
                )
            conteos_finales[estado_id] = (contados, cortados)

        st.markdown("---")

        if st.button("💾 Guardar Conteos Diarios en DB"):
            if all(c[0] + c[1] == 0 for c in conteos_finales.values()):
                st.error("Los conteos no pueden ser todos cero. Ejecute el análisis o ingrese los valores.")
            else:
                if insertar_conteo_diario(conn, video_id_sel, conteos_finales):
                    # Limpiar el estado y recargar para mostrar el siguiente video pendiente
                    if 'conteos_cv' in st.session_state:
                        del st.session_state['conteos_cv']
                    st.experimental_rerun()
                
# ======================================================================
# PESTAÑA 3: GESTIÓN DE VARIEDADES (Sin cambios funcionales)
# ======================================================================
with tab_gestion:
    st.header("Ingreso y Listado de Variedades")
    
    col_input, col_list = st.columns(2)
    
    with col_input:
        nueva_variedad = st.text_input("Ingrese la nueva variedad de Clavel:", placeholder="Ej: Red Diana, Yellow Lyla")
        
        if st.button("➕ Añadir Variedad a la Base de Datos"):
            if nueva_variedad:
                try:
                    cursor = conn.cursor()
                    sql = "INSERT INTO Variedades (nombre_variedad) VALUES (%s)"
                    cursor.execute(sql, (nueva_variedad,))
                    conn.commit()
                    st.success(f"Variedad **{nueva_variedad}** añadida exitosamente.")
                    st.experimental_rerun() 
                except mysql.connector.Error as err:
                    if err.errno == 1062:
                        st.warning(f"La variedad **{nueva_variedad}** ya existe en la base de datos.")
                    else:
                        st.error(f"Error al añadir variedad: {err}")
                finally:
                    cursor.close()
            else:
                st.error("El nombre de la variedad no puede estar vacío.")
    
    with col_list:
        st.subheader("Variedades Registradas")
        variedades_lista = get_variedades_data(conn)
        if variedades_lista:
            st.write(pd.DataFrame({'Nombre de la Variedad': variedades_lista}))
        else:
            st.info("Aún no hay variedades registradas.")