from typing import Annotated, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

import models
from database import SessionLocal, engine
from models import Todo, Users
from router import admin, auth
from router.auth import get_current_user

app = FastAPI()

class TodoRequest(BaseModel):
    id : int
    title : str
    description : str = Field (max_length=100)
    priority : int = Field(gt = 0, lt = 6)
    completed : bool
    
class TodoUpdateRequest(BaseModel):
    title : Optional[str] = Field(default=None)
    description : Optional[str] = Field (default = None, max_length=100)
    priority : Optional[int] = Field(default=None, gt = 0, lt = 6)
    completed : Optional[bool] = Field(default=None)

models.Base.metadata.create_all(bind=engine)

app.include_router(auth.router)
app.include_router(admin.router)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]

@app.get('/')
def read_todos(user: user_dependency, db: db_dependency): # type: ignore
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return db.query(Todo).filter(Todo.owner_id == user.get('id')).all()

@app.get('/todos/{todo_id}')
def read_specific_todo(user: user_dependency, db: db_dependency, todo_id: int): # type: ignore
    specific_todo = db.query(Todo).filter(Todo.owner_id == user.get('id')).filter(Todo.id == todo_id).first()
    
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    if specific_todo is not None:
        return specific_todo
    else:
        raise HTTPException(status_code=404, detail=f'Todo with id {todo_id} not found')
    
@app.post('/create')
def create_todos(user: user_dependency, db: db_dependency, new_todo: TodoRequest): # type: ignore
    
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    todo_model = Todo(**new_todo.model_dump(), owner_id = user.get('id'))
    db.add(todo_model)
    db.commit()
    
    return JSONResponse(status_code=201, content={"message": "Todo created successfully", "todo": new_todo.model_dump()})

@app.put('/edit/{todo_id}')
def update_todos(user: user_dependency,db: db_dependency, todo_id: int, update_todo: TodoUpdateRequest): # type: ignore
    specific_update_todo = db.query(Todo).filter(Todo.owner_id == user.get('id')).filter(Todo.id == todo_id).first()
    
    if specific_update_todo is None:
        raise HTTPException(status_code=404, detail=f'Todo with id {todo_id} not found')
    
    update_data = update_todo.model_dump(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(specific_update_todo, key, value)
    
    db.commit()
    return JSONResponse(status_code=200, content={"message": "Todo updated successfully"})

@app.delete('/delete/{todo_id}')
def delete_todos(user: user_dependency, db: db_dependency, todo_id: int): # type: ignore
    
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    specific_delete_todo = db.query(Todo).filter(Todo.owner_id == user.get('id')).filter(Todo.id == todo_id).first()
    
    if specific_delete_todo is None:
        raise HTTPException(status_code=404, detail=f'Todo with id {todo_id} not found')
    
    db.query(Todo).filter(Todo.owner_id == user.get('id')).filter(Todo.id == todo_id).delete()
    
    db.commit()
    return JSONResponse(status_code=200, content={"message": "Todo deleted successfully"})


@app.get('/user')
def get_user(user: user_dependency, db: db_dependency): # type: ignore
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return db.query(Users).filter(Users.id == user.get('id')).first()