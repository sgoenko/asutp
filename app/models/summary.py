import app.utils.db_connect as db_connect

class SystemForSummary:
    def __init__(self, response):
        self.department = response['department']
        self.title = response['title']
        self.id = response['id']
        self.number_of_devices = response['number_of_devices']

    def to_dict(self):
        return self.__dict__
    
def get_summary(selected_department, search_query):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = (f"""
                        SELECT DISTINCT
                            department.name AS department,
                            system.title,
                            system_to_device.system_id AS id,
                            count( system_to_device.device_id ) AS number_of_devices 
                        FROM
                        (((
                            system_to_device
                            JOIN system ON ( system_to_device.system_id = system.id ))
                            JOIN subdep ON ( system.subdep_id = subdep.id ))
                            JOIN department ON ( subdep.department_id = department.id )) 
                            WHERE 1=1
                    """)
            params = []
            # Добавляем условия фильтрации
            if selected_department:
                query += " AND department.id = %s"
                params.append(selected_department)
            if search_query:
                query += " AND system.title LIKE %s"
                params.append(f"%{search_query}%")

            query += " GROUP BY system_to_device.system_id ORDER BY department, id "
            
            cursor.execute(query, params)
            response = cursor.fetchall()
            connection.close()
            system_list = []
            for resp in response:
                system_list.append(SystemForSummary(resp))

            return system_list
            
        except Exception as e:
            print(e)
            return "[]"