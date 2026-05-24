import asyncio
import json
from pathlib import Path
from aiokafka import AIOKafkaProducer
from datetime import datetime

KAFKA_TOPIC = "logs.raw"
producer: AIOKafkaProducer | None = None
producer_lock = asyncio.Lock()


async def get_producer() -> AIOKafkaProducer:
    global producer
    async with producer_lock:
        if producer is None:
            producer = AIOKafkaProducer(
                bootstrap_servers="localhost:9092"
            )
            await producer.start()
    return producer


async def stop_producer() -> None:
    global producer
    async with producer_lock:
        if producer is not None:
            try:
                await producer.stop()
            finally:
                producer = None


async def send_log(line, path):
    try:
        producer = await get_producer()
        event = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": line.strip().split(":")[0],
            "source": "file",
            "path": path,
            "message": line.strip()
        }

        await producer.send_and_wait(
            KAFKA_TOPIC,
            json.dumps(event).encode()
        )
    except Exception as e:
        print("Kafka send error:", e)


async def tail_file(path: str):
    file = Path(__file__).parent.parent / path
    try:
        with open(file, "r") as f:
            f.seek(0, 2)  # move to EOF

            while True:
                line = f.readline()

                if not line:
                    await asyncio.sleep(0.1)
                    continue

                await send_log(line, str(file))
    finally:
        await stop_producer()
