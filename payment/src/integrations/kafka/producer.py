import json
from aiokafka import AIOKafkaProducer


class KafkaProducer:
    def __init__(self, bootstrap_servers: str):
        self.producer = AIOKafkaProducer(
            bootstrap_servers=bootstrap_servers,
            value_serializer=lambda value: json.dumps(
                value,
                ensure_ascii=False,
            ).encode("utf-8"),
            key_serializer=lambda key: str(key).encode("utf-8"),
        )

    async def start(self):
        await self.producer.start()

    async def send(self, topic: str, message: dict):
        await self.producer.send_and_wait(
            topic,
            value=message,
            key=message["payment_id"],
        )

    async def stop(self):
        await self.producer.stop()
