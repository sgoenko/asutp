from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Optional


class LogPositionForm(FlaskForm):
    system_id = SelectField('Система', coerce=int, validators=[DataRequired()])
    tag_name = StringField('Имя тега', validators=[Optional()])
    name = StringField('Позиция', validators=[Optional()])
    description = StringField('Наименование', validators=[DataRequired()])
    submit = SubmitField('Сохранить')

    def populate_from_record(self, record):
        self.system_id.data = record['system_id']
        self.tag_name.data = record['tag_name']
        self.name.data = record['name']
        self.description.data = record['description']

    def select_system(self, system_id):
        self.system_id.data = system_id

