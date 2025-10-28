from datetime import datetime
import os
from fastapi import File, HTTPException, UploadFile
from pydantic import BaseModel,EmailStr, Field,field_validator, validator
from typing import Optional

class StudentSchema(BaseModel):
    name:str
    age:int
    email:EmailStr
    username:str
    password:str
    
  
    
    
    @field_validator("name", "username", "email")
    def removespace_lower(cls, v: str):
        return v.strip().lower()
    

       
    
class UpdateSchema(BaseModel):
    name:Optional[str] = None
    age:Optional[int]= None
    email:Optional[EmailStr]= None
    username:Optional[str]= None
    password:Optional[str]= None


    @field_validator("name", "username", "email")
    def removespace_lower(cls, v: str):
        return v.strip().lower()
    


class User(BaseModel):
    username:str=Field(...,min_length=3,max_length=30)
    email:EmailStr

class UserInDB(User):
    hashed_password:str

class Token(BaseModel):
   access_token:str
   token_type:str


class TokenData(BaseModel):
    username:str | None =None