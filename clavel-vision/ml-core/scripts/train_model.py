# Lenguaje: python (Ejecutado en la GPU remota)
from ultralytics import YOLO
import os

def entrenar_yolov8():
    # 1. Cargar el modelo base YOLOv8-Large
    print("Cargando el modelo YOLOv8-Large...")
    model = YOLO('yolov8l.pt') 

    # 2. Configuración de entrenamiento
    print("Iniciando entrenamiento...")
    results = model.train(
        data='config/data.yaml',  # Archivo de configuración
        epochs=150,               # Número de iteraciones
        imgsz=1280,               # Resolución de la imagen de entrada (ajustado para GPU)
        batch=8,                  # Tamaño del lote (ajustar a la VRAM de la GPU)
        name='clavel_yolov8l_v1', # Nombre del experimento
        device=0,                 # Usar la GPU 0
        patience=50               # Detener si no mejora después de 50 epochs
    )
    
    # El mejor modelo se guardará en runs/detect/clavel_yolov8l_v1/weights/best.pt
    best_model_path = os.path.join(model.trainer.save_dir, 'weights', 'best.pt')
    print(f"\nEntrenamiento completado. Modelo guardado en: {best_model_path}")
    return best_model_path

# --- Ejecución ---
# if __name__ == "__main__":
#     entrenar_yolov8()