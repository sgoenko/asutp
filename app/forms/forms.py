import datetime
from flask_wtf import FlaskForm
from wtforms import BooleanField, DateField, FloatField, PasswordField, SelectField, StringField, SubmitField, TextAreaField, TimeField
from wtforms.validators import DataRequired, Length, EqualTo, ValidationError, Optional

from ..models.user import getByLogin

MONTHS = [
    (1, 'Январь'), (2, 'Февраль'), (3, 'Март'), (4, 'Апрель'),
    (5, 'Май'), (6, 'Июнь'), (7, 'Июль'), (8, 'Август'),
    (9, 'Сентябрь'), (10, 'Октябрь'), (11, 'Ноябрь'), (12, 'Декабрь')
]

def NotEqualTo(fieldname, message=None):
    if message is None:
        message = 'Значение не должно совпадать'

    def _not_equal_to(form, field):
        other_field = getattr(form, fieldname)
        if field.data == other_field.data:
            raise ValidationError(message)
    return _not_equal_to

class PositionForm(FlaskForm):
    system_id = SelectField('Система', coerce=int, validators=[DataRequired()])
    name = StringField('Позиция', validators=[DataRequired()])
    description = StringField('Наименование', validators=[DataRequired()])
    unit_id = SelectField('Единицы измерения', coerce=int, validators=[Optional()])
    min = FloatField('Шкала, минимум', validators=[Optional()])
    bmin = FloatField('Блокировка, минимум', validators=[Optional()])
    smin1 = FloatField('Сигнализация, минимум, 1', validators=[Optional()])
    smin2 = FloatField('Сигнализация, минимум, 2', validators=[Optional(), NotEqualTo('smin1')])
    rmin = FloatField('Регламент, минимум', validators=[Optional()])
    rmax = FloatField('Регламент, максимум', validators=[Optional()])
    smax1 = FloatField('Сигнализация, максимум, 1', validators=[Optional()])
    smax2 = FloatField('Сигнализация, максимум, 2', validators=[Optional(), NotEqualTo('smax1')])
    bmax1 = FloatField('Блокировка, максимум, 1', validators=[Optional()])
    bmax2 = FloatField('Блокировка, максимум, 2', validators=[Optional(), NotEqualTo('bmax1')])
    max = FloatField('Шкала, максимум', validators=[Optional()])
    submit = SubmitField('Сохранить')

    def populate_from_record(self, record):
        self.system_id.data = record['system_id']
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

class LoginForm(FlaskForm):
    login = StringField('Логин', validators=[DataRequired(), Length(min=6, max=16)], render_kw={
        'class':'form-control',
        'placeholder':'Имя входа'
    })
    password = PasswordField('Пароль', validators=[DataRequired()], render_kw={
        'class':'form-control',
        'placeholder':'Пароль'
    })
    remember = BooleanField('Запомнить меня', render_kw={
        'class':'form-check-input',
        'type':'checkbox',
        'checked':''
    })
    submit = SubmitField('Войти', render_kw={
        'class':'btn btn-outline-warning'
    })

class RegistrationForm(FlaskForm):
    login = StringField('Логин', validators=[DataRequired(), Length(min=6, max=16)], render_kw={
        'class':'form-control',
        'placeholder':'Имя входа'
    })
    password = PasswordField('Пароль', validators=[DataRequired()], render_kw={
        'class':'form-control',
        'placeholder':'Пароль'
    })
    confirm_password = PasswordField('Подтвердите пароль', validators=[DataRequired(), EqualTo('password')], render_kw={
        'class':'form-control',
        'placeholder':'Подтверждение пароля'
    })
    submit = SubmitField('Зарегистрировать', render_kw={
        'class':'btn btn-outline-warning'
    })

    def validate_login(self, login):
        user = getByLogin(login.data)
        if user:
            if user.password:
                raise ValidationError('Пользователь уже зарегистрирован в системе. Выберте другое имя входа.')   
        else:
            raise ValidationError('Пользователь не имеет прав на регистрацию. Выберте другое имя входа.')   
