
from fastapi import APIRouter,HTTPException
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, field_validator, Field

router = APIRouter (prefix="auth",tags=["auth"])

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


    