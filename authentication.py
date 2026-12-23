
from fastapi import APIRouter, HTTPException, Depends, Header, status
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, field_validator, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import jwt
import sqlite3

router = APIRouter (prefix="/auth",tags=["auth"])

class AuthSettings(BaseSettings):
    SECRET_KEY : str
    ALGORITHM  : str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES : int = 60

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = AuthSettings()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

class UserOut (BaseModel):
    model_config = ConfigDict (str_strip_whitespace=True)

    username : str = Field (min_length=3 ,max_length=20)

    @field_validator ("username")
    @classmethod
    def validate_field (cls,value):
        if not all(c.isalnum() or c == " " or c in "-_" for c in value):            
            raise ValueError ("Invalid credentials.")
        return value

class UserIn (UserOut):
    password : str = Field (min_length=8)

class UserInDB (UserOut):
    hashed_password : str

password_hasher = PasswordHash.recommended()

def hashing_password (credentials : UserIn) -> UserInDB:
    hashed = password_hasher.hash(credentials.password)
    return UserInDB (username = credentials.username ,hashed_password = hashed)

def create_userdb(conn):
    try:
        with conn :
            conn.execute ("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE ,
            hashed_password TEXT NOT NULL
            )""")
    except sqlite3.Error:
        raise HTTPException (status_code=500,detail="Database initialization failed.")

conn = sqlite3.connect("users.db")
try:
    create_userdb(conn)
finally:
    conn.close()
users_db : dict [str,UserInDB] = {}

def create_access_token (user_id : int) -> str:
    expire = datetime.now(timezone.utc) + timedelta (minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub" : str(user_id), "exp" : expire}
    return jwt.encode(payload=payload,key=settings.SECRET_KEY,algorithm=settings.ALGORITHM)

@router.post ("/signup", response_model=UserOut, status_code=201)
def signup (credentials:UserIn) -> UserOut :
    if credentials.username in users_db:
        raise HTTPException (status_code=400,detail="Username taken. ")
    
    user_db  = hashing_password(credentials)
    users_db [user_db.username] = user_db
    return UserOut(username=user_db.username)

@router.post ("/login", response_model=UserOut, status_code=200)
def login (credentials:UserIn) -> UserOut:
    user_db = users_db.get(credentials.username)
    if not user_db or not password_hasher.verify(credentials.password, user_db.hashed_password):
        raise HTTPException(status_code=401,detail="Invalid credentials.")
    return UserOut (username=user_db.username)

def verify_decode_token(token: str):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY,algorithms=[settings.ALGORITHM])
        sub = payload.get("sub")
    except jwt.InvalidTokenError as e:
        raise HTTPException (status_code=401,detail="Invalid token")
    if not sub:
        raise HTTPException (status_code=401,detail="Token not found")
    return int(sub)

def get_current_user (authorization : str | None = Header(default=None)) -> int:
    if not authorization or not authorization.startswith("Bearer"):
        raise HTTPException (status_code=status.HTTP_401_UNAUTHORIZED,detail="Not authenticated")
    
    token = authorization.removeprefix("Bearer").strip()
    user_id = verify_decode_token(token=token)
    return user_id    

