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
        self.role = response.get('role', 'dev')  
        self.schedule_id = response.get('schedule_id')
        self.shift_id = response.get('shift_id')
    
    def is_admin(self):
        return self.role == 'admin'
    
    def is_dev(self):
        return self.role == 'dev'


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
            logger.error(f'❌ User.get_by_id: {e}')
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
            logger.error(f'❌ User.get_by_login: {e}')
            return None


def get_all():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, name, login, role, schedule_id, shift_id FROM developer WHERE login IS NOT NULL ORDER BY name")
            users = cursor.fetchall()
            return [dict(user) for user in users]
        except Exception as e:
            logger.error(f'❌ User.get_all: {e}')
            return []
        finally:
            cursor.close()
            connection.close()


def update(user_id, role, schedule_id, shift_id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            # Преобразуем пустые значения в NULL для базы данных
            schedule = schedule_id if schedule_id is not None and schedule_id != '' else None
            shift = shift_id if schedule is not None and shift_id is not None and shift_id != '' else None
            
            cursor.execute("""
                UPDATE developer SET
                    role = %s,
                    schedule_id = %s,
                    shift_id = %s
                WHERE id = %s
            """, (role, schedule, shift, user_id))
            connection.commit()
            return cursor.rowcount > 0
        except Exception as e:
            connection.rollback()
            logger.error(f'❌ User.update: {e}')
            return False
        finally:
            cursor.close()
            connection.close()


def set_password(id, password):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = ("UPDATE developer SET password = %s WHERE id = %s")
            params = []
            params.append(password)
            params.append(id)
            cursor.execute(query, params)
            connection.commit()
            return 1
        except Exception as e:
            logger.error(f'❌ User.set_password: {e}')
            return 0
        finally:
            cursor.close()
            connection.close()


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
            return 1
        except Exception as e:
            logger.error(f'❌ User.update_profile: {e}')
            return 0
        finally:
            cursor.close()
            connection.close()