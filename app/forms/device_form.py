from flask_wtf import FlaskForm
from wtforms import DateField, FieldList, FormField, IntegerField, SelectField, StringField, SubmitField, HiddenField
from wtforms.validators import DataRequired, Optional

class CommunicationEntryForm(FlaskForm):
    communication_id = SelectField('Тип связи', coerce=int, validators=[Optional()])
    address = StringField('Адрес', validators=[Optional()])
    parameters = StringField('Параметры (маска, шлюз)', validators=[Optional()])
    note = StringField('Дополнительные параметры (внешний адрес)', validators=[Optional()])
    delete = HiddenField('Удалить', default='0')

class SoftwareEntryForm(FlaskForm):
    software_id = SelectField('Программное обеспечение', coerce=int, validators=[Optional()])
    note = StringField('Примечание', validators=[Optional()])
    delete = HiddenField('Удалить', default='0')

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
    rack = IntegerField('Корзина', validators=[Optional()])
    slot = IntegerField('Слот', validators=[Optional()])
    
    # Динамические поля для интерфейсов и ПО
    communications = FieldList(FormField(CommunicationEntryForm), min_entries=0)
    software_list = FieldList(FormField(SoftwareEntryForm), min_entries=0)
    
    # Кнопки для добавления/удаления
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
        self.rack.data = record['rack']
        self.slot.data = record['slot']
    
    def validate(self, extra_validators=None):
        # Пропускаем валидацию при нажатии кнопок добавления
        if 'add_communication' in self.data or 'add_software' in self.data:
            return True
        return super().validate(extra_validators)
    
class DeviceActivationForm(FlaskForm):
    system_id = SelectField('Система', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Переместить устройство в выбранную систему')

    def populate_from_record(self, record):
        self.system_id.data = record['system_id']
   
