import datetime
from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, SubmitField, TextAreaField, TimeField
from wtforms.validators import DataRequired


MONTHS = [
    (1, 'Январь'), (2, 'Февраль'), (3, 'Март'), (4, 'Апрель'),
    (5, 'Май'), (6, 'Июнь'), (7, 'Июль'), (8, 'Август'),
    (9, 'Сентябрь'), (10, 'Октябрь'), (11, 'Ноябрь'), (12, 'Декабрь')
]

class ChangelogForm(FlaskForm):
    date = DateField('Дата', format='%Y-%m-%d', validators=[DataRequired()])
    time = TimeField('Время', format='%H:%M', validators=[DataRequired()])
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
        self.date.data = record['date']
        self.time.data = datetime.datetime.now().time()        
#        self.time.data = record['time']
        self.reason.data = record['reason']
        self.system_id.data = record['system_id']
        self.project_type_id.data = record['project_type_id']
        self.developer_id.data = record['developer_id']
        self.description.data = record['description']

