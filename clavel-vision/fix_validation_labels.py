# Lenguaje: python
import os
from pathlib import Path

print("Iniciando generación de etiquetas vacías para la carpeta 'val'...")

# --- Configuración de Rutas (Usando tu ruta preferida) ---
DATASET_ROOT = Path("data/labeled_dataset")

IMAGES_PATH = DATASET_ROOT / "images" / "val"
LABELS_PATH = DATASET_ROOT / "labels" / "val"

# 1. Crear la carpeta de etiquetas si aún no existe
LABELS_PATH.mkdir(parents=True, exist_ok=True)
print(f"Buscando imágenes en: {IMAGES_PATH.resolve()}")

try:
    # 2. Listar todas las imágenes en el set de validación
    image_files = [f for f in os.listdir(IMAGES_PATH) if f.endswith(('.jpg', '.jpeg', '.png'))]
except FileNotFoundError:
    print(f"❌ ERROR: No se encontró el directorio de imágenes: {IMAGES_PATH.resolve()}")
    image_files = []

if not image_files:
    print("❌ No se encontraron imágenes en la carpeta de validación.")
else:
    print(f"Se encontraron {len(image_files)} imágenes de validación. Creando etiquetas vacías...")
    
    generated_count = 0
    for img_file in image_files:
        # 3. Crear el nombre del archivo de etiqueta (.txt)
        label_filename = img_file.rsplit('.', 1)[0] + '.txt'
        label_path = LABELS_PATH / label_filename
        
        # 4. Crear el archivo .txt vacío (solo si no existe)
        if not label_path.exists():
            with open(label_path, 'w') as f:
                pass
            generated_count += 1
            
    print(f"✅ Proceso finalizado. Se generaron {generated_count} archivos .txt vacíos.")
