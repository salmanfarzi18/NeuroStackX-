import os
import yaml
from datetime import datetime

class TrainingService:
    def __init__(self):
        self.dataset_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "vision", "dataset")
        self.models_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "models", "vision")
        os.makedirs(self.models_dir, exist_ok=True)
        self.config_path = os.path.join(self.models_dir, "dataset.yaml")
        self.status = {
            "is_training": False,
            "training_date": None,
            "dataset_size": 0,
            "class_count": 0
        }

    def discover_classes(self):
        classes = []
        if os.path.exists(self.dataset_dir):
            for entry in os.listdir(self.dataset_dir):
                if os.path.isdir(os.path.join(self.dataset_dir, entry)):
                    classes.append(entry)
        return classes

    def generate_dataset_config(self, classes):
        config = {
            "path": self.dataset_dir,
            "train": ".",
            "val": ".",
            "names": {i: name for i, name in enumerate(classes)}
        }
        with open(self.config_path, "w") as f:
            yaml.dump(config, f)
        return config

    def count_dataset_images(self):
        count = 0
        if os.path.exists(self.dataset_dir):
            for root, _, files in os.walk(self.dataset_dir):
                count += len([f for f in files if f.endswith(('.png', '.jpg', '.jpeg'))])
        return count

    def train_yolo(self):
        if self.status["is_training"]:
            return False, "Training is already in progress"

        self.status["is_training"] = True
        try:
            classes = self.discover_classes()
            if not classes:
                self.status["is_training"] = False
                return False, "No classes found in dataset directory"

            self.generate_dataset_config(classes)
            self.status["class_count"] = len(classes)
            self.status["dataset_size"] = self.count_dataset_images()

            # Load a pre-trained YOLOv8n model
            from ultralytics import YOLO

            model = YOLO("yolov8n.pt")
            
            # Train the model
            # We use small epochs for demo purposes so it doesn't block forever
            model.train(data=self.config_path, epochs=1, imgsz=640, project=self.models_dir, name="train", exist_ok=True)

            # Save the best model
            best_model_path = os.path.join(self.models_dir, "train", "weights", "best.pt")
            target_model_path = os.path.join(self.models_dir, "best.pt")
            if os.path.exists(best_model_path):
                import shutil
                shutil.copy(best_model_path, target_model_path)
            
            self.status["training_date"] = datetime.utcnow()
            self.status["is_training"] = False
            return True, "Training completed successfully"
        except Exception as e:
            self.status["is_training"] = False
            return False, str(e)

    def get_status(self):
        # Read from model metadata if not in memory
        target_model_path = os.path.join(self.models_dir, "best.pt")
        if not self.status["training_date"] and os.path.exists(target_model_path):
            self.status["training_date"] = datetime.fromtimestamp(os.path.getmtime(target_model_path))
            classes = self.discover_classes()
            self.status["class_count"] = len(classes)
            self.status["dataset_size"] = self.count_dataset_images()
            
        return {
            "status": "training" if self.status["is_training"] else "idle",
            "message": "Training in progress" if self.status["is_training"] else "Model is ready",
            "training_date": self.status["training_date"],
            "dataset_size": self.status["dataset_size"],
            "class_count": self.status["class_count"]
        }

training_service = TrainingService()
