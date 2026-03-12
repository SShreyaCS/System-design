import asyncio
import json

from pydantic import BaseModel
from aiokafka import AIOKafkaProducer

KAFKA_BOOTSTRAP_SERVERS = "kafka:9092"
TOPIC_NAME = "disease.events"


class Event(BaseModel):
    image_path: str


class KafkaEventProducer:

    def __init__(self, bootstrap_servers: str = KAFKA_BOOTSTRAP_SERVERS):
        self.bootstrap_servers = bootstrap_servers
        self.producer = None

    async def start(self):
        self.producer = AIOKafkaProducer(
            bootstrap_servers=self.bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        )
        await self.producer.start()

    async def stop(self):
        if self.producer:
            await self.producer.stop()

    async def send_event(self, event: Event):
        event_dict = event.model_dump()

        result = await self.producer.send_and_wait(
            TOPIC_NAME,
            value=event_dict
        )

        return {"partition": result.partition, "offset": result.offset}

    async def publish_event(self, event: Event):

        await self.start()
        result = await self.send_event(event)
        print(result)

        await asyncio.sleep(0.5)
        await self.stop()