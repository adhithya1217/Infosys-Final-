import os
import uuid
import shutil
from typing import Tuple

import torch
import cv2
import numpy as np
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from ultralytics import YOLO
from ultralytics.nn.tasks import DetectionModel
from torch.serialization import add_safe_globals
import torch.nn as nn
try:
    # Import concrete module classes explicitly (works across Ultralytics versions)
    from ultralytics.nn.modules import (
        Conv, C2f, SPPF, Bottleneck, C3, C3Ghost, C3TR, SPP, Focus, Detect
    )
    ULTRA_CLASSES = [Conv, C2f, SPPF, Bottleneck, C3, C3Ghost, C3TR, SPP, Focus, Detect]
except Exception:
    ULTRA_CLASSES = []
from transformers.models.vits import VitsModel
from transformers import AutoTokenizer as TtsTokenizer
import soundfile as sf



OUTPUT_DIR = os.path.join(os.getcwd(), "outputs")
os.makedirs(OUTPUT_DIR, exist_ok=True)


app = FastAPI(title="Blind Assist AI API", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/outputs", StaticFiles(directory=OUTPUT_DIR), name="outputs")


class ProcessResponse(BaseModel):
    video_url: str
    audio_url: str


def _load_models():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    # Allowlist ultralytics DetectionModel for PyTorch >= 2.6 safe loading
    try:
        safe_list = [DetectionModel, nn.Sequential] + ULTRA_CLASSES
        add_safe_globals(safe_list)
    except Exception:
        pass
    try:
        model = YOLO("yolov8n.pt")
    except Exception:
        # If local weights are incompatible/corrupted, delete and let Ultralytics fetch official weights
        try:
            if os.path.exists("yolov8n.pt"):
                os.remove("yolov8n.pt")
        except Exception:
            pass
        model = YOLO("yolov8n.pt")
    tts_model = VitsModel.from_pretrained("facebook/mms-tts-eng").to(device)
    tts_tokenizer = TtsTokenizer.from_pretrained("facebook/mms-tts-eng")
    return device, model, tts_model, tts_tokenizer


DEVICE, DETECT_MODEL, TTS_MODEL, TTS_TOKENIZER = _load_models()
OBJECT_REAL_HEIGHT = {"person": 1.7, "car": 1.5, "bus": 3.0, "dog": 0.5, "cat": 0.3, "bench": 1.0}


def _narrate(labels: list) -> str:
    narrations = {
        "person": "There is a person ahead. Please stay alert.",
        "car": "There is a car nearby. Be cautious.",
        "bus": "There is a bus approaching. Stay safe.",
        "dog": "There is a dog nearby. Please be careful.",
        "cat": "There is a cat nearby. Watch your step.",
    }
    if not labels:
        return ""
    return " ".join(narrations.get(lbl.lower(), f"A {lbl} was detected.") for lbl in labels)


def _tts_to_wav(text: str, path: str) -> str:
    if not text:
        # Create a silent placeholder
        sf.write(path, np.zeros(16000, dtype=np.int16), samplerate=16000)
        return path
    inputs = TTS_TOKENIZER(text, return_tensors="pt").to(DEVICE)
    with torch.no_grad():
        output = TTS_MODEL(**inputs)
    wav_array = output.waveform[0].cpu().numpy()
    wav_int16 = (wav_array * 32767).astype(np.int16)
    sf.write(path, wav_int16, samplerate=16000)
    return path


def _draw_boxes(frame, results, focal_length: int = 800):
    for box, cls in zip(results.boxes.xyxy.cpu().numpy(), results.boxes.cls.cpu().numpy()):
        x1, y1, x2, y2 = box.astype(int)
        label = results.names[int(cls)]
        h_real = OBJECT_REAL_HEIGHT.get(label.lower())
        if h_real:
            h_img = max(1, y2 - y1)
            dist = (h_real * focal_length) / h_img
            text = f"{label}: {dist:.1f}m"
            color = (0, 0, 255) if dist < 3 else (0, 255, 0) if dist < 7 else (255, 0, 0)
        else:
            text, color = label, (0, 255, 255)
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
        cv2.putText(frame, text, (x1, max(0, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    return frame


def process_video(input_path: str, frame_skip: int = 5) -> Tuple[str, str]:
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise RuntimeError("Failed to open video")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    width, height = int(cap.get(3)), int(cap.get(4))

    # Try to open an H.264 writer first for browser compatibility; fallback to mp4v, then avi
    base_id = str(uuid.uuid4())
    temp_video = os.path.join(OUTPUT_DIR, f"{base_id}.mp4")
    fourcc_list = [("avc1", ".mp4"), ("mp4v", ".mp4"), ("XVID", ".avi")]
    out = None
    ext_used = ".mp4"
    for fourcc_name, ext in fourcc_list:
        candidate = os.path.join(OUTPUT_DIR, f"{base_id}{ext}")
        writer = cv2.VideoWriter(candidate, cv2.VideoWriter_fourcc(*fourcc_name), max(1, fps / frame_skip), (width, height))
        if writer is not None and writer.isOpened():
            temp_video = candidate
            out = writer
            ext_used = ext
            break
    if out is None:
        raise RuntimeError("Failed to initialize video writer. H.264/mp4v/XVID unavailable.")

    audio_path = os.path.join(OUTPUT_DIR, f"{uuid.uuid4()}_narration.wav")
    last_narration = ""
    frame_id = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if frame_id % frame_skip == 0:
            results = DETECT_MODEL(frame)[0]
            labels = [results.names[int(c)] for c in results.boxes.cls.cpu().numpy().astype(int)]
            frame = _draw_boxes(frame, results)
            narration = _narrate(labels)
            if narration and narration != last_narration:
                _tts_to_wav(narration, audio_path)
                last_narration = narration
            for _ in range(frame_skip):
                out.write(frame)
        frame_id += 1

    cap.release()
    out.release()

    # Ensure at least a silent audio file exists
    if not os.path.exists(audio_path):
        sf.write(audio_path, np.zeros(16000, dtype=np.int16), samplerate=16000)

    # Return OpenCV-rendered video and separate audio path (no muxing)
    return temp_video, audio_path


@app.post("/api/process", response_model=ProcessResponse)
async def process_endpoint(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
    suffix = os.path.splitext(file.filename)[1].lower()
    if suffix not in {'.mp4', '.mov', '.avi', '.mkv'}:
        raise HTTPException(status_code=400, detail="Unsupported format")

    tmp_path = os.path.join(OUTPUT_DIR, f"{uuid.uuid4()}{suffix}")
    with open(tmp_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        video_out, audio_out = process_video(tmp_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    video_url = f"/outputs/{os.path.basename(video_out)}"
    audio_url = f"/outputs/{os.path.basename(audio_out)}"
    return ProcessResponse(video_url=video_url, audio_url=audio_url)


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)


