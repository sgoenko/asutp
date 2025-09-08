import app.utils.db_connect as db_connect

class SystemForSummary:
    def __init__(self, response):
        self.department = response['department']
        self.title = response['title']
        self.id = response['id']
        self.building = response['building']
        self.phoneNumber = response['phoneNumber']
        self.number_of_devices = response['number_of_devices']

    def to_dict(self):
        return self.__dict__
    
def get_summary(selected_department, description, phone_number, building, inv_number, comm_address):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = (f"""
                        SELECT 
                            department.name AS department,
                            system.title,
                            room.phoneNumber,
                            building.title as building,
                            system_to_device.system_id AS id,
                            COUNT(system_to_device.device_id) AS number_of_devices 
                        FROM
                            system_to_device
                            JOIN system ON system_to_device.system_id = system.id 
                            JOIN subdep ON system.subdep_id = subdep.id
                            JOIN room ON system.room_id = room.id
                            JOIN building ON room.building_id = building.id
                            JOIN department ON subdep.department_id = department.id
                            LEFT JOIN device ON system_to_device.device_id = device.id
                            LEFT JOIN device_to_communication ON device.id = device_to_communication.device_id
                        WHERE 1=1
                    """)
            params = []
            # Добавляем условия фильтрации
            if selected_department:
                query += " AND department.id = %s"
                params.append(selected_department)
            if description:
                query += " AND system.title LIKE %s"
                params.append(f"%{description}%")
            if phone_number:
                query += " AND room.phoneNumber LIKE %s"
                params.append(f"%{phone_number}%")
            if building:
                query += " AND building.title LIKE %s"
                params.append(f"%{building}%")
            if inv_number:
                query += " AND device.inv_number LIKE %s"
                params.append(f"%{inv_number}%")
            if comm_address:
                query += " AND (device_to_communication.address LIKE %s OR device_to_communication.note LIKE %s)"
                params.append(f"%{comm_address}%")
                params.append(f"%{comm_address}%")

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