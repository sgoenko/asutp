from flask_wtf import FlaskForm
from wtforms import DateField, FieldList, FormField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Optional

class CommunicationEntryForm(FlaskForm):
    communication_id = SelectField('Тип связи', coerce=int, validators=[Optional()])
    address = StringField('Адрес', validators=[Optional()])
    parameters = StringField('Параметры', validators=[Optional()])
    note = StringField('Примечание', validators=[Optional()])

class SoftwareEntryForm(FlaskForm):
    software_id = SelectField('Программное обеспечение', coerce=int, validators=[Optional()])
    note = StringField('Примечание', validators=[Optional()])

class DeviceForm(FlaskForm):
    part_id = SelectField('Устройство', coerce=int, validators=[DataRequired()])
    purpose_id = SelectField('Назначение', coerce=int, validators=[DataRequired()])
    project = StringField('Проект', validators=[Optional()])
    serial_number = StringField('Серийный номер', validators=[Optional()])
    inv_number = StringField('Инвентарный номер', validators=[Optional()])
    nom_number = StringField('Номенклатурный номер', validators=[Optional()])
    manufactured = DateField('Дата производства', format='%Y-%m-%d', validators=[Optional()])
    last_update = DateField('Дата обновления', format='%Y-%m-%d', validators=[Optional()])
    last_backup = DateField('Дата последнего бэкапа', format='%Y-%m-%d', validators=[Optional()])
    
    # Динамические поля для интерфейсов и ПО
    communications = FieldList(FormField(CommunicationEntryForm), min_entries=0)
    software_list = FieldList(FormField(SoftwareEntryForm), min_entries=0)
    
    # Кнопки для добавления новых полей
    add_communication = SubmitField('Добавить')
    add_software = SubmitField('Добавить')
    submit = SubmitField('Сохранить все изменения')

    def populate_from_record(self, record):
        self.part_id.data = record['part_id']
        self.purpose_id.data = record['purpose_id']
        self.project.data = record['project']
        self.serial_number.data = record['serial_number']
        self.inv_number.data = record['inv_number']
        self.nom_number.data = record['nom_number']
        self.manufactured.data = record['manufactured']
        self.last_update.data = record['last_update']
        self.last_backup.data = record['last_backup']
    
    def validate(self, extra_validators=None):
        # Пропускаем валидацию при нажатии кнопок добавления
        if 'add_communication' in self.data or 'add_software' in self.data:
            return True
        return super().validate(extra_validators)

class AddDeviceForm(FlaskForm):
    device_id = SelectField('Устройство', coerce=int, validators=[DataRequired()])
    purpose_id = SelectField('Назначение', coerce=int, validators=[DataRequired()])
    title = StringField('Название устройства', validators=[Optional()])
    last_update = DateField('Дата обновления ПО', format='%Y-%m-%d', validators=[Optional()])
    last_backup = DateField('Дата последнего бэкапа', format='%Y-%m-%d', validators=[Optional()])
    
    submit = SubmitField('Добавить устройство')