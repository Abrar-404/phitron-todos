from datetime import datetime, timedelta, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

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
    # phone_number: str | None = None
    
class UpdateUsers(BaseModel):
    email: Optional[str] = Field(default=None) # noqa: UP045
    username: Optional[str] = Field(default=None) # noqa: UP045
    firstname: Optional[str] = Field(default=None)  # noqa: UP045
    lastname: Optional[str] = Field(default=None) # noqa: UP045
    # phone_number: Optional[str] = Field(default=None) # noqa: UP045
    
class UpdatePassword(BaseModel):
    current_password: str
    new_password: str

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
user_dependency = Annotated[dict, Depends(get_current_user)]

@router.post('/createuser')
def create_users(db: db_dependency, new_user: CreateUsers): # type: ignore
    
    user_model = Users(
        email = new_user.email,
        username = new_user.username,
        firstname = new_user.firstname,
        lastname = new_user.lastname,
        hash_password = bcrypt_context.hash(new_user.password),
        is_active = True,
        role = new_user.role,
        # phone_number = new_user.phone_number
    )
    
    db.add(user_model)
    db.commit()
    
    return JSONResponse(status_code=201, content={"message": "User created successfully", "user": new_user.model_dump()})

@router.post('/login')
def login_user(db: db_dependency, form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    is_authenticated = authenticate_user(form_data.username, form_data.password, db)
    
    if not is_authenticated:
        return JSONResponse(status_code=401, content={"message": "Authentication failed"})
    
    token = create_access_token(is_authenticated.username, is_authenticated.id, is_authenticated.role, timedelta(minutes=30))
    return {"access_token": token, "token_type": "bearer"}

@router.put('/edituser')
def update_user(user: user_dependency,db: db_dependency, update_user: UpdateUsers): # type: ignore
    user = db.query(Users).filter(Users.id == user.get('id')).first()
    
    update_data = update_user.model_dump(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(user, key, value)
    
    db.commit()
    return JSONResponse(status_code=200, content={"message": "User updated successfully"})

@router.put('/updatepassword')
def update_password(user: user_dependency,db: db_dependency, update_password: UpdatePassword): # type: ignore
    user = db.query(Users).filter(Users.id == user.get('id')).first()
    
    if user is None:
        raise HTTPException(status_code=404, detail='User not found')
    
    verify_pass = bcrypt_context.verify(update_password.current_password, user.hash_password)
    
    if not verify_pass:
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    
    user.hash_password = bcrypt_context.hash(update_password.new_password)
    
    db.add(user)
    db.commit()
    return JSONResponse(status_code=200, content={"message": "Password updated successfully"})