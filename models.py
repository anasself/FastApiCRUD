from time import strptime
from mongoengine import *
import datetime
import pytz


class Student(Document):
    name=StringField(required=True)
    age=IntField()
    email=EmailField(unique=True,required=True)
    username=StringField(unique=True,required=True)
    password=StringField(required=True)  
    created_at=DateTimeField(default=datetime.datetime.now)
    file_path=StringField()
    
    
                 


    def payload(self):
        ist = pytz.timezone("Asia/Kolkata")
        time_a=self.created_at.replace(tzinfo=datetime.timezone.utc)
        return{
            "name":self.name,
            "age":self.age,
            "username":self.username,
            "email":self.email,
            "registered_time":time_a.astimezone(ist).strftime("%Y-%m-%d %H:%M:%S")
            
        } 
    



