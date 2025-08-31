from flask_wtf import FlaskForm
from wtforms import BooleanField, DateField, IntegerField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, NumberRange, URL, Optional

class DeviceForm(FlaskForm):
    part_id = SelectField('Устройство', coerce=int, validators=[DataRequired()])
    serial_number = StringField('Серийный номер', validators=[Optional()])
    inv_number = StringField('Инвентарный номер', validators=[Optional()])
    nom_number = StringField('Номенклатурный номер', validators=[Optional()])
    manufactured = DateField('Дата производства', format='%Y-%m-%d', validators=[Optional()])
    last_update = DateField('Дата обновления', format='%Y-%m-%d', validators=[Optional()])

    def populate_from_record(self, record):
        self.part_id.data = record['part_id']
        self.serial_number.data = record['serial_number']
        self.inv_number.data = record['inv_number']
        self.nom_number.data = record['nom_number']
        self.manufactured.data = record['manufactured']
        self.last_update.data = record['last_update']

