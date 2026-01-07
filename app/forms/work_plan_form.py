from flask_wtf import FlaskForm
from wtforms import DateTimeLocalField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired
from datetime import datetime

class WorkPlanQueryForm(FlaskForm):
    start_date = DateTimeLocalField('Дата начала', 
                                    validators=[DataRequired()], 
                                    format='%Y-%m-%dT%H:%M',
                                    default=datetime.now())
    end_date = DateTimeLocalField('Дата окончания', 
                                   validators=[DataRequired()], 
                                   format='%Y-%m-%dT%H:%M',
                                   default=lambda: datetime.now().replace(hour=23, minute=59, second=59))
    submit = SubmitField('Обновить списки разработчиков и заданий')

class DeveloperTaskForm(FlaskForm):
    developer_id = SelectField('Разработчик', coerce=int, validators=[DataRequired()])
    task_id = SelectField('Задание', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Сохранить распределение')