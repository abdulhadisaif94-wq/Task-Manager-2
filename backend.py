from fastapi                 import FastAPI, Form, HTTPException, Depends
from fastapi.responses       import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib                 import Path as FilePath
from pydantic                import BaseModel
from authentication import create_userdb ,get_current_user ,router as auth_router
from contextlib import asynccontextmanager
import sqlite3

def init_tasksdb():
    conn = sqlite3.connect ("tasks.db", check_same_thread=False)
    try:
        cursor = conn.cursor()
        cursor.execute ("""
        CREATE TABLE IF NOT EXISTS tasks(
        id INTEGER PRIMARY KEY,
        UserTaskNumber INTEGER, 
        user_id INTEGER NOT NULL,
        Title TEXT,
        Completed INTEGER,
        UNIQUE (user_id, UserTaskNumber)
        )""")
        conn.commit()
    finally:
        conn.close()

@asynccontextmanager
async def lifespan (app:FastAPI):
    user_conn = sqlite3.connect ("users.db", check_same_thread=False)
    try:
        create_userdb(user_conn)
    finally:
        user_conn.close()
    init_tasksdb()
    yield

app = FastAPI(lifespan=lifespan)
app.include_router(auth_router)

def get_db():
    connection = sqlite3.connect ("tasks.db", check_same_thread=False)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
    finally:
        connection.close()

class Tasks(BaseModel):
    Title     : str
    Completed : bool

@app.get("/")
def home():
    target = (FilePath(__file__).parent / "index.html").resolve()
    if not target.exists():
        raise HTTPException(status_code=404,detail="File not found. ")
    return FileResponse (target)

@app.get("/app.js")
def serve_app_js():
    target = (FilePath(__file__).parent / "app.js").resolve()
    if not target.exists():
        raise HTTPException(status_code=404, detail="app.js not found.")
    return FileResponse(target, media_type="application/javascript")

@app.post("/add")
def add_task (
    Title: str = Form(min_length=1),
    Completed: bool = Form(False),
    user_id: int = Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db),
):
    Title = Title.strip()
    if not Title:
        raise HTTPException(status_code=422, detail="Title cannot be empty.")
    task = Tasks (Title=Title,Completed=Completed)
    cursor = conn.cursor()
    next_num = cursor.execute(
        """SELECT COALESCE(MAX(UserTaskNumber), 0) + 1
        FROM tasks
        WHERE user_id = ?""",
        (user_id,),
    ).fetchone()[0]
    cursor.execute(
        "INSERT INTO tasks (user_id, Title, UserTaskNumber, Completed) VALUES (?, ?, ?, ?)",
        (user_id, task.Title, next_num, int(task.Completed)),
    )
    conn.commit()
    return {"message" : f"{task.Title} Added successfully" }

@app.get("/tasks")
def show_tasks (user_id : int = Depends (get_current_user),conn : sqlite3.Connection = Depends (get_db)):
    cursor = conn.cursor()
    rows = cursor.execute(
        """SELECT id, UserTaskNumber, user_id, Title, Completed 
        FROM tasks WHERE user_id = ? ORDER BY UserTaskNumber""", 
        (user_id,)).fetchall()
    return [dict(row) for row in rows]

@app.put("/complete/{task_id}")
def complete_task(task_id : int ,user_id : int = Depends (get_current_user) , conn : sqlite3.Connection = Depends(get_db)):
    cursor = conn.cursor()
    cursor.execute ("UPDATE tasks SET Completed = 1 WHERE id = ? AND user_id = ?", (task_id,user_id))
    conn.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404,detail="No such task found.")
    return {"message": "Updated", "id" : task_id}

@app.delete("/delete/{task_id}")
def delete_task (task_id : int ,user_id : int = Depends(get_current_user)  ,conn : sqlite3.Connection = Depends(get_db)):
    cursor = conn.cursor()
    cursor.execute ("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id,user_id))
    conn.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404,detail="No such task found.")
    return {"message" : "Deleted", "id" : task_id}



