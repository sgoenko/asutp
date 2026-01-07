from flask_wtf import FlaskForm
from wtforms import DateTimeLocalField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired
from datetime import datetime, timedelta

class WorkPlanQueryForm(FlaskForm):
    start_date = DateTimeLocalField('Дата начала', 
                                    validators=[DataRequired()], 
                                    format='%Y-%m-%dT%H:%M',
                                    default=datetime.now().replace(hour=20, minute=00, second=00))
    end_date = DateTimeLocalField('Дата окончания', 
                                   validators=[DataRequired()], 
                                   format='%Y-%m-%dT%H:%M',
                                   default=lambda: (datetime.now() + timedelta(days=1)).replace(hour=20, minute=00, second=00))
    submit = SubmitField('Обновить списки разработчиков и заданий')

class DeveloperTaskForm(FlaskForm):
    developer_id = SelectField('Разработчик', coerce=int, validators=[DataRequired()])
    task_id = SelectField('Задание', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Сохранить распределение')