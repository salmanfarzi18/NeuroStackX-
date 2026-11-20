import os
import shutil
import pandas as pd
from ultralytics import YOLO

def run_training():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    yaml_path = os.path.join(base_dir, "dataset.yaml")
    project_dir = os.path.join(base_dir, "runs")
    models_dir = os.path.join(os.path.dirname(base_dir), "models", "vision")
    os.makedirs(models_dir, exist_ok=True)
    
    # Pre-trained model
    # Look for yolov8n.pt in root, or download
    root_dir = os.path.dirname(base_dir)
    yolo_model_path = os.path.join(root_dir, "yolov8n.pt")
    if not os.path.exists(yolo_model_path):
        yolo_model_path = "yolov8n.pt"

    print("Loading YOLO model...")
    model = YOLO(yolo_model_path)
    
    print("Starting training...")
    # Using smaller epochs/imgsz if we want to run it super fast for testing, but prompt says:
    # epochs=50, imgsz=640, batch=8
    # NOTE: Training 50 epochs on CPU might take some time, but we follow the prompt constraints.
    results = model.train(
        data=yaml_path,
        epochs=50,
        imgsz=640,
        batch=8,
        project=project_dir,
        name="jimjam_model",
        exist_ok=True
    )
    
    print("Training finished.")
    
    # The best model will be saved in runs/jimjam_model/weights/best.pt
    best_weights_path = os.path.join(project_dir, "jimjam_model", "weights", "best.pt")
    target_weights_path = os.path.join(models_dir, "best.pt")
    
    if os.path.exists(best_weights_path):
        shutil.copy2(best_weights_path, target_weights_path)
        print(f"Copied best model to {target_weights_path}")
    else:
        print(f"Error: Could not find trained weights at {best_weights_path}")

    # Generate training report
    csv_path = os.path.join(project_dir, "jimjam_model", "results.csv")
    precision = "N/A"
    recall = "N/A"
    map50 = "N/A"
    map50_95 = "N/A"
    
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
        df.columns = [c.strip() for c in df.columns]
        last_epoch = df.iloc[-1]
        precision = f"{last_epoch.get('metrics/precision(B)', 0):.4f}"
        recall = f"{last_epoch.get('metrics/recall(B)', 0):.4f}"
        map50 = f"{last_epoch.get('metrics/mAP50(B)', 0):.4f}"
        map50_95 = f"{last_epoch.get('metrics/mAP50-95(B)', 0):.4f}"

    report = f"""# YOLOv8 Training Validation Report

## Configuration
- **Model**: YOLOv8n
- **Epochs**: 50
- **Image Size**: 640
- **Batch Size**: 8

## Final Validation Metrics (Epoch 50)
- **Precision**: {precision}
- **Recall**: {recall}
- **mAP50**: {map50}
- **mAP50-95**: {map50_95}

## Artifacts
The optimal weights have been preserved and stored at `models/vision/best.pt`.
"""
    with open(os.path.join(root_dir, "training_report.md"), "w") as f:
        f.write(report)
        
    print("Report generated.")

if __name__ == "__main__":
    run_training()
