from flask_wtf import FlaskForm
from wtforms import DateTimeLocalField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired

class ChangelogForm(FlaskForm):
    date_time = DateTimeLocalField('Время', validators=[DataRequired()], format='%Y-%m-%dT%H:%M')  
    reason = StringField('Причина', validators=[DataRequired()])
    system_id = SelectField('Система', coerce=int, validators=[DataRequired()])
    project_type_id = SelectField('Проект', coerce=int, validators=[DataRequired()])
    developer_id = SelectField('Разработчик', coerce=int, validators=[DataRequired()])
    description = TextAreaField('Описание', validators=[DataRequired()], render_kw={
        'rows': 10,      # Высота в строках текста
        'style': 'resize: none;'  # Отключить изменение размера (опционально)
    })
    submit = SubmitField('Сохранить')
    
    def populate_from_record(self, record):
        self.date_time.data = record['date_time']
        self.reason.data = record['reason']
        self.system_id.data = record['system_id']
        self.project_type_id.data = record['project_type_id']
        self.developer_id.data = record['developer_id']
        self.description.data = record['description']
