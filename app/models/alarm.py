import app.utils.db_connect as db_connect
from datetime import datetime

class Alarm:
    def __init__(self, response):
        self.date = response['date']
        self.time = response['time']
        self.mili_time = response['mili_time']
        self.alarm_type = response['alarm_type']
        self.tag_name = response['tag_name']
        self.pos_name = response['pos_name']
        self.pos_description = response['pos_description']
        self.tag_value = response['tag_value']
        self.tag_type = response['tag_type']
        self.thresh_val = response['thresh_val']

    def to_dict(self):
        return self.__dict__

def get_alarms(start_time, end_time, position, description, alarm_type):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            sql = """
                SELECT
                    a.Date AS date,
                    a.Time AS time,
                    a.Militime AS mili_time,
                    CASE
                        WHEN a.TransType = 'InAlm' THEN 'Срабатывание'
                        WHEN a.TransType = 'Acked' THEN 'Подтверждение'
                        ELSE 'Возврат в норму' 
                    END AS alarm_type,
                    a.TagName AS tag_name,
                    p.pos_name AS pos_name,
                    p.pos_description AS pos_description,
                    a.TagValue AS tag_value,
                    IF ( a.TagType = 'A', 'Аналоговый', 'Дискретный' ) AS tag_type,
                    a.ThreshVal AS thresh_val 
                FROM
                    alarm a JOIN local_datalog_pos p
                WHERE
                    a.TagName = p.tag_db_name 
            """
            
            params = []
            
            if start_time:
                try:
                    # Парсим datetime из формата фронтенда
                    start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                    
                    sql += """
                        AND (STR_TO_DATE(CONCAT(a.Date, ' ', a.Time), '%%Y-%%m-%%d %%H:%%i:%%s') 
                        > %s)
                    """
                    params.append(start_dt)
                    
                except ValueError as e:
                    print(f"Ошибка парсинга даты: {e}")
                    pass

            if end_time:
                try:
                    # Парсим datetime из формата фронтенда
                    end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
                    
                    sql += """
                        AND (STR_TO_DATE(CONCAT(a.Date, ' ', a.Time), '%%Y-%%m-%%d %%H:%%i:%%s') 
                        < %s)
                    """
                    params.append(end_dt)
                    
                except ValueError as e:
                    print(f"Ошибка парсинга даты: {e}")
                    pass
            
            if position:
                sql += " AND p.pos_name LIKE %s"
                params.append(f"%{position}%")
            
            if description:
                sql += " AND p.pos_description LIKE %s"
                params.append(f"%{description}%")           

            if alarm_type:
                sql += " AND a.TagType LIKE %s"
                params.append(f"%{alarm_type}%")           

            sql += """
                ORDER BY
                    a.Date,
                    a.Time
            """
            
            cursor.execute(sql, params)
            response = cursor.fetchall()
            connection.close()
            alarms = []
            for resp in response:
                alarms.append(Alarm(resp))
            return alarms
        except Exception as e:
            print(f"Ошибка получения данных: {e}")
            return []

def update_alarm(rows):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("TRUNCATE TABLE alarm")

            sql_query = """INSERT INTO 
                    alarm (Date, Time, Militime, TransType, TagName, TagValue, TagType, ThreshVal, ThreshNum, ThreshLabl, Severity,
                            DstFlag, UserId, AlarmType, Dscription, UserStn, LoggingStn) 
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
            cursor.executemany(sql_query, rows)
            connection.commit()

            return True
        except Exception as e:
            print(e)
            return False
            
