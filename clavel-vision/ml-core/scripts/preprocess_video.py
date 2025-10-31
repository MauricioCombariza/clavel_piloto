# Lenguaje: python
import cv2
import os
import numpy as np
import streamlit as st

def extraer_y_reducir_fotogramas(video_path: str, output_dir: str, scale_percent: int = 40, frame_interval: int = 30):
    # (El cuerpo de la función se mantiene igual que en la respuesta anterior: lee el video, 
    # reduce la escala al 40% y guarda los fotogramas cada 30 cuadros en output_dir)
    cap = cv2.VideoCapture(video_path)
    # ... [Resto del código de extracción y reducción] ...
    if not cap.isOpened():
        raise FileNotFoundError(f"Error al abrir el video: {video_path}")
    
    frame_count = 0
    os.makedirs(output_dir, exist_ok=True)
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    # Adaptado para Streamlit: no usar tqdm, reportar el progreso
    progress_bar = st.progress(0)
    
    while True:
        ret, frame = cap.read()
        if not ret: break

        if frame_count % frame_interval == 0:
            # Reducción de escala
            width = int(frame.shape[1] * scale_percent / 100)
            height = int(frame.shape[0] * scale_percent / 100)
            dim = (width, height)
            resized_frame = cv2.resize(frame, dim, interpolation=cv2.INTER_AREA)

            # Guardar el fotograma
            video_name = os.path.splitext(os.path.basename(video_path))[0]
            filename = os.path.join(output_dir, f"{video_name}_f{frame_count:06d}.jpg")
            cv2.imwrite(filename, resized_frame)
            
        frame_count += 1
        progress_bar.progress(frame_count / total_frames)

    cap.release()
    progress_bar.empty() # Quitar la barra
    return output_dir