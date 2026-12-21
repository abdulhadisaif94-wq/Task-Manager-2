from fastapi                 import FastAPI, Form, HTTPException
from fastapi.responses       import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib                 import Path as FilePath
from pydantic                import BaseModel
import sqlite3
from authentication import router as auth_router

app = FastAPI()
connection = sqlite3.connect("tasks.db", check_same_thread=False)

app.include_router(auth_router)

#app.add_middleware(CORSMiddleware,allow_origins = ["null"],allow_methods = ["*"],allow_headers = ["*"],)

cursor = connection.cursor()
cursor.execute("""CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, Title TEXT, Completed INTEGER)""")
cursor.execute("SELECT * FROM tasks")
tasks = cursor.fetchall()
connection.commit()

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
def add_task (Title : str = Form(), Completed : bool = Form()):
    task = Tasks (Title=Title,Completed=Completed)
    cursor.execute("INSERT INTO tasks (Title,Completed) VALUES (?,?)", (task.Title,task.Completed))
    connection.commit()
    return {"message" : f"{task.Title} Added successfully" }

@app.get("/tasks")
def show_tasks ():
    cursor.execute("SELECT * FROM tasks")
    tasks = cursor.fetchall()
    return tasks

@app.put("/complete/{task_id}")
def complete_task(task_id : int):
    cursor.execute ("UPDATE tasks SET Completed = 1 WHERE id = ?", (task_id,))
    connection.commit()
    return {"message": "Updated", "id" : task_id}

@app.delete("/delete/{task_id}")
def delete_task (task_id : int):
    cursor.execute ("DELETE FROM tasks WHERE id = ?", (task_id,))
    connection.commit()
    return {"message" : "Deleted", "id" : task_id}



