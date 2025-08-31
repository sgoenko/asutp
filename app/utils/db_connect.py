import time, pymysql
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv('.env')

db_host = os.getenv('DB_HOST')
db_user = os.getenv('DB_USER')
db_password = os.getenv('DB_PASSWORD')
db_database = os.getenv('DB_NAME')
db_port = os.getenv('DB_PORT')

def get_connection():
    while True:
        try:
            connection = pymysql.connect(
                host=db_host,
                port=int(db_port),
                user=db_user,
                password=db_password,
                database=db_database,
                cursorclass=pymysql.cursors.DictCursor,
            )
            return connection
        except pymysql.MySQLError as e:
            print(f"Waiting for database... {e}")
            time.sleep(4)

def get_engine():
    connection_string = f'mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_database}'
    return create_engine(connection_string)

