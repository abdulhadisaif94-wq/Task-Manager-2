from fastapi                 import FastAPI, Form, HTTPException, Depends
from fastapi.responses       import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib                 import Path as FilePath
from pydantic                import BaseModel
from authentication import create_userdb ,get_current_user ,router as auth_router
from contextlib import asynccontextmanager
import sqlite3

@asynccontextmanager
async def lifespan (app:FastAPI):
    conn = sqlite3.connect ("users.db", check_same_thread=False)
    try:
        create_userdb(conn)
    finally:
        conn.close()

app = FastAPI(lifespan=lifespan)
app.include_router(auth_router)

#app.add_middleware(CORSMiddleware,allow_origins = ["null"],allow_methods = ["*"],allow_headers = ["*"],)

def get_db():
    connection = sqlite3.connect ("tasks.db", check_same_thread=False)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
    finally:
        connection.close()

@app.on_event ("startup")
def init_db():
    conn = sqlite3.connect ("tasks.db", check_same_thread=False)
    try:
        cursor = conn.cursor()
        cursor.execute ("""CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, user_id INTEGER, Title TEXT, Completed INTEGER)""")
        conn.commit()
    finally:
        conn.close()

init_db()

class Tasks(BaseModel):
    Title     : str  
    Completed : bool 

@app.get("/")
def home():
    target = (FilePath(__file__).parent / "index.html").resolve()
    if not target.exists():
        raise HTTPException(status_code=404,detail="File not found. ")
    return FileResponse (target)


@app.post("/welcome")
def welcome (username : str = Form (), password : str = Form()):
    return f"Welcome {username}"

@app.post("/add")
def add_task (Title : str = Form(), Completed : bool = Form(),user_id : int = Depends(get_current_user) , conn : sqlite3.Connection = Depends (get_db)):
    task = Tasks (Title=Title,Completed=Completed)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO tasks (user_id ,Title,Completed) VALUES (?,?,?)", (user_id ,task.Title, task.Completed))
    conn.commit()
    return {"message" : f"{task.Title} Added successfully" }

@app.get("/tasks")
def show_tasks (user_id : int = Depends (get_current_user),conn : sqlite3.Connection = Depends (get_db)):
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks WHERE user_id = ?", (user_id,))
    return cursor.fetchall()

@app.put("/complete/{task_id}")
def complete_task(task_id : int ,user_id : int = Depends (get_current_user) , conn : sqlite3.Connection = Depends(get_db)):
    cursor = conn.cursor()
    cursor.execute ("UPDATE tasks SET Completed = 1 WHERE id = ? AND user_id = ?", (task_id,user_id))
    conn.commit()
    return {"message": "Updated", "id" : task_id}

@app.delete("/delete/{task_id}")
def delete_task (task_id : int ,user_id : int = Depends(get_current_user)  ,conn : sqlite3.Connection = Depends(get_db)):
    cursor = conn.cursor()
    cursor.execute ("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id,user_id))
    conn.commit()
    return {"message" : "Deleted", "id" : task_id}



