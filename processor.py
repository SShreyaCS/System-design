import asyncio
import json
import uuid
import random

from aiokafka import AIOKafkaConsumer
from pydantic import BaseModel

from sqlalchemy import create_engine, Column, String, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, sessionmaker


# Kafka configuration
KAFKA_BOOTSTRAP_SERVERS = "kafka:9092"
TOPIC_NAME = "disease.events"
CONSUMER_GROUP = "disease_detection_group"


# Database configuration
DATABASE_URL = "postgresql://agriadmin:agriadmin123@db_service:5432/agri_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()


# -----------------------------
# Database Model
# -----------------------------
class DiseasePrediction(Base):
    __tablename__ = "disease_prediction"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    image_path = Column(String)
    prediction_detail = Column(String)
    healthy = Column(Boolean)


# Create table
Base.metadata.create_all(bind=engine)


# -----------------------------
# Kafka Event Model
# -----------------------------
class Event(BaseModel):
    image_path: str


# -----------------------------
# Mock Disease Detection
# -----------------------------
def predict_disease(image_path):

    healthy = random.choice([True, False])

    if healthy:
        detail = "Plant is healthy"
    else:
        detail = "Disease detected"

    return healthy, detail


# -----------------------------
# Kafka Consumer
# -----------------------------
class KafkaEventConsumer:

    def __init__(self):
        self.consumer = None

    async def start(self):

        while True:
            try:
                print("Connecting to Kafka...", flush=True)

                self.consumer = AIOKafkaConsumer(
                    TOPIC_NAME,
                    bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
                    group_id=CONSUMER_GROUP,
                    value_deserializer=lambda v: json.loads(v.decode("utf-8")),
                    auto_offset_reset="earliest",
                )

                await self.consumer.start()

                print("Connected to Kafka!", flush=True)
                break

            except Exception as e:
                print("Kafka not ready yet. Retrying in 5 seconds...", flush=True)
                await asyncio.sleep(5)

    async def stop(self):
        if self.consumer:
            await self.consumer.stop()

    # -----------------------------
    # Store Prediction in Database
    # -----------------------------
    def store_prediction(self, image_path, detail, healthy):

        db = SessionLocal()

        try:
            record = DiseasePrediction(
                image_path=image_path,
                prediction_detail=detail,
                healthy=healthy
            )

            db.add(record)
            db.commit()

            print(
                f"Stored in DB -> Image: {image_path}, Healthy: {healthy}",
                flush=True
            )

        except Exception as e:
            db.rollback()
            print("DB Error:", e)

        finally:
            db.close()

    # -----------------------------
    # Process Kafka Events
    # -----------------------------
    async def process_events(self):

        await self.start()

        try:
            print("Waiting for Kafka events...", flush=True)

            async for msg in self.consumer:

                event_data = msg.value
                event = Event(**event_data)

                healthy, detail = predict_disease(event.image_path)

                self.store_prediction(event.image_path, detail, healthy)

                print(
                    f"NOTIFICATION -> Image: {event.image_path} | Healthy: {healthy} | Detail: {detail}",
                    flush=True
                )

        finally:
            await self.stop()


# -----------------------------
# Main Runner
# -----------------------------
if __name__ == "__main__":
    asyncio.run(KafkaEventConsumer().process_events())