from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, field_validator

class UserOut (BaseModel):
    model_config = ConfigDict (str_strip_whitespace=True)

    username : str

    @field_validator ("username")
    @classmethod
    def validate_field (cls,value):
        if not all(c.isalnum() or c == " " or c in "-_" for c in value):            
            raise ValueError ("Invalid credentials.")
        return value

class UserIn (UserOut):
    password : str

class UserInDB (UserOut):
    hashed_password : str

password_hasher = PasswordHash.recommended()

def hashing_password (credentials : UserIn) -> UserInDB:
    hashed = password_hasher.hash(credentials.password)
    return UserInDB (username = credentials.username ,hashed_password = hashed)

