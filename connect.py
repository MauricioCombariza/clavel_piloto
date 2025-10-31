import mysql.connector
from datetime import date

# 1. Configuración de la conexión
config = {
    'user': 'analista_clavel',
    'password': 'tu_password_segura', # ¡Cámbiela!
    'host': 'localhost',
    'database': 'db_clavel_produccion'
}

def insertar_video_ejemplo():
    try:
        cnx = mysql.connector.connect(**config)
        cursor = cnx.cursor()

        # Datos a insertar (Cama A01 tiene ID 1 si fue la primera)
        cama_id = 1
        fecha_registro = date.today()
        # Obtener el día de la semana (Lunes=0, Domingo=6 en Python, por eso +1)
        dia_semana = fecha_registro.weekday() + 1 
        ruta_video = '/mnt/c/VideosClavel/CamaA01_20251023.mp4' 

        # 2. Insertar en la tabla Videos
        add_video = ("INSERT INTO Videos "
                     "(cama_id, fecha, dia_semana, ruta_archivo) "
                     "VALUES (%s, %s, %s, %s)")
        data_video = (cama_id, fecha_registro, dia_semana, ruta_video)
        cursor.execute(add_video, data_video)
        video_id = cursor.lastrowid # ID generado para el video

        print(f"Video ID {video_id} insertado.")

        # 3. Insertar conteos (Ejemplo: 50 tallos en el Estado 1)
        estado_id = 1 # ID del Estado 1: Botón Pequeño
        tallos_contados = 50
        tallos_cortados = 5 # Si en este video se detectó que se cortaron 5 tallos

        add_conteo = ("INSERT INTO ConteoDiario "
                      "(video_id, estado_id, total_tallos_contados, total_tallos_cortados) "
                      "VALUES (%s, %s, %s, %s)")
        data_conteo = (video_id, estado_id, tallos_contados, tallos_cortados)
        cursor.execute(add_conteo, data_conteo)
        
        # Repita este paso 3 para los 8 estados fisiológicos...

        cnx.commit()
        print("Inserción de datos de ejemplo completada.")

    except mysql.connector.Error as err:
        print(f"Error de MySQL: {err}")
    finally:
        if cnx.is_connected():
            cursor.close()
            cnx.close()
            
if __name__ == '__main__':
    # Necesitará inicializar la tabla 'Camas' con sus 4 camas primero
    insertar_video_ejemplo()