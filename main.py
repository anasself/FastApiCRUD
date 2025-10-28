from datetime import  date, datetime,timedelta, timezone
import datetime
from http.client import HTTPResponse
from turtle import pd
from fastapi import FastAPI,File, Form,HTTPException, Header, Response, Security,UploadFile,Depends
from fastapi.responses import JSONResponse, StreamingResponse
import jwt
from mongoengine import *
import pytz
import uvicorn
from models import Student
from serializers import UpdateSchema
from typing import  Optional
from mongoengine import Q
import os
import base64
from io import BytesIO
from openpyxl import Workbook
from passlib.context import CryptContext
from fastapi.security import  HTTPAuthorizationCredentials, HTTPBearer, OAuth2PasswordBearer
from openpyxl.styles import Alignment,Font


connect(port=27017, host='localhost',db='StudentManagement')


SECRET_KEY = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 5


app = FastAPI()


pwd_context=CryptContext(schemes=['bcrypt'],deprecated="auto")
security_scheme = HTTPBearer()

oauth2_scheme=OAuth2PasswordBearer(tokenUrl="token")


def get_hash(password:str):
    return pwd_context.hash(password)

def verify_password(password: str,hashed_password : str):
    return pwd_context.verify(password,hashed_password)



@app.post("/registration")
async def create( name: str = Form(...),
                age: int = Form(...),
                email: str = Form(...),
                username: str = Form(...),
                password: str = Form(...),
                file:UploadFile=File(...)):
    
    hashed_password = get_hash(password)
    try:

        if age < 18 or age > 81:
            return {"Age":"Greater than 18 and less than or equal to 80"}
        
        if Student.objects(username=username).first():
            print(username)
            return {"details":"Username Already Present"}
        
        elif Student.objects(email=email).first():
            return {"details":"Email Already Present"}
        
       
        else:
            base_folder="static_server"
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d")
            upload_folder = os.path.join(base_folder, timestamp)
            os.makedirs(upload_folder, exist_ok=True)
            file1,extension=os.path.splitext(file.filename)
            print(extension)
            timestamp1 = datetime.datetime.now().strftime("profile_%Y-%m-%d %H-%M-%S-%f")
            filename = f"{timestamp1}{extension}" 
            print(filename)
            file_path=os.path.join(upload_folder,filename)
            print(filename)
            print(file_path) 
            with open(file_path,"wb") as buffer:
                buffer.write(await file.read())

                              
            new_student = Student(name=name.strip().lower(),
                                  username=username.strip().lower(),
                                  email=email.strip().lower(),
                                  age=age,
                                  password=hashed_password,
                                  file_path=file_path
                                  )          
            new_student.save()  
            return Student.payload(new_student)
        
    except Exception as e:
        print("-----------------------",e) 
        

    
@app.get('/students')
def get(page_num:int=1,page_size:int=10,type_1:str="display",username:Optional[str]=None,date: str = date.today()):
    try:
        page_start=(page_num-1)*page_size
        page_end=page_start + page_size
        lst=[]
        

        if date:
            start=datetime.datetime.strptime(date,"%Y-%m-%d")
            end=start.replace(hour=23,minute=59,second=59)
            ist = pytz.timezone("Asia/Kolkata")
            start_date=start.replace(tzinfo=datetime.timezone.utc)
            end_date=end.replace(tzinfo=datetime.timezone.utc)
            start_1=start_date.astimezone(ist).strftime("%Y-%m-%d %H:%M:%S")
            end_1=end_date.astimezone(ist).strftime("%Y-%m-%d %H:%M:%S")
            print(start_1)
            print(end_1)
            
            data = Q(created_at__gte=start_1)
            data &= Q(created_at__lte=end_1)
            print(data)

        if username:
            data &= Q(username=username) | Q(email=username) | Q(name=username)

 

        count=Student.objects(data).count("username")
        if type_1 == "download":
    
            student=Student.objects(data).order_by('-created_at')
            print(count)
            if not student:
                return {"detail":"Not found"} 
 
            wb=Workbook()
            ws=wb.active
            ws.append(["Student Excel"," "," "," "," ",str(date)])
            ws.append(["Sr No.",'Name',
                    'Age',
                    'Username',
                    'Email',
                    'Registered Time'])
            
            sr_no=count 
            
            for i in student:
                    ws.append([sr_no,str(i.name).capitalize(),
                            i.age,
                            str(i.username).capitalize(),
                            i.email,
                            str(i.created_at.strftime("%Y-%m-%d %H:%M:%S"))])
                    
                    
                    sr_no-=1
            ws.append(["Total"," "," "," "," ",count])        
                    
            alignment = Alignment(horizontal='center', vertical='center')
            bold_font = Font(bold=True, size=12, italic=True)


            for cell in ws[1]:
                cell.font = bold_font


            last_row_number = ws.max_row
            for cell in ws[last_row_number]:
                cell.font = bold_font

            for row in ws.iter_rows():
                for cell in row:
                    cell.alignment = alignment
            
            excel_io=BytesIO()
            wb.save(excel_io)
            excel_io.seek(0)
            filename = f"{i.username}_excel.xlsx"      
  

            base_folder="static_server"
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d")
            upload_folder = os.path.join(base_folder, timestamp)
            os.makedirs(upload_folder, exist_ok=True)
            file1,extension=os.path.splitext(filename)
        
                
            timestamp1 = datetime.datetime.now().strftime("%Y-%m-%d %H-%M-%S-%f")
            filename = f"Student_excel_{timestamp1}{extension}" 
            file_path=os.path.join(upload_folder,filename)

            with open(file_path, "wb") as f:
                f.write(excel_io.getvalue())

            return {"details":file_path}


        obj=Student.objects(data).order_by("-created_at")

        

        for i in obj:   
            lst.append(Student.payload(i))
            
    
        return {"data":lst[page_start:page_end],
                "page_num":page_num,
                "page_size":page_size,
                "total": count
                }
    except Exception as e:
            return {"details":"Data not found"}  
    




