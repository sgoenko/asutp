from flask_wtf import FlaskForm
from wtforms import FloatField, IntegerField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, ValidationError, Optional


def NotEqualTo(fieldname, message=None):
    if message is None:
        message = 'значение не должно совпадать'

    def _not_equal_to(form, field):
        other_field = getattr(form, fieldname)
        if field.data == other_field.data:
            raise ValidationError(message)
    return _not_equal_to

class PositionForm(FlaskForm):
    system_id = SelectField('Система', coerce=int, validators=[DataRequired()])
    device_id = SelectField('Корзина, слот, модуль', coerce=int, validators=[Optional()])
    channel = IntegerField('Канал', validators=[Optional()])
    qualifier_id = SelectField('Примечание', coerce=int, validators=[Optional()])
    name = StringField('Позиция', validators=[Optional()])
    description = StringField('Наименование', validators=[DataRequired()])
    unit_id = SelectField('Единицы измерения', coerce=int, validators=[Optional()])
    min = FloatField('Шкала, минимум', validators=[Optional()])
    bmin = FloatField('Блокировка, минимум', validators=[Optional()])
    smin1 = FloatField('Сигнализация, минимум, 1', validators=[Optional()])
    smin2 = FloatField('Сигнализация, минимум, 2', validators=[Optional(), NotEqualTo('smin1', 'не должно совпадать c Сигнализация, минимум, 1')])
    rmin = FloatField('Регламент, минимум', validators=[Optional()])
    rmax = FloatField('Регламент, максимум', validators=[Optional()])
    smax1 = FloatField('Сигнализация, максимум, 1', validators=[Optional()])
    smax2 = FloatField('Сигнализация, максимум, 2', validators=[Optional(), NotEqualTo('smax1', 'не должно совпадать c Сигнализация, максимум, 1')])
    bmax1 = FloatField('Блокировка, максимум, 1', validators=[Optional()])
    bmax2 = FloatField('Блокировка, максимум, 2', validators=[Optional(), NotEqualTo('bmax1', 'не должно совпадать c Блокировка, максимум, 1')])
    max = FloatField('Шкала, максимум', validators=[Optional()])
    submit = SubmitField('Сохранить')

    def populate_from_record(self, record):
        self.system_id.data = record['system_id']
        self.device_id.data = record['device_id']
        self.channel.data = record['channel']
        self.qualifier_id.data = record['qualifier_id']
        self.name.data = record['name']
        self.description.data = record['description']
        self.unit_id.data = record['unit_id']
        if 'min' in record:
            self.min.data = record['min']
        if 'bmin' in record:
            self.bmin.data = record['bmin']
        if 'smin1' in record:
            self.smin1.data = record['smin1']
        if 'smin2' in record:
            self.smin2.data = record['smin2']
        if 'rmin' in record:
            self.rmin.data = record['rmin']
        if 'rmax' in record:
            self.rmax.data = record['rmax']
        if 'smax1' in record:
            self.smax1.data = record['smax1']
        if 'smax2' in record:
            self.smax2.data = record['smax2']
        if 'bmax1' in record:
            self.bmax1.data = record['bmax1']
        if 'bmax2' in record:
            self.bmax2.data = record['bmax2']
        if 'max' in record:
            self.max.data = record['max']

    def select_system(self, system_id):
        self.system_id.data = system_id

