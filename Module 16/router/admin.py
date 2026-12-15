from datetime import datetime, timedelta, timezone
from typing import Annotated
from models import Todo

from router.auth import get_current_user
from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Users

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]

@router.get('/admin/todos')
def read_all(user: user_dependency, db: db_dependency): # type: ignore
    
    if user is None or user.get('role') != 'admin':
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    return db.query(Todo).all()

@router.delete('/admin/delete/{todo_id}')
def admin_delete_todos(user: user_dependency, db: db_dependency, todo_id: int): # type: ignore
    
    if user is None or user.get('role') != 'admin':
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    specific_delete_todo = db.query(Todo).filter(Todo.id == todo_id).first()
    
    if specific_delete_todo is None:
        raise HTTPException(status_code=404, detail=f'Todo with id {todo_id} not found')
    
    db.query(Todo).filter(Todo.owner_id == user.get('id')).filter(Todo.id == todo_id).delete()
    
    db.commit()
    return JSONResponse(status_code=200, content={"message": "Todo deleted successfully"})