import requests
import base64
import os
import json

def run_test():
    img_path = r"c:\project\Multi-Agent AI-Powered Warehouse\vision\train\images\jimjam_001.jpg.jpeg"
    with open(img_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()

    url = "http://localhost:8000/api/vision/capture"
    payload = {"image_data": img_b64}
    
    print("Sending request to", url)
    response = requests.post(url, json=payload)
    if response.status_code == 200:
        data = response.json()
        print(json.dumps(data, indent=2))
    else:
        print(f"Error {response.status_code}: {response.text}")

if __name__ == "__main__":
    run_test()
