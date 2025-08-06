from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import redis.asyncio as redis
import uuid
from database import database
from models import todos
from sqlalchemy import select

app = FastAPI()
r = redis.Redis(host="redis", port=6379, decode_responses=True)

@app.on_event("startup")
async def startup():
    await database.connect()

@app.on_event("shutdown")
async def shutdown():
    await database.disconnect()

class TodoItem(BaseModel):
    id: str = None
    title: str
    completed: bool = False

# Create a new todo item
@app.post("/todos/", response_model=TodoItem)
async def create_todo(item: TodoItem):
    item.id = str(uuid.uuid4())
    
    # Store in Redis with 60 seconds TTL
    await r.set(item.id, item.json(), ex=60)

    # Store in PostgreSQL permanently
    query = todos.insert().values(**item.dict())
    await database.execute(query)
    return item

# List all todo items
@app.get("/todos/", response_model=List[TodoItem])
async def list_todos():
    keys = await r.keys("*")
    if keys:
        return [TodoItem.parse_raw(await r.get(k)) for k in keys]
    # If Redis is empty, fetch from PostgreSQL
    query = select(todos)
    rows = await database.fetch_all(query)
    return [TodoItem(**dict(row)) for row in rows]

# Update an existing todo item
@app.put("/todos/{todo_id}", response_model=TodoItem)
async def update_todo(todo_id: str, updated: TodoItem):
    # Check if the todo exists in PostgreSQL
    query = select(todos).where(todos.c.id == todo_id)
    result = await database.fetch_one(query)
    if not result:
        raise HTTPException(status_code=404, detail="Todo item not found")

    updated.id = todo_id

    # Update Redis with 60 seconds TTL
    await r.set(todo_id, updated.json(), ex=60)

    # Update PostgreSQL
    update_query = todos.update().where(todos.c.id == todo_id).values(
        title=updated.title,
        completed=updated.completed
    )
    await database.execute(update_query)
    return updated

# Delete a todo item
@app.delete("/todos/{todo_id}")
async def delete_todo(todo_id: str):
    # Delete from PostgreSQL
    delete_query = todos.delete().where(todos.c.id == todo_id)
    result = await database.execute(delete_query)

    if result == 0:
        raise HTTPException(status_code=404, detail="Todo item not found")

    # Delete from Redis
    await r.delete(todo_id)

    return {"message": "Todo item deleted"}
