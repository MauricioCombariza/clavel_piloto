# Lenguaje: python
import streamlit as st
import tempfile
import shutil
import os
import cv2
import numpy as np
from pathlib import Path
from typing import Tuple

# --- Función de Muestreo (Core Logic) ---
# Esta función ahora realiza el split 80/20 automáticamente o guarda en un solo lote
def extraer_y_reducir_fotogramas(
    video_path: str, 
    dataset_root: Path, # La raíz: clavel-vision/data/labeled_dataset
    batch_name: str, # El nombre único del lote
    progress_bar, 
    split_strategy: str = "split", # "split" (80/20) o "single" (100% en un lote)
    scale_percent: int = 40, 
    frame_interval: int = 30,
    train_split_ratio: float = 0.8
) -> Tuple[bool, str]:
    """
    Extrae fotogramas clave del video, reduce su escala, y los distribuye
    según la estrategia de guardado ('split' o 'single').
    
    :param video_path: Ruta al archivo de video subido.
    :param dataset_root: Directorio base de los datos (ej: clavel-vision/data/labeled_dataset).
    :param batch_name: Nombre único para el lote (usado en el modo 'single').
    :param progress_bar: Objeto st.progress para actualizar el estado en Streamlit.
    :param split_strategy: "split" para 80/20 o "single" para 100% en una carpeta.
    :return: (Éxito booleano, mensaje de ruta de guardado)
    """
    
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return False, "Error al abrir el video."

    # 1. Determinar y crear rutas de salida según la estrategia
    if split_strategy == "split":
        # Modo SPLIT: Las imágenes van a images/train y images/val
        path_train_images = dataset_root / "images" / "train"
        path_val_images = dataset_root / "images" / "val"
        os.makedirs(path_train_images, exist_ok=True)
        os.makedirs(path_val_images, exist_ok=True)
        output_info = f"Estructura Split 80/20:\n- **Train:** `{path_train_images.resolve()}`\n- **Validation:** `{path_val_images.resolve()}`"
        
    elif split_strategy == "single":
        # Modo SINGLE: Las imágenes van a single_batches/{batch_name}
        path_single_images = dataset_root / "single_batches" / batch_name
        os.makedirs(path_single_images, exist_ok=True)
        output_info = f"Lote Único (100%):\n- **Carpeta:** `{path_single_images.resolve()}`"
    
    else:
        return False, "Estrategia de split no válida."
    
    frame_count = 0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames <= 0: total_frames = 1
    
    video_name = Path(video_path).stem 
    
    while True:
        ret, frame = cap.read()
        if not ret: 
            break

        if frame_count % frame_interval == 0:
            
            # 1. Reducción de escala (Downscale)
            width = int(frame.shape[1] * scale_percent / 100)
            height = int(frame.shape[0] * scale_percent / 100)
            dim = (width, height)
            resized_frame = cv2.resize(frame, dim, interpolation=cv2.INTER_AREA)

            # 2. DECISIÓN DE SPLIT o SINGLE SAVE
            save_path = Path()
            if split_strategy == "split":
                if np.random.rand() < train_split_ratio:
                    # 80% va a entrenamiento (train)
                    save_path = path_train_images
                else:
                    # 20% va a validación (val)
                    save_path = path_val_images
            else: # "single" strategy
                save_path = path_single_images
            
            # 3. Guardar el fotograma reducido
            filename = f"{video_name}_f{frame_count:06d}.jpg"
            full_filename = save_path / filename
            cv2.imwrite(str(full_filename), resized_frame)
            
        frame_count += 1
        
        # 4. Actualizar el progreso en la UI
        progress = frame_count / total_frames
        if progress > 1: progress = 1
        progress_bar.progress(progress) 

    cap.release()
    return True, output_info 

# --- Streamlit Application ---
st.set_page_config(layout="wide", page_title="Preparación de Claveles ML")
st.title("🎬 Preparación de Videos de Clavel para Etiquetado Local")
st.markdown("---")

# --- 1. Formulario de Carga y Parámetros ---
st.header("1. Carga de Video y Parámetros")

