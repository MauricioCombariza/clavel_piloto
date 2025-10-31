"""
Script para extraer frames de videos de claveles con muestreo inteligente
Diseñado para maximizar diversidad con mínimo número de imágenes
"""

import cv2
import os
import numpy as np
from pathlib import Path
from typing import Tuple, List
import argparse
from datetime import datetime


class SmartFrameExtractor:
    """
    Extractor de frames con muestreo inteligente para datasets densos
    """
    
    def __init__(self, output_base_dir: str = "data/labeled"):
        self.output_base_dir = Path(output_base_dir)
        self.output_base_dir.mkdir(parents=True, exist_ok=True)
    
    def calculate_frame_difference(self, frame1: np.ndarray, frame2: np.ndarray) -> float:
        """
        Calcula diferencia entre dos frames para detectar cambios significativos
        """
        # Convertir a escala de grises
        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        
        # Calcular diferencia absoluta
        diff = cv2.absdiff(gray1, gray2)
        
        # Retornar promedio de diferencia normalizado
        return np.mean(diff) / 255.0
    
    def extract_frames(
        self,
        video_path: str,
        split: str = "train",
        num_frames: int = 40,
        min_interval_seconds: float = 2.0,
        similarity_threshold: float = 0.05
    ) -> List[str]:
        """
        Extrae frames de un video con muestreo inteligente
        
        Args:
            video_path: Ruta al video MP4
            split: 'train' o 'val'
            num_frames: Número objetivo de frames a extraer
            min_interval_seconds: Intervalo mínimo entre frames (segundos)
            similarity_threshold: Umbral para considerar frames similares (0-1)
        
        Returns:
            Lista de rutas a las imágenes guardadas
        """
        
        video_path = Path(video_path)
        if not video_path.exists():
            raise FileNotFoundError(f"Video no encontrado: {video_path}")
        
        print(f"\n{'='*60}")
        print(f"🎥 Procesando: {video_path.name}")
        print(f"📂 Split: {split}")
        print(f"🎯 Frames objetivo: {num_frames}")
        print(f"{'='*60}\n")
        
        # Abrir video
        cap = cv2.VideoCapture(str(video_path))
        
        # Obtener propiedades del video
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps
        
        print(f"📊 Propiedades del video:")
        print(f"   - FPS: {fps:.2f}")
        print(f"   - Total frames: {total_frames}")
        print(f"   - Duración: {duration:.2f} segundos")
        print(f"   - Resolución: {int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))}x{int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))}")
        
        # Calcular intervalo de frames
        min_frame_interval = int(fps * min_interval_seconds)
        target_frame_interval = max(total_frames // num_frames, min_frame_interval)
        
        print(f"\n🔍 Estrategia de muestreo:")
        print(f"   - Intervalo mínimo: {min_frame_interval} frames ({min_interval_seconds}s)")
        print(f"   - Intervalo objetivo: {target_frame_interval} frames ({target_frame_interval/fps:.2f}s)")
        
        # Crear directorios de salida
        images_dir = self.output_base_dir / "images" / split
        images_dir.mkdir(parents=True, exist_ok=True)
        
        # También crear directorio para labels (vacío por ahora)
        labels_dir = self.output_base_dir / "labels" / split
        labels_dir.mkdir(parents=True, exist_ok=True)
        
        # Generar nombre base para las imágenes
        video_basename = video_path.stem
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        extracted_frames = []
        saved_images = []
        frame_count = 0
        saved_count = 0
        previous_frame = None
        
        print(f"\n🚀 Iniciando extracción...\n")
        
        while cap.isOpened() and saved_count < num_frames:
            ret, frame = cap.read()
            
            if not ret:
                break
            
            # Verificar si es momento de considerar este frame
            if frame_count % target_frame_interval == 0:
                
                # Si es el primer frame, guardarlo directamente
                if previous_frame is None:
                    should_save = True
                else:
                    # Calcular similitud con frame anterior guardado
                    diff = self.calculate_frame_difference(previous_frame, frame)
                    should_save = diff >= similarity_threshold
                    
                    if not should_save:
                        print(f"   ⏭️  Frame {frame_count} muy similar al anterior (diff={diff:.4f}), saltando...")
                
                if should_save:
                    # Generar nombre único
                    frame_filename = f"{video_basename}_{split}_frame_{saved_count:04d}.jpg"
                    frame_path = images_dir / frame_filename
                    
                    # Guardar imagen con alta calidad
                    cv2.imwrite(str(frame_path), frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
                    
                    saved_images.append(str(frame_path))
                    previous_frame = frame.copy()
                    saved_count += 1
                    
                    time_seconds = frame_count / fps
                    print(f"   ✅ Frame {saved_count}/{num_frames} guardado: {frame_filename} (t={time_seconds:.2f}s)")
            
            frame_count += 1
        
        cap.release()
        
        print(f"\n{'='*60}")
        print(f"✨ Extracción completada!")
        print(f"   - Frames procesados: {frame_count}")
        print(f"   - Imágenes guardadas: {saved_count}")
        print(f"   - Directorio: {images_dir}")
        print(f"{'='*60}\n")
        
        return saved_images
    
    def create_classes_file(self):
        """
        Crea el archivo classes.txt con las 8 clases de estados
        """
        classes = [
            "Estado_1_Arroz",
            "Estado_2_Garbanzo",
            "Estado_3_BotonGrande",
            "Estado_4_Bola",
            "Estado_5_BolaGrande",
            "Estado_6_MostrandoColor",
            "Estado_7_PuntoCerrado",
            "Estado_8_PuntoRecto"
        ]
        
        labels_dir = self.output_base_dir / "labels"
        labels_dir.mkdir(parents=True, exist_ok=True)
        
        classes_file = labels_dir / "classes.txt"
        
        with open(classes_file, 'w', encoding='utf-8') as f:
            for cls in classes:
                f.write(f"{cls}\n")
        
        print(f"📝 Archivo de clases creado: {classes_file}")
        print(f"   Total de clases: {len(classes)}")
    
    def generate_summary(self):
        """
        Genera un resumen del dataset creado
        """
        train_images = list((self.output_base_dir / "images" / "train").glob("*.jpg"))
        val_images = list((self.output_base_dir / "images" / "val").glob("*.jpg"))
        
        print(f"\n{'='*60}")
        print(f"📊 RESUMEN DEL DATASET")
        print(f"{'='*60}")
        print(f"📁 Directorio base: {self.output_base_dir}")
        print(f"\n🏋️  Training set:")
        print(f"   - Imágenes: {len(train_images)}")
        print(f"   - Directorio: {self.output_base_dir / 'images' / 'train'}")
        print(f"\n✅ Validation set:")
        print(f"   - Imágenes: {len(val_images)}")
        print(f"   - Directorio: {self.output_base_dir / 'images' / 'val'}")
        print(f"\n📋 Total de imágenes: {len(train_images) + len(val_images)}")
        print(f"{'='*60}\n")
        
        print("📝 PRÓXIMOS PASOS:")
        print("1. Etiquetar las imágenes con una herramienta como:")
        print("   - LabelImg: https://github.com/HumanSignal/labelImg")
        print("   - Roboflow: https://roboflow.com (recomendado)")
        print("   - CVAT: https://www.cvat.ai")
        print(f"\n2. Guardar los archivos .txt en:")
        print(f"   - Train: {self.output_base_dir / 'labels' / 'train'}")
        print(f"   - Val: {self.output_base_dir / 'labels' / 'val'}")
        print(f"\n3. Verificar con: python scripts/validate_dataset.py")


def main():
    parser = argparse.ArgumentParser(
        description="Extrae frames de videos de claveles para crear dataset de entrenamiento",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:

# Extraer frames para training (40 frames, variedad 1)
python scripts/extract_frames_for_labeling.py \\
    --video data/raw/videos/video_variedad1.MP4 \\
    --split train \\
    --num-frames 40

# Extraer frames para validation (15 frames, variedad 2)
python scripts/extract_frames_for_labeling.py \\
    --video data/raw/videos/video_variedad2.MP4 \\
    --split val \\
    --num-frames 15

# Usar intervalo personalizado
python scripts/extract_frames_for_labeling.py \\
    --video data/raw/videos/video.MP4 \\
    --split train \\
    --num-frames 50 \\
    --interval 3.0
        """
    )
    
    parser.add_argument(
        "--video",
        type=str,
        required=True,
        help="Ruta al video MP4 de entrada"
    )
    
    parser.add_argument(
        "--split",
        type=str,
        choices=["train", "val"],
        required=True,
        help="Split del dataset: 'train' o 'val'"
    )
    
    parser.add_argument(
        "--num-frames",
        type=int,
        default=40,
        help="Número de frames a extraer (default: 40 para train, 15 para val)"
    )
    
    parser.add_argument(
        "--interval",
        type=float,
        default=2.0,
        help="Intervalo mínimo entre frames en segundos (default: 2.0)"
    )
    
    parser.add_argument(
        "--similarity",
        type=float,
        default=0.05,
        help="Umbral de similitud para filtrar frames muy parecidos (0-1, default: 0.05)"
    )
    
    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/labeled",
        help="Directorio base de salida (default: data/labeled)"
    )
    
    args = parser.parse_args()
    
    # Crear extractor
    extractor = SmartFrameExtractor(output_base_dir=args.output_dir)
    
    # Extraer frames
    extracted = extractor.extract_frames(
        video_path=args.video,
        split=args.split,
        num_frames=args.num_frames,
        min_interval_seconds=args.interval,
        similarity_threshold=args.similarity
    )
    
    # Crear archivo de clases si no existe
    extractor.create_classes_file()
    
    # Generar resumen
    extractor.generate_summary()
    
    print(f"\n✅ Proceso completado exitosamente!")


if __name__ == "__main__":
    main()
