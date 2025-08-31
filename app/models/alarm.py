import app.utils.db_connect as db_connect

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
    
def get_alarms():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                        SELECT
                            a.Date AS date,
                            a.Time AS time,
                            a.Militime AS mili_time,
                            IF ( a.TransType = 'InAlm', 'Срабатывание сигнализации', 'Возврат в норму' ) AS alarm_type,
                            a.TagName AS tag_name,
                            p.pos_name AS pos_name,
                            p.pos_description AS pos_description,
                            a.TagValue AS tag_value,
                            IF ( a.TagType = 'A', 'Аналоговый', 'Дискретный' ) AS tag_type,
                            a.ThreshVal AS thresh_val 
                        FROM
                            (( alarm a JOIN local_datalog_pos p ) JOIN alarm_config_datetime_interval acdi ) 
                        WHERE
                            a.TagName = p.tag_db_name 
                            AND a.Date + INTERVAL time_to_sec( a.Time ) SECOND >= acdi.start 
                            AND a.Date + INTERVAL time_to_sec( a.Time ) SECOND <= acdi.end 
                        ORDER BY
                            a.Date,
                            a.Time
                                """)
            response = cursor.fetchall()
            connection.close()
            alarms = []
            for resp in response:
                alarms.append(Alarm(resp))
            return alarms
        except Exception as e:
            print(e)
            return "[]"