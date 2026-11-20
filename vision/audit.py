from ultralytics import YOLO
import os

model_path = r"C:\project\Multi-Agent AI-Powered Warehouse\models\vision\best.pt"
last_path = r"C:\project\Multi-Agent AI-Powered Warehouse\models\vision\last.pt"
print(f"best.pt exists: {os.path.exists(model_path)}")
print(f"last.pt exists: {os.path.exists(last_path)}")

if os.path.exists(model_path):
    model = YOLO(model_path)
    print("model.names:", model.names)
    
    # Predict one training image
    train_dir = r"C:\project\Multi-Agent AI-Powered Warehouse\vision\train\images"
    if os.path.exists(train_dir):
        imgs = os.listdir(train_dir)
        if imgs:
            img_path = os.path.join(train_dir, imgs[0])
            results = model(img_path)
            print("Prediction Results:")
            for r in results:
                for box in r.boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    print(f"Detected class: {model.names[cls_id]} ({cls_id}) | Confidence: {conf:.2f}")
