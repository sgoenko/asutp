import app.utils.db_connect as db_connect
from flask_login import UserMixin
from ..utils.extensions import login_manager

class User(UserMixin):
    def __init__(self, response):
        self.id = response['id']
        self.name = response['name']
        self.login = response['login']
        self.password = response['password']

@login_manager.user_loader
def load_user(user_id):
    try:
        connection = db_connect.get_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM developer WHERE id = %s", (user_id,))
        user_data = cursor.fetchone()
        cursor.close()
        connection.close()
        
        if user_data:
            return User(user_data)
        return None
    except Exception as e:
        print(f"Error loading user: {e}")
        return None
        
def getByLogin(login):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = ("SELECT * FROM developer WHERE login = %s")
            params = []
            params.append(login)
            
            cursor.execute(query, params)
            user_data = cursor.fetchone()
            cursor.close()
            connection.close()
            return User(user_data)
        except Exception as e:
            print(e)
            return None
        
def setPassword(id, password):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = ("UPDATE developer SET password = %s WHERE id = %s")
            params = []
            params.append(password)
            params.append(id)
            cursor.execute(query, params)
            cursor.close()
            connection.commit()
            connection.close()
            return 1
        except Exception as e:
            print(e)
            return 0        