@app.put('/students/{username}')
def update(username:str,student:UpdateSchema=None):
        username=username.strip().lower()
        existing=Student.objects.filter((Q(username=username) | Q(email=username))).first()
        
        if not existing:
            raise HTTPException( 
                status_code=400,
                detail="Username or Email Not Present"
            )
        update_data=student.model_dump(exclude_unset=True)
        if update_data:
          existing.update(**update_data)
          existing.reload()
        return {"detail":"success"} 


@app.delete('/students')
def student_del(username:str):

    """
    ## Delete Entry

    This API delete the Entry of Student....

        This endpoint take username in the header section and it validate that if 
        username or email exist in database. It delete that entry....
    """
    username=username.strip().lower()
    student=Student.objects.filter(Q(username=username) | Q(email=username)).first()
    if not student:
        raise HTTPException(
            status_code=400,
            detail="Username or Email Not Present"
        )
    else:
        student.delete()
    return {"detail":"User deleted"}



@app.post("/authenticate")
def authentication_user_token(credentials: HTTPAuthorizationCredentials = Security(security_scheme)):
    print("I am here")
    token = credentials.credentials


    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])  
        username = payload.get("sub")

        if username is None:
            return HTTPException(status_code=401,
            detail="Invalid token payload")

        user = Student.objects(username=username).first()
        if not user:
            return HTTPException(status_code=404,
                detail="User Not found")

        return {"detail":"Token Verified"} 

    except jwt.PyJWTError:
        return HTTPException(status_code=401,
            detail="Invalid token payload") 

@app.post("/login")
def login(username:str=Header(...),password:str=Header(...)):
 
    """
    ## Login API

    Authenticates a user with the provided username and password.

        This endpoint takes a username and password in a form-encoded format,
        validates the credentials, and if successful, returns an access token
        that can be used for subsequent authenticated requests.
    """

    user=Student.objects.filter((Q(username=username) | Q(email=username))).first()
  
 
    if not user:
        raise HTTPException(status_code=401,
                            detail="Username or Email is not Present")
    if not password:
        raise HTTPException(status_code=401,
                            detail="Password is not Present")
    
    if not verify_password(password,user.password):
        raise HTTPException(status_code=401,
                    detail="Incorrect password")
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    access_token = create_access_token(
            data={"sub": user.username}, expires_delta=access_token_expires
        )
    

    return {"access_token":access_token,"token_type":"bearer"} 
        
    
    

def create_access_token(data:dict,expires_delta:timedelta | None =None):
    to_encode=data
    if expires_delta:
        expire=datetime.datetime.now(timezone.utc) + expires_delta
    else:
        expire=datetime.datetime.now(timezone.utc) + timedelta(minutes=15)  

    to_encode.update({"exp":expire})   
    encoded_jwt=jwt.encode(to_encode,SECRET_KEY,algorithm=ALGORITHM)
    print(encoded_jwt)
    return encoded_jwt




@app.get("/time")
async def convert_utc_to_ist(utc_time_str: str):
    utc_timezone = pytz.utc
    naive_utc_dt = datetime.datetime.strptime(utc_time_str, "%Y-%m-%d %H:%M:%S")
    aware_utc_dt = utc_timezone.localize(naive_utc_dt)
    ist_timezone = pytz.timezone("Asia/Kolkata")
    ist_dt = aware_utc_dt.astimezone(ist_timezone)
    return{
        "ist_time": ist_dt,
        "message": "Time converted successfully."
    }



@app.get("/graph")
def get_graph(date: str = date.today()):
    
    start=datetime.datetime.strptime(date,"%Y-%m-%d")
    end=start.replace(hour=23,minute=59,second=59)

    data = Q(created_at__gte=start)
    data &= Q(created_at__lte=end)    

    obj=Student.objects(data)
  
    dict1={i:0 for i in range(24)}
    print(dict1)
    for i in obj:
        str1=i.created_at.hour 
        print(str1)
        dict1[str1]+=1
    # print(count(str1)) 
    # print(dict1)    

    return {
        "labels":list(dict1.keys()),
        "data":list(dict1.values())
    }


def excel_generator():
                    student=Student.objects()
                    wb=Workbook()
                    ws=wb.active
                    ws.append(["Student_excel"])
                    ws.append(['name',
                            'age',
                            'username',
                            'file_path',
                            'created_at'])
                    ws.append([student.name,
                            student.age,
                            student.username,
                            student.file_path,
                            student.created_at])
                    


                    excel_io=BytesIO()
                    wb.save(excel_io)
                    excel_io.seek(0)
                    filename = f"{student.username}_excel.xlsx"


                    base_folder="static_server"
                    timestamp = datetime.datetime.now().strftime("%Y-%m-%d")
                    upload_folder = os.path.join(base_folder, timestamp)
                    os.makedirs(upload_folder, exist_ok=True)
                    file1,extension=os.path.splitext(filename)
                

                    timestamp1 = datetime.datetime.now().strftime("%Y-%m-%d %H-%M-%S-%f")
                    filename = f"{student.username}_excel_{timestamp1}{extension}" 
                    file_path=os.path.join(upload_folder,filename)
        
                    with open(file_path, "wb") as f:
                        f.write(excel_io.getvalue())

                    print("Excel")































