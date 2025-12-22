import app.utils.db_connect as db_connect
from flask_login import UserMixin
from ..utils.extensions import login_manager
from ..utils.extensions import logger

class User(UserMixin):
    def __init__(self, response):
        self.id = response['id']
        self.name = response['name']
        self.login = response['login']
        self.password = response['password']
        self.per_page = response['per_page']


@login_manager.user_loader
def get_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT * FROM developer WHERE id = %s", id)
            user_data = cursor.fetchone()
            cursor.close()
            connection.close()
            
            if user_data:
                return User(user_data)
            return None
        except Exception as e:
            logger.exception(f'❌ User.get_by_id: {e}')
            return None


def get_by_login(login):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT * FROM developer WHERE login = %s", login)
            user_data = cursor.fetchone()
            cursor.close()
            connection.close()
            
            if user_data:
                return User(user_data)
            return None
        except Exception as e:
            logger.exception(f'❌ User.get_by_login: {e}')
            return None


def set_password(id, password):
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
            logger.exception(f'❌ User.set_password: {e}')
            return 0        

        
def update_profile(id, form):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE developer SET per_page = %s
                WHERE id = %s
           """, (
                form.per_page.data,
                id
            ))
            connection.commit()

            cursor.close()
            connection.close()
            return 1
        except Exception as e:
            logger.exception(f'❌ User.update_profile: {e}')
            return 0
