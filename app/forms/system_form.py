from flask_wtf import FlaskForm
from wtforms import BooleanField, IntegerField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, NumberRange, URL, Optional

class SystemForm(FlaskForm):
    title = StringField('Наименование', validators=[DataRequired()])
    uid = StringField('UID', validators=[DataRequired()])
    subdep_id = SelectField('Отделение', coerce=int, validators=[DataRequired()])
    room_id = SelectField('Помещение', coerce=int, validators=[DataRequired()])
    type_tag = StringField('Тип', validators=[DataRequired()])
    emp = BooleanField('ПАЗ', validators=[Optional()])
    foundation = IntegerField('Год разработки', validators=[Optional(), NumberRange(min=1990, max=2050, message=None)])
    start_of_oper = IntegerField('Год ввода в эксплуатацию', validators=[Optional(), NumberRange(min=1990, max=2050, message=None)])
    user_manual_id = SelectField('Инструкция', coerce=int, validators=[Optional()])
    add_info = StringField('Wiki', validators=[URL(), Optional()])
    note = StringField('Примечание', validators=[Optional()])
    submit = SubmitField('Сохранить')

    def populate_from_record(self, record):
        self.title.data = record['title']
        self.uid.data = record['uid']
        self.subdep_id.data = record['subdep_id']
        self.room_id.data = record['room_id']
        self.type_tag.data = record['type_tag']
        self.emp.data = record['emp']
        self.foundation.data = record['foundation']
        self.start_of_oper.data = record['start_of_oper']
        self.user_manual_id.data = record['user_manual_id']
        self.add_info.data = record['add_info']
        self.note.data = record['note']

