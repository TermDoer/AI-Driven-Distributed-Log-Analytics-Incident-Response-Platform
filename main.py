from fastapi import FastAPI
import asyncio
from aiokafka import AIOKafkaConsumer
from elasticsearch import AsyncElasticsearch
from elasticsearch.helpers import async_bulk
from prometheus_fastapi_instrumentator import Instrumentator
from collectors.file_collector import tail_file

app = FastAPI()
Instrumentator().instrument(app).expose(app)
es = AsyncElasticsearch("http://localhost:9200")

messages = []
lock = asyncio.Lock()
tail_task: asyncio.Task | None = None
kafka_task: asyncio.Task | None = None


async def kafka_listener():
    consumer = AIOKafkaConsumer(
        "logs.raw",
        bootstrap_servers="localhost:9092",
        group_id="api-group"
    )

    try:
        await consumer.start()

        async for msg in consumer:
            async with lock:
                messages.append({
                    "_index": "application-logs",
                    "_source": msg.value.decode()
                })

                if len(messages) >= 10:
                    await async_bulk(es, messages)
                    messages.clear()

    except Exception as e:
        print("Kafka error:", e)

    finally:
        await consumer.stop()


@app.on_event("startup")
async def startup():
    global tail_task, kafka_task

    if not await es.indices.exists(index="application-logs"):
        await es.indices.create(index="application-logs")

    tail_task = asyncio.create_task(tail_file("app.log"))
    kafka_task = asyncio.create_task(kafka_listener())


@app.on_event("shutdown")
async def shutdown():
    global tail_task, kafka_task

    for task in (tail_task, kafka_task):
        if task is not None and not task.done():
            task.cancel()

    if tail_task is not None:
        try:
            await tail_task
        except asyncio.CancelledError:
            pass

    if kafka_task is not None:
        try:
            await kafka_task
        except asyncio.CancelledError:
            pass


@app.get("/")
async def root():
    return {"status": "ok"}


@app.get("/logs")
async def get_logs(level: str = None):
    async with lock:
        #     return {
        #         "ok": True,
        #         "number": number,
        #         "count": len(messages),
        #         "logs": list(messages[::-1][:number][::-1])
        #     }
        query = {"match_all": {}}

        if level:
            query = {
                "term": {
                    "level.keyword": level
                }
            }

        response = await es.search(
            index="application-logs",
            query=query
        )

        return [
            hit["_source"]
            for hit in response["hits"]["hits"]
        ]


@app.get("/logs/range")
async def get_logs_range(
    start: str = None,
    end: str = None
):

    query = {
        "range": {
            "timestamp": {
                "gte": start,
                "lte": end
            }
        }
    }

    response = await es.search(
        index="application-logs",
        query=query
    )

    return [
        hit["_source"]
        for hit in response["hits"]["hits"]
    ]


@app.get("/search")
async def search_logs(q: str = ""):
    query = {
        "multi_match": {
            "query": q,
            "fields": [
                "message",
                "level"
            ]
        }
    }

    response = await es.search(
        index="application-logs",
        query=query
    )

    return [
        hit["_source"]
        for hit in response["hits"]["hits"]
    ]

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000)
