from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import timedelta, datetime, timezone

from database import SessionLocal
from models import Users

router = APIRouter()

bcrypt_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
OAauth2_bearer = OAuth2PasswordBearer(tokenUrl='login')

SECRET_KEY = '656b96e0b191e67973111aaf298794e3a21eeeb33884d6c156853bcb6ed80b3a'
ALGORITHM = 'HS256'

class CreateUsers(BaseModel):
    email: str
    username: str
    firstname: str
    lastname: str
    password: str
    role: str = 'user'
    
def authenticate_user(username, password, db):
    user = db.query(Users).filter(Users.username == username).first()
    
    if user is None:
        return False
    
    if bcrypt_context.verify(password, user.hash_password):  # noqa: SIM103
        return user
    return False

def create_access_token(username: str, user_id: int, role: str, expires_delta:timedelta):
    encode = {'sub': username, 'id': user_id, 'role': role}
    expires = datetime.now(timezone.utc) + expires_delta
    encode.update({'exp': expires})
    
    return jwt.encode(encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: Annotated[str, Depends(OAauth2_bearer)]):
    try: 
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username : str = payload.get('sub')
        user_id : int = payload.get('id')
        role: str = payload.get('role')
            
        if username is None or user_id is None:
            raise HTTPException(status_code=404, detail='User not found')
        return {'username': username, 'id': user_id, 'role': role}
    except:  # noqa: E722
        raise HTTPException(status_code=404, detail='User not found')

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]

@router.post('/createuser')
def create_users(db: db_dependency, new_user: CreateUsers): # type: ignore
    
    user_model = Users(
        email = new_user.email,
        username = new_user.username,
        firstname = new_user.firstname,
        lastname = new_user.lastname,
        hash_password = bcrypt_context.hash(new_user.password),
        is_active = True,
        role = new_user.role
    )
    
    db.add(user_model)
    db.commit()
    
    return JSONResponse(status_code=201, content={"message": "User created successfully", "user": new_user.model_dump()})

@router.post('/login')
def login_user(db: db_dependency, form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    is_authenticated = authenticate_user(form_data.username, form_data.password, db)
    
    if not is_authenticated:
        return JSONResponse(status_code=401, content={"message": "Invalid username or password"})
    
    token = create_access_token(is_authenticated.username, is_authenticated.id, is_authenticated.role, timedelta(minutes=30))
    return {"access_token": token, "token_type": "bearer"}