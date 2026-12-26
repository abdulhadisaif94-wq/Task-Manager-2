
from fastapi import APIRouter, HTTPException, Depends, Header, status, Request
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, field_validator, Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict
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
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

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

class Token (BaseModel):
    access_token : str
    token_type   : str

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

def create_access_token (user_id : int) -> str:
    expire = datetime.now(timezone.utc) + timedelta (minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub" : str(user_id), "exp" : expire}
    return jwt.encode(payload=payload,key=settings.SECRET_KEY,algorithm=settings.ALGORITHM)

@router.post ("/signup", response_model=UserOut, status_code=201)
def signup (credentials:UserIn) -> UserOut :
    try:
        conn = sqlite3.connect ("users.db", check_same_thread=False)
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username = ?", (credentials.username,))
        row = cursor.fetchone()
        if row:
            raise HTTPException (status_code=400,detail="Username taken. ")
    
        user_db  = hashing_password(credentials)
        cursor.execute ("INSERT INTO users (username,hashed_password) VALUES (?,?)",(user_db.username,user_db.hashed_password) )
        conn.commit()
        return UserOut(username=user_db.username)
    finally:
        conn.close()

@router.post ("/login", response_model=Token, status_code=200)
async def login(request: Request) -> Token:
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    try:
        if content_type == "application/json":
            payload = await request.json()
        elif content_type in ("application/x-www-form-urlencoded", "multipart/form-data"):
            payload = dict(await request.form())
        else:
            raise HTTPException(status_code=415, detail="Unsupported login request content type.")
        credentials = UserIn.model_validate(payload)
    except (ValueError, ValidationError):
        raise HTTPException(status_code=422, detail="Username and password are required.")

    try:
        conn = sqlite3.connect("users.db", check_same_thread=False)
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, hashed_password FROM users WHERE username = ?", (credentials.username,))
        row = cursor.fetchone()
        if not row or not password_hasher.verify(credentials.password, row[2]):
            raise HTTPException(status_code=401,detail="Invalid credentials.")
        token = create_access_token(user_id=row[0])
        return Token (access_token=token,token_type="bearer")
    finally:
        conn.close()

def verify_decode_token(token: str):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY,algorithms=[settings.ALGORITHM])
        sub = payload.get("sub")
    except jwt.InvalidTokenError as e:
        raise HTTPException (status_code=401,detail="Invalid token")
    if not sub:
        raise HTTPException (status_code=401,detail="Token not found")
    return int(sub)    

def get_current_user (token : str = Depends(oauth2_scheme)) -> str:
    user_id = verify_decode_token(token=token)
    return user_id
