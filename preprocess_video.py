# Lenguaje: python
import cv2
import os
import numpy as np
from tqdm import tqdm # Para una barra de progreso

def extraer_y_reducir_fotogramas(video_path: str, output_dir: str, scale_percent: int = 40, frame_interval: int = 30):
    """
    Extrae fotogramas cada 'frame_interval' y los reduce de escala (downscale).
    Se usa 40% de reducción para balancear el detalle (4K/5K) con el tamaño de archivo.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise FileNotFoundError(f"Error al abrir el video: {video_path}")

    frame_count = 0
    os.makedirs(output_dir, exist_ok=True)
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    print(f"Total de fotogramas en el video: {total_frames}")

    for _ in tqdm(range(total_frames)):
        ret, frame = cap.read()
        if not ret:
            break

        if frame_count % frame_interval == 0:
            # 1. Reducción de escala
            width = int(frame.shape[1] * scale_percent / 100)
            height = int(frame.shape[0] * scale_percent / 100)
            dim = (width, height)
            resized_frame = cv2.resize(frame, dim, interpolation=cv2.INTER_AREA)

            # 2. Guardar el fotograma reducido
            # Usar el nombre del video en el archivo para la trazabilidad
            video_name = os.path.splitext(os.path.basename(video_path))[0]
            filename = os.path.join(output_dir, f"{video_name}_f{frame_count:06d}.jpg")
            cv2.imwrite(filename, resized_frame)
            
        frame_count += 1

    cap.release()
    print(f"\nProceso completado. Fotogramas guardados en: {output_dir}")

# --- Ejecución de Muestreo ---
# Reemplazar con la ruta de sus videos
video_de_prueba = 'videos/cama_1_lote_a.mp4' 
output_path = 'data/raw_images'

extraer_y_reducir_fotogramas(video_de_prueba, output_path)