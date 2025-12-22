import app.utils.db_connect as db_connect
from ..utils.extensions import logger


class Application:
    def __init__(self, response):
        self.id = response['id']
        self.job_type = response['job_type']
        self.customer = response['customer']
        self.system = response['system']
        self.description = response['description']
        self.annex = response['annex']
        self.reason = response['reason']
        self.deadline = response['deadline']
        self.head_of_department = response['head_of_department']
        self.metrologist = response['metrologist']
        self.control_service = response['control_service']

    def to_dict(self):
        return self.__dict__


def get_list(selected_department, selected_system, search_description, page=1, per_page=100):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            # Основной запрос для данных
            query = (f"""
            SELECT
                application.id,
                job.job_type,
                application.customer,
                application.description,
                application.annex,
                application.reason,
                application.deadline,
                application.head_of_department,
                application.control_service,
                application.metrologist,
                system.title as system
            FROM
                application
                INNER JOIN system ON application.system_id = system.id
                INNER JOIN job ON application.job_id = job.id
                INNER JOIN subdep ON system.subdep_id = subdep.id
                INNER JOIN department ON subdep.department_id = department.id
            WHERE 1=1
            """)
            params = []
            # Добавляем условия фильтрации
            if selected_department:
                query += " AND department.id = %s"
                params.append(selected_department)
            if selected_system:
                query += " AND system.id = %s"
                params.append(selected_system)
            if search_description:
                query += " AND application.description LIKE %s"
                params.append(f"%{search_description}%")

            query += " ORDER BY id desc "
            
            # Добавляем пагинацию
            query += " LIMIT %s OFFSET %s"
            offset = (page - 1) * per_page
            params.extend([per_page, offset])
            
            cursor.execute(query, params)
            response = cursor.fetchall()
            
            # Получаем общее количество записей
            count_query = """
            SELECT COUNT(*) as total
            FROM
                application
                INNER JOIN system ON application.system_id = system.id
                INNER JOIN job ON application.job_id = job.id
                INNER JOIN subdep ON system.subdep_id = subdep.id
                INNER JOIN department ON subdep.department_id = department.id
            WHERE 1=1
            """
            count_params = []
            
            if selected_department:
                count_query += " AND department.id = %s"
                count_params.append(selected_department)
            if selected_system:
                count_query += " AND system.id = %s"
                count_params.append(selected_system)
            if search_description:
                count_query += " AND application.description LIKE %s"
                count_params.append(f"%{search_description}%")
                
            cursor.execute(count_query, count_params)
            total_count = cursor.fetchone()['total']
            
            applications = []
            for resp in response:
                applications.append(Application(resp))

            return {
                'applications': applications,
                'total': total_count,
                'page': page,
                'per_page': per_page,
                'pages': (total_count + per_page - 1) // per_page  # Округление вверх
            }
            
        except Exception as e:
            logger.exception(f'❌ application.get_list: {e}')
            return {
                'applications': [],
                'total': 0,
                'page': page,
                'per_page': per_page,
                'pages': 0
            }
        finally:
            cursor.close()
            connection.close()


def get_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = (f"""
            SELECT id, job_id, customer, system_id, description, annex, reason, deadline, head_of_department, metrologist, control_service 
            FROM
				application
            WHERE id = %s
            """)
            params = []
            params.append(id)
            
            cursor.execute(query, params)
            application = cursor.fetchone()

            return application
        except Exception as e:
            logger.exception(f'❌ application.get_by_id: {e}')
            return None 
        finally:
            cursor.close()
            connection.close()


def get_for_print(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = (f"""
            SELECT application.id, 
                    application.job_id, 
                    application.customer, 
                    system.title as system, 
                    application.description, 
                    application.annex, 
                    application.reason, 
                    application.deadline, 
                    application.head_of_department, 
                    application.metrologist, 
                    application.control_service 
            FROM
				application
                INNER JOIN system ON application.system_id = system.id
            WHERE application.id = %s
            """)
            params = []
            params.append(id)
            
            cursor.execute(query, params)
            application = cursor.fetchone()

            return application
        except Exception as e:
            logger.exception(f'❌ application.get_for_print: {e}')
            return None 
        finally:
            cursor.close()
            connection.close()


def update(form, id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE application SET
                    job_id = %s, 
                    customer = %s,
                    system_id = %s, 
                    description = %s,
                    annex = %s,
                    reason = %s,
                    deadline = %s,
                    head_of_department = %s,
                    metrologist = %s,
                    control_service = %s 
                WHERE id = %s
            """, (
                form.job_id.data,
                form.customer.data,
                form.system_id.data,
                form.description.data, 
                form.annex.data,
                form.reason.data,
                form.deadline.data,
                form.head_of_department.data,
                form.metrologist.data,
                form.control_service.data,
                id
            ))

            connection.commit()
            return True
        except Exception as e:
            logger.exception(f'❌ application.update: {e}')
            connection.rollback()
            return False
        finally:
            cursor.close()
            connection.close()


def add(form):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT application (job_id, customer, system_id, description, annex, reason, deadline, 
                           head_of_department, metrologist, control_service )
                VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                form.job_id.data,
                form.customer.data,
                form.system_id.data,
                form.description.data, 
                form.annex.data,
                form.reason.data,
                form.deadline.data,
                form.head_of_department.data,
                form.metrologist.data,
                form.control_service.data
            ))
            cursor.execute("SELECT LAST_INSERT_ID() AS id")
            id = cursor.fetchone()['id']

            connection.commit()
            return id
        except Exception as e:
            logger.exception(f'❌ application.add: {e}')
            connection.rollback()
            return None
        finally:
            cursor.close()
            connection.close()


def delete(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            params = []
            params.append(id)
            query = (f"DELETE FROM application WHERE id = %s")
            cursor.execute(query, params)
            connection.commit()
            return 1
        except Exception as e:
            logger.exception(f'❌ application.delete: {e}')
            connection.rollback()
            return 0
        finally:
            cursor.close()
            connection.close()
            
