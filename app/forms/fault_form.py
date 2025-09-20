from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Optional
from wtforms.fields import DateTimeLocalField  

class FaultForm(FlaskForm):
    system_id = SelectField('Система', coerce=int, validators=[DataRequired()])
    device_id = SelectField('Устройство', coerce=int, validators=[DataRequired()])
    defect_id = SelectField('Причина', coerce=int, validators=[DataRequired()])
    new_defect = StringField('Новая причина', validators=[Optional()])  
    time_of_complaint = DateTimeLocalField('Время обращения', validators=[DataRequired()], format='%Y-%m-%dT%H:%M')  
    time_of_fixing = DateTimeLocalField('Время исправления', validators=[Optional()], format='%Y-%m-%dT%H:%M')  
    developer_id = SelectField('Разработчик', coerce=int, validators=[DataRequired()])
    work_description = TextAreaField('Произведенные действия', validators=[DataRequired()], render_kw={
        'rows': 10,
        'style': 'resize: none;'
    })
    submit = SubmitField('Сохранить')
    
    def populate_from_record(self, record):
        self.system_id.data = record['system_id']
        self.device_id.data = record['device_id']
        self.defect_id.data = record['defect_id']
        self.time_of_complaint.data = record['time_of_complaint']
        self.time_of_fixing.data = record['time_of_fixing']
        self.developer_id.data = record['developer_id']
        self.work_description.data = record['work_description']