uploaded_file = st.file_uploader("Subir video (4K/5K)", type=['mp4', 'avi'])
st.text_input("Ruta/URL del Video Grande (Opcional, si no se usa la carga directa)", 
              placeholder="//servidor/cama_1.mp4", key="video_path_or_url")

new_file_name = st.text_input("Nombre Único del Lote/Cama (ej: cama_A_rojo_lote_1)", 
                              placeholder="lote_muestra")

# --- Lógica de Procesamiento ---
if uploaded_file is not None and new_file_name:
    # 1. Guardar el archivo subido en un temporal
    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_file.name).suffix) as tmp_file:
        tmp_file.write(uploaded_file.getvalue())
        original_path = tmp_file.name
    
    st.subheader("2. Proceso de Muestreo, Split y Descarga")
    
    # Definimos el directorio de destino del dataset etiquetado según tu estructura
    base_dataset_dir = Path("data") / "labeled_dataset" 
    
    # Contenedor para los botones
    col1, col2 = st.columns(2)

    # --- Botón 1: Muestreo con División (80/20) ---
    if col1.button("🚀 Muestreo con División (80/20) para Entrenamiento"):
        split_strategy = "split"
        
        # Iniciar la extracción y división
        st.info(f"Extrayendo fotogramas de baja resolución y haciendo **split 80/20**...")
        
        progress_bar = st.progress(0)
        
        success, output_info = extraer_y_reducir_fotogramas(
            original_path, 
            base_dataset_dir,
            new_file_name,
            progress_bar,
            split_strategy=split_strategy
        )
        
        progress_bar.empty()

        if success:
            st.success(f"✅ ¡Muestreo y Split 80/20 Completado!")
            st.markdown(f"Las imágenes para etiquetar se guardaron en la siguiente estructura:\n{output_info}")
            st.info("➡️ **Para LabelImg:** Debes elegir **cada una de estas subcarpetas** (`train` y `val`) como 'Open Dir' para etiquetar sus respectivas imágenes, y guardar las etiquetas en las carpetas `labels/train` y `labels/val` correspondientes.")

        else:
            st.error(f"❌ Error al procesar el archivo de video: {output_info}")

    # --- Botón 2: Muestreo Completo (Lote Único) ---
    if col2.button("📦 Muestreo Completo (Lote Único) para Inspección"):
        split_strategy = "single"
        
        # Iniciar la extracción en lote único
        st.info(f"Extrayendo fotogramas de baja resolución y guardando en un **lote único**...")
        
        progress_bar = st.progress(0)
        
        success, output_info = extraer_y_reducir_fotogramas(
            original_path, 
            base_dataset_dir, 
            new_file_name,
            progress_bar,
            split_strategy=split_strategy
        )
        
        progress_bar.empty()

        if success:
            st.success(f"✅ ¡Muestreo en Lote Único Completado!")
            st.markdown(f"Las imágenes para etiquetar se guardaron en:\n{output_info}")
            st.info("➡️ **Para LabelImg:** Abre esta única carpeta y guarda las etiquetas en una carpeta de guardado temporal.")
        else:
            st.error(f"❌ Error al procesar el archivo de video: {output_info}")

    # --- Lógica de Descarga de Video Original (Común a ambos) ---
    st.subheader("3. Descarga de Video Renombrado (Original)")
    
    final_video_name = f"{new_file_name}{Path(uploaded_file.name).suffix}"
    final_path = Path("clavel-vision") / "videos_renombrados" / final_video_name
    os.makedirs(final_path.parent, exist_ok=True)
    
    shutil.copy(original_path, final_path)
    
    with open(final_path, "rb") as file:
        st.download_button(
            label=f"Descargar Video Original Renombrado ({final_video_name})",
            data=file,
            file_name=final_video_name,
            mime='video/mp4'
        )
    
    st.success(f"Video original renombrado y listo para descargar.")

    # --- Limpieza Final ---
    try:
        if os.path.exists(original_path):
            os.unlink(original_path)
    except Exception:
        # Ignorar errores de limpieza de archivos temporales
        pass
