import app.utils.db_connect as db_connect
from ..utils.extensions import logger

class Manual:
    def __init__(self, response):
        self.id = response['id']
        self.uid = response['uid']
        self.title = response['title']
        self.revision = response['revision']
        self.expire = response['expire']
        self.order_id = response['order_id']
        self.file_name = response.get('file_name', None)  
        self.file_id = response.get('file_id', None)  
        self.pdf_name = response.get('pdf_name', None)  
        self.pdf_id = response.get('pdf_id', None)  
        self.used = response.get('used', False)

    def to_dict(self):
        return self.__dict__


ALLOWED_EXTENSIONS = {'doc', 'docx', 'pdf'}
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB


def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_all(end_time, search_uid, search_title, page=1, per_page=50):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = (f"""
                        SELECT 
                            um.id, 
                            um.uid, 
                            um.title, 
                            um.revision, 
                            um.expire, 
                            um.order_id, 
                            um.file_name, 
                            um.file_uid, 
                            um.pdf_name, 
                            um.pdf_uid,
                            CASE 
                                WHEN EXISTS (
                                    SELECT 1 FROM system s WHERE s.user_manual_id = um.id
                                ) THEN TRUE 
                                ELSE FALSE 
                            END as used
                        FROM user_manual um
                        WHERE NOT um.id=100
                    """)
            params = []
            if end_time:
                query += " AND um.expire < %s"
                params.append(end_time)
            if search_uid:
                query += " AND um.uid LIKE %s"
                params.append(f"%{search_uid}%")
            if search_title:
                query += " AND um.title LIKE %s"
                params.append(f"%{search_title}%")
            query += " ORDER BY um.uid "
            
            # Добавляем пагинацию
            offset = (page - 1) * per_page
            query += " LIMIT %s OFFSET %s"
            params.extend([per_page, offset])
            
            cursor.execute(query, params)
            response = cursor.fetchall()
            
            # Получаем общее количество записей для пагинации
            count_query = """
                SELECT COUNT(*) as total
                FROM user_manual um
                WHERE NOT um.id=100
            """
            count_params = []
            
            if end_time:
                count_query += " AND um.expire < %s"
                count_params.append(end_time)
            if search_uid:
                count_query += " AND um.uid LIKE %s"
                count_params.append(f"%{search_uid}%")
            if search_title:
                count_query += " AND um.title LIKE %s"
                count_params.append(f"%{search_title}%")
                
            cursor.execute(count_query, count_params)
            total_count = cursor.fetchone()['total']
            
            connection.close()
            
            manuals = []
            for resp in response:
                manuals.append(Manual(resp))
                
            return {
                'items': manuals,
                'total': total_count,
                'page': page,
                'per_page': per_page,
                'pages': (total_count + per_page - 1) // per_page  # Округление вверх
            }
        except Exception as e:
            logger.exception(f'❌ manual.get_all: {e}')
            return {
                'items': [],
                'total': 0,
                'page': page,
                'per_page': per_page,
                'pages': 0
            }
        finally:
            cursor.close()


def get_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT id, uid, title, revision, expire, order_id, file_name, file_uid, pdf_name, pdf_uid
                FROM user_manual
                WHERE id = %s
            """, (id,))
            return cursor.fetchone()
        except Exception as e:
            logger.exception(f'❌ manual.get_by_id: {e}')
            return None      
        finally:
            cursor.close()


def delete(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("DELETE FROM user_manual WHERE id = %s", (id,))
            connection.commit()
        except Exception as e:
            logger.exception(f'❌ manual.delete: {e}')
            connection.rollback()
        finally:
            cursor.close()
        

def update(form, id, file_name=None, file_uid=None, pdf_name=None, pdf_uid=None):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            # Сначала получаем текущие данные 
            cursor.execute("""
                SELECT file_name, file_uid, pdf_name, pdf_uid
                FROM user_manual
                WHERE id = %s
            """, (id,))
            current_data = cursor.fetchone()
            
            # Сохраняем старые значения, если новые не переданы
            if file_name is None and current_data:
                file_name = current_data['file_name']
                file_uid = current_data['file_uid']
            
            if pdf_name is None and current_data:
                pdf_name = current_data['pdf_name']
                pdf_uid = current_data['pdf_uid']

            cursor.execute("""
                UPDATE user_manual SET
                    uid = %s, 
                    title = %s, 
                    revision = %s,
                    expire = %s, 
                    order_id = %s,
                    file_name = %s, 
                    file_uid = %s, 
                    pdf_name = %s, 
                    pdf_uid = %s
                WHERE id = %s
            """, (
                form.uid.data,
                form.title.data,
                form.revision.data,
                form.expire.data,
                form.order_id.data,
                file_name,
                file_uid,
                pdf_name,
                pdf_uid,
                id
            ))
            connection.commit()
        except Exception as e:
            logger.exception(f'❌ manual.uodate: {e}')
            connection.rollback()
        finally:
            cursor.close()


def add(form, file_name=None, file_uid=None, pdf_name=None, pdf_uid=None):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT INTO user_manual (uid, title, revision, expire, order_id, file_name, file_uid, pdf_name, pdf_uid)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (form.uid.data, form.title.data, form.revision.data, form.expire.data, form.order_id.data, file_name, file_uid, pdf_name, pdf_uid))
            cursor.execute("SELECT LAST_INSERT_ID() AS id")
            id = cursor.fetchone()['id']
            connection.commit()
            return id
        except Exception as e:
            logger.exception(f'❌ manual.add: {e}')
            connection.rollback()
            return None
        finally:
            cursor.close()

