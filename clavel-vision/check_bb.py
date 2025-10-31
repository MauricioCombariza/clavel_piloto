import os
from pathlib import Path

print("Inicio del programa de verificación")

# --- Configuración de Rutas (Usando tu ruta preferida) ---
DATASET_ROOT = Path("data/labeled_dataset")

IMAGES_TRAIN_PATH = DATASET_ROOT / "images" / "train"
LABELS_TRAIN_PATH = DATASET_ROOT / "labels" / "train"

def get_label_stems(path):
    """Obtiene los nombres base de los archivos .txt, excluyendo archivos auxiliares."""
    
    # 1. Lista todos los archivos .txt
    label_files = [f for f in os.listdir(path) if f.endswith('.txt')]
    
    # 2. Excluye archivos que no son etiquetas de imágenes (como classes.txt)
    valid_label_files = [f for f in label_files if f not in ('classes.txt', 'readme.txt', '.DS_Store')]
    
    # 3. Retorna solo el nombre base sin la extensión
    return set(f.rsplit('.', 1)[0] for f in valid_label_files)

# --------------------------------------------------------------------------------

print(f"--- Verificación de Integridad del Set de Entrenamiento (Train) ---")
print(f"Imágenes (.jpg) en: {IMAGES_TRAIN_PATH.resolve()}")
print(f"Etiquetas (.txt) en: {LABELS_TRAIN_PATH.resolve()}\n")

# 1. Obtener la lista de nombres base de las imágenes (.jpg)
try:
    image_stems = set(f.rsplit('.', 1)[0] for f in os.listdir(IMAGES_TRAIN_PATH) if f.endswith(('.jpg', '.jpeg', '.png')))
    # 2. Obtener la lista de nombres base de las etiquetas (.txt) - Usando la función corregida
    label_stems = get_label_stems(LABELS_TRAIN_PATH)
except FileNotFoundError as e:
    print(f"❌ ERROR al acceder a la ruta de Train: {e}. Asegúrate de ejecutar el script desde el lugar correcto.")
    image_stems = set()
    label_stems = set()


# 3. Comparar: Encontrar qué imágenes NO tienen un archivo .txt correspondiente
missing_labels = image_stems - label_stems

if missing_labels:
    print(f"🚨 ¡ADVERTENCIA! Faltan archivos de etiqueta (.txt) para {len(missing_labels)} imágenes.")
    print("Acción: Debes etiquetar estas imágenes en LabelImg o crear archivos .txt vacíos si no tienen objetos:")
    
    # Mostrar hasta 10 archivos faltantes como ejemplo
    for i, stem in enumerate(list(missing_labels)[:10]):
        print(f"    - {stem}.jpg")
    if len(missing_labels) > 10:
        print("    ... (y más)")
else:
    print("✅ ¡ÉXITO! Todas las imágenes en 'images/train' tienen un archivo '.txt' correspondiente en 'labels/train'.")

# --------------------------------------------------------------------------------

print("\n--- Verificación de Contenido del Set de Validación (Val) ---")

IMAGES_VAL_PATH = DATASET_ROOT / "images" / "val"
LABELS_VAL_PATH = DATASET_ROOT / "labels" / "val"

try:
    # Contar las imágenes y las etiquetas de validación
    val_images_stems = [f.rsplit('.', 1)[0] for f in os.listdir(IMAGES_VAL_PATH) if f.endswith(('.jpg', '.jpeg', '.png'))]
    # Contar las etiquetas usando la función corregida
    val_labels_stems = get_label_stems(LABELS_VAL_PATH)

    if len(val_images_stems) == len(val_labels_stems):
        print("✅ La cantidad de archivos .jpg en 'val' coincide con la cantidad de archivos .txt en 'labels/val'.")
        print("El set de validación está configurado correctamente.")
    else:
        print(f"❌ ERROR: La cantidad de archivos en 'val' no coincide.")
        print(f"Imágenes (.jpg): {len(val_images_stems)}, Etiquetas (.txt): {len(val_labels_stems)}")
        print("Acción: EJECUTAR 'fix_validation_labels.py' para corregirlo.")
        
except FileNotFoundError as e:
    print(f"❌ ERROR al acceder a la ruta de Val: {e}. Asegúrate de que el directorio exista.")
