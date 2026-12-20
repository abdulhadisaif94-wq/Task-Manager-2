
from fastapi import APIRouter,HTTPException
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, field_validator, Field

router = APIRouter (prefix="/auth",tags=["auth"])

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

users_db : dict [str,UserInDB] = {}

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




