import app.utils.db_connect as db_connect
from app.models.software import Software
from app.models.communication import Communication

class Device:
    def __init__(self, source):
        self.id = source['id']
        self.project = source['project']
        self.last_update = source['last_update']
        self.last_backup = source['last_backup']
        self.purpose = source['purpose']
        self.serial_number = source['serial_number']
        self.inv_number = source['inv_number']
        self.nom_number = source['nom_number']
        self.manufactured = source['manufactured']
        self.updated = source['updated']
        self.manufacturer = source['manufacturer']
        self.model = source['model']
        self.description = source['description']
        self.order_code = source['order_code']
        self.document_id = source['document_id']
        self.get_software_list()
        self.get_communication_list()
    def to_dict(self):
        return self.__dict__
    
    def get_software_list(self):
        connection = db_connect.get_connection()
        with connection.cursor() as cursor:
            try:
                cursor.execute(f"""
                                SELECT
                                    software.id,
                                    software.title,
                                    software.version,
                                    software.description,
                                    software.license,
                                    software.checksum,
                                    software.storage_label
                                FROM
                                    device
                                    LEFT JOIN device_to_software ON device_to_software.device_id = device.id
                                    LEFT JOIN software ON device_to_software.software_id = software.id
                                WHERE
                                    device.id = {self.id}
                                    """)
                response = cursor.fetchall()
                connection.close()
                if response[0]['id'] != None:
                    self.software_list = []
                    for resp in response:
                        self.software_list.append(Software(resp))
            except Exception as e:
                print (e)

    def get_communication_list(self):
        connection = db_connect.get_connection()
        with connection.cursor() as cursor:
            try:
                cursor.execute(f"""
                                SELECT
                                    device_to_communication.address,
                                    device_to_communication.parameters,
                                    device_to_communication.note,
                                    communication.id,
                                    communication.protocol,
                                    communication.interface 
                                FROM
                                    device
                                    LEFT JOIN device_to_communication ON device_to_communication.device_id = device.id
                                    LEFT JOIN communication ON device_to_communication.communication_id = communication.id 
                                WHERE
                                    device.id = {self.id}
                                    """)
                response = cursor.fetchall()
                connection.close()
                if response[0]['id'] != None:
                    self.communication_list = []
                    for resp in response:
                        self.communication_list.append(Communication(resp))
            except Exception as e:
                print (e)

def get_device_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT part_id, serial_number, inv_number, nom_number, 
                manufactured, last_update
                FROM
                device
                WHERE id = %s
            """, id)
            return cursor.fetchone()            
        except Exception as e:
            print(e)
            return None

def update_device(form, id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE device SET
                    part_id = %s,
                    serial_number = %s,
                    inv_number = %s,
                    nom_number = %s,
                    manufactured = %s,
                    last_update = %s
                WHERE id = %s
            """, (
                form.part_id.data,
                form.serial_number.data,
                form.inv_number.data,
                form.nom_number.data,
                form.manufactured.data,
                form.last_update.data,
                id
            ))
            connection.commit()
        except Exception as e:
            print(e)
            connection.rollback()
        finally:
            cursor.close()