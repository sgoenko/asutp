import app.utils.db_connect as db_connect
from datetime import datetime

class ChangeLog:
    def __init__(self, response):
        self.id = response['id']
        self.description = response['description']
        self.department = response['department']
        self.system = response['system']
        self.device = response['device']
        self.time_of_complaint = response['time_of_complaint']
        self.time_of_fixing = response['time_of_fixing']
        self.developer = response['developer']
        self.developer_id = response['developer_id']
        self.work_description = response['work_description']

    def to_dict(self):
        return self.__dict__
    
def get_all(start_time, end_time, selected_department, selected_system, selected_developer, search_query):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = (f"""
                        SELECT
                            fault.id,
                            defect.description,
                            department.name as department,
                            system.title as system,
                            part.description as device,
                            fault.time_of_complaint,
                            fault.time_of_fixing,
                            developer.name as developer,
                            developer.id as developer_id,
                            fault.work_description
                        FROM
                            fault
                            INNER JOIN defect ON fault.defect_id = defect.id
                            INNER JOIN developer ON fault.developer_id = developer.id
                            INNER JOIN device ON fault.device_id = device.id
                            INNER JOIN part ON device.part_id = part.id
                            INNER JOIN system ON fault.system_id = system.id
                            INNER JOIN subdep ON system.subdep_id = subdep.id
                            INNER JOIN department ON subdep.department_id = department.id
                        WHERE 1=1
                    """)
            params = []
            # Добавляем условия фильтрации
            if start_time:
                query += " AND fault.time_of_complaint > %s"
                params.append(start_time)
            if end_time:
                query += " AND fault.time_of_complaint < %s"
                params.append(end_time)
            if selected_department:
                query += " AND department.id = %s"
                params.append(selected_department)
            if selected_system:
                query += " AND fault.system_id = %s"
                params.append(selected_system)
            if selected_developer:
                query += " AND fault.developer_id = %s"
                params.append(selected_developer)
            if search_query:
                query += " AND defect.description LIKE %s"
                params.append(f"%{search_query}%")

            query += " ORDER BY fault.time_of_complaint DESC "
            
            cursor.execute(query, params)
            response = cursor.fetchall()
            connection.close()
            log = []
            for resp in response:
                log.append(ChangeLog(resp))
            return log
        except Exception as e:
            print(e)
            return "[]"
        finally:
            cursor.close()

def get_systems_for_log():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT system.id, department.name, system.title
                FROM
                    system
                    INNER JOIN subdep ON system.subdep_id = subdep.id
                    INNER JOIN department ON subdep.department_id = department.id
                ORDER BY department.`name` ASC, system.title ASC
            """)
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"       
        finally:
            cursor.close()

def get_dates():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT UNIQUE date FROM changelog ORDER BY date DESC")
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"
        
def get_developers_for_log(developer_id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT id, name FROM developer WHERE id=%s ORDER BY name
            """, developer_id)
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"       
        finally:
            cursor.close()

def get_record_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT date, time, reason, system_id, project_type_id, developer_id, description 
                FROM changelog WHERE id = %s
            """, (id,))
            return cursor.fetchone()
        except Exception as e:
            print(e)
            return None      
        finally:
            cursor.close()

def delete_record_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("DELETE FROM changelog WHERE id = %s", (id,))
            connection.commit()
        except Exception as e:
            connection.rollback()
        finally:
            cursor.close()
        
def update_record(form, id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE changelog SET
                    date = %s,
                    time = %s,
                    reason = %s,
                    system_id = %s,
                    project_type_id = %s,
                    developer_id = %s,
                    description = %s
                WHERE id = %s
            """, (
                form.date.data,
                form.time.data,
                form.reason.data,
                form.system_id.data,
                form.project_type_id.data,
                form.developer_id.data,
                form.description.data,
                id
            ))
            connection.commit()
        except Exception as e:
            print(e)
            connection.rollback()
        finally:
            cursor.close()

def add_to_log(form):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            validate_log_data(
                form.system_id.data,
                form.project_type_id.data,
                form.developer_id.data
            )
            cursor.execute("""
                INSERT INTO changelog (date, time, reason, system_id, project_type_id, developer_id, description)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (form.date.data, form.time.data, form.reason.data, form.system_id.data, 
                    form.project_type_id.data, form.developer_id.data, form.description.data))
            connection.commit()
        except Exception as e:
            print(e)
            connection.rollback()
        finally:
            cursor.close()

def validate_log_data(system_id, project_type_id, developer_id):
    connection = db_connect.get_connection()
    cur = connection.cursor()
  
    # Проверяем существование system_id
    cur.execute("SELECT id FROM system WHERE id = %s", (system_id,))
    if not cur.fetchone():
        raise ValueError("Указанная система не существует")
    
    # Проверяем существование project_type_id
    cur.execute("SELECT id FROM project_type WHERE id = %s", (project_type_id,))
    if not cur.fetchone():
        raise ValueError("Указанный тип проекта не существует")

    # Проверяем существование developer_id
    cur.execute("SELECT id FROM developer WHERE id = %s", (developer_id,))
    if not cur.fetchone():
        raise ValueError("Указанный разработчик не существует")
    
    cur.close()