from fastapi import FastAPI, APIRouter, UploadFile, File
from pydantic import BaseModel
import uuid
import os

from ingestion import Event, KafkaEventProducer

app = FastAPI()
app_v1 = APIRouter(prefix="/api/v1", tags=["v1"])

UPLOAD_DIR = "images"
os.makedirs(UPLOAD_DIR, exist_ok=True)

class ImageEvent(BaseModel):
    image_path: str


@app_v1.post("/detect-disease")
async def detect_disease(image: UploadFile = File(...)):

    file_id = str(uuid.uuid4())
    file_path = f"{UPLOAD_DIR}/{file_id}.jpg"

    with open(file_path, "wb") as buffer:
        buffer.write(await image.read())

    event = Event(image_path=file_path)

    producer = KafkaEventProducer()
    await producer.publish_event(event)

    return {"message": "Image uploaded and event sent to Kafka"}


app.include_router(app_v1)