import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = 'Varad@123'
    SQLALCHEMY_DATABASE_URI = "mysql+pymysql://root:Varad%40123@localhost/umeed"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
