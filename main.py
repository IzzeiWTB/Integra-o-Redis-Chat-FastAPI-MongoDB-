import os
import json
import asyncio
from datetime import datetime
from typing import List, Dict

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
import motor.motor_asyncio
import redis.asyncio as redis


app = FastAPI()

MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

mongo_client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_URL)
db = mongo_client.chat_db
redis_conn = redis.from_url(REDIS_URL, decode_responses=True)


MESSAGES_TO_CACHE = 50

class Message(BaseModel):
    room: str
    user: str
    text: str
    timestamp: str = None

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, room: str):
        await websocket.accept()
        if room not in self.active_connections:
            self.active_connections[room] = set()
        self.active_connections[room].add(websocket)

    def disconnect(self, websocket: WebSocket, room: str):
        if room in self.active_connections:
            self.active_connections[room].remove(websocket)
            if not self.active_connections[room]:
                del self.active_connections[room]

manager = ConnectionManager()


async def get_recent_messages(room: str) -> List[str]:
    """Busca as últimas 50 mensagens do cache do Redis."""
    key = f"chat:{room}:recent"
    return await redis_conn.lrange(key, 0, MESSAGES_TO_CACHE - 1)

async def add_message_to_cache(room: str, message_json: str):
    """Adiciona uma mensagem ao cache e mantém a lista com 50 mensagens."""
    key = f"chat:{room}:recent"
    await redis_conn.lpush(key, message_json)
    await redis_conn.ltrim(key, 0, MESSAGES_TO_CACHE - 1)

async def publish_message(room: str, message_json: str):
    """Publica uma mensagem no canal Pub/Sub do Redis."""
    channel = f"chat:{room}"
    await redis_conn.publish(channel, message_json)


async def save_message_to_db(message: Message):
    """Salva a mensagem no MongoDB para persistência durável."""
    await db.messages.insert_one(message.dict())

async def message_listener(websocket: WebSocket, room: str):
    """Escuta por novas mensagens no canal Pub/Sub do Redis e as envia para o cliente."""
    channel = f"chat:{room}"
    pubsub = redis_conn.pubsub()
    await pubsub.subscribe(channel)
    try:
        while True:
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if message and "data" in message:
                await websocket.send_text(message["data"])
    except asyncio.CancelledError:
        await pubsub.unsubscribe(channel)
    except Exception as e:
        print(f"Erro no listener: {e}")
        await pubsub.unsubscribe(channel)


@app.websocket("/ws/{room}/{user}")
async def websocket_endpoint(websocket: WebSocket, room: str, user: str):
    await manager.connect(websocket, room)
    
    listener_task = asyncio.create_task(message_listener(websocket, room))

    try:
        recent_messages_json = await get_recent_messages(room)
        for msg_json in reversed(recent_messages_json):
            await websocket.send_text(msg_json)

        while True:
            data = await websocket.receive_text()
            message = Message(
                room=room, 
                user=user, 
                text=data, 
                timestamp=datetime.utcnow().isoformat() + "Z"
            )
            message_json = message.json()

            await save_message_to_db(message)

            await add_message_to_cache(room, message_json)
            
            await publish_message(room, message_json)

    except WebSocketDisconnect:
        print(f"Cliente {user} desconectado da sala {room}")
    except Exception as e:
        print(f"Erro no WebSocket: {e}")
    finally:
        listener_task.cancel()
        manager.disconnect(websocket, room)
        print(f"Conexão para {user} na sala {room} fechada.")


RATE_LIMIT_COUNT = 10
RATE_LIMIT_PERIOD = 60

async def is_rate_limited(user: str) -> bool:
    key = f"rate_limit:{user}"
    count = await redis_conn.incr(key)
    if count == 1:
        await redis_conn.expire(key, RATE_LIMIT_PERIOD)
    return count > RATE_LIMIT_COUNT

async def add_user_to_room(room: str, user: str):
    key = f"presence:{room}"
    await redis_conn.sadd(key, user)

async def remove_user_from_room(room: str, user: str):
    key = f"presence:{room}"
    await redis_conn.srem(key, user)

async def get_online_users(room: str) -> List[str]:
    key = f"presence:{room}"
    return await redis_conn.smembers(key)

@app.get("/")
async def read_root():
    return {"message": "Servidor de Chat está online e esperando conexões WebSocket em /ws/{room}/{user}"}

