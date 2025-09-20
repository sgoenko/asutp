import app.utils.db_connect as db_connect

class Fault:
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
                log.append(Fault(resp))
            return log
        except Exception as e:
            print(e)
            return "[]"
        finally:
            cursor.close()

def add_fault(fault_data):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            validate_fault(
                fault_data['system_id'],
                fault_data['defect_id'],
                fault_data['developer_id']
            )
            cursor.execute("""
                INSERT INTO fault (system_id, 
                                    device_id, 
                                    defect_id, 
                                    time_of_complaint, 
                                    time_of_fixing, 
                                    developer_id, 
                                    work_description)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (fault_data['system_id'], 
                  fault_data['device_id'], 
                  fault_data['defect_id'], 
                  fault_data['time_of_complaint'], 
                  fault_data['time_of_fixing'], 
                  fault_data['developer_id'], 
                  fault_data['work_description']
            ))
            connection.commit()
        except Exception as e:
            print(e)
            connection.rollback()
            raise
        finally:
            cursor.close()

def update_fault(fault_data, id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            validate_fault(
                fault_data['system_id'],
                fault_data['defect_id'],
                fault_data['developer_id']
            )
            cursor.execute("""
                UPDATE fault SET
                    system_id = %s,
                    device_id = %s,
                    defect_id = %s,
                    time_of_complaint = %s,
                    time_of_fixing = %s,
                    developer_id = %s,
                    work_description = %s
                WHERE id = %s
            """, (fault_data['system_id'], 
                  fault_data['device_id'], 
                  fault_data['defect_id'], 
                  fault_data['time_of_complaint'], 
                  fault_data['time_of_fixing'], 
                  fault_data['developer_id'], 
                  fault_data['work_description'],
                  id
            ))
            connection.commit()
        except Exception as e:
            print(e)
            connection.rollback()
            raise
        finally:
            cursor.close()

def add_defect(description):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT INTO defect (description)
                VALUES (%s)
                RETURNING id
            """, (description,))
            new_id = cursor.fetchone()['id']
            connection.commit()
            return new_id
        except Exception as e:
            print(e)
            connection.rollback()
            raise
        finally:
            cursor.close()

def get_system_devices(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT
                    device.id,
                    part.description,
                    device.inv_number,
                    device.serial_number
                FROM
                    system_to_device
                    INNER JOIN system ON system_to_device.system_id = system.id
                    INNER JOIN device ON system_to_device.device_id = device.id
                    INNER JOIN part ON device.part_id = part.id
                WHERE
                    system.id = %s
                ORDER BY
                    part.description ASC
            """, id)
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"       
        finally:
            cursor.close()

def get_defects():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT id, description FROM defect ORDER BY description
            """)
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"       
        finally:
            cursor.close()

def get_fault_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT
                    system_id,
                    device_id,
                    defect_id,
                    time_of_complaint,
                    time_of_fixing,
                    developer_id,
                    work_description
                FROM
                    fault                           
                WHERE id = %s
            """, id)
            return cursor.fetchone()            
        except Exception as e:
            print(e)
            return None
        
def delete_fault(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("DELETE FROM fault WHERE id = %s", id)
            connection.commit()
        except Exception as e:
            connection.rollback()
        finally:
            cursor.close()

def validate_fault(system_id, defect_id, developer_id):
    connection = db_connect.get_connection()
    cur = connection.cursor()
  
    # Проверяем существование system_id
    cur.execute("SELECT id FROM system WHERE id = %s", (system_id,))
    if not cur.fetchone():
        raise ValueError("Указанная система не существует")
    # Проверяем существование defect_id
    cur.execute("SELECT id FROM defect WHERE id = %s", (defect_id,))
    if not cur.fetchone():
        raise ValueError("Указанная неисправность не существует")
    # Проверяем существование developer_id
    cur.execute("SELECT id FROM developer WHERE id = %s", (developer_id,))
    if not cur.fetchone():
        raise ValueError("Указанный разработчик не существует")
    
    cur.close()