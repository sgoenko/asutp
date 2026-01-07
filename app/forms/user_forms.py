from flask_wtf import FlaskForm
from wtforms import BooleanField, IntegerField, PasswordField, StringField, SubmitField, SelectField
from wtforms.validators import DataRequired, Length, EqualTo, ValidationError, NumberRange

from ..models.user import get_by_login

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
    login = StringField('Логин', validators=[DataRequired(), Length(min=6, max=12)], render_kw={
        'class':'form-control',
        'placeholder':'Имя входа'
    })
    password = PasswordField('Пароль', validators=[DataRequired(), Length(min=6, max=12)], render_kw={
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
        user = get_by_login(login.data)
        if user:
            if user.password:
                raise ValidationError('Пользователь уже зарегистрирован в системе. Выберите другое имя входа.')   
        else:
            raise ValidationError('Пользователь не имеет прав на регистрацию. Выберите другое имя входа.')   

class ProfileForm(FlaskForm):
    per_page = IntegerField('Записей на странице', validators=[DataRequired(), NumberRange(min=20, max=200, message=None)])
    submit = SubmitField('Изменить', render_kw={
        'class':'btn btn-outline-warning'
    })

    def populate_from_record(self, record):
        self.per_page.data = record.per_page

class UserManagementForm(FlaskForm):
    user_id = SelectField('Пользователь', coerce=int, validators=[DataRequired()])
    role = SelectField('Роль', choices=[
        ('admin', 'Администратор'),
        ('dev', 'Разработчик')
    ], validators=[DataRequired()])
    submit = SubmitField('Изменить роль', render_kw={
        'class': 'btn btn-primary'
    })