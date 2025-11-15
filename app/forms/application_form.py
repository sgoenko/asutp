from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, ValidationError, Optional


class ApplicationForm(FlaskForm):
    job_id = SelectField('Вид работы', coerce=int, validators=[DataRequired()])
    customer = StringField('Заказчик', validators=[DataRequired()])
    system_id = SelectField('Система', coerce=int, validators=[DataRequired()])
    description = TextAreaField('Краткое описание', validators=[DataRequired()], render_kw={
        'rows': 10,      # Высота в строках текста
        'style': 'resize: none;'  # Отключить изменение размера (опционально)
    })
    annex = StringField('Приложение', validators=[Optional()])
    reason = StringField('Основание для выполнения работ', validators=[DataRequired()])
    deadline = DateField('Срок исполнения', format='%Y-%m-%d', validators=[Optional()])
    head_of_department = StringField('Руководитель подразделения заказчика', validators=[Optional()])
    metrologist = StringField('Главный метролог', validators=[Optional()])
    control_service = StringField('Служба КИП и А', validators=[Optional()])
    submit = SubmitField('Сохранить')

    def populate_from_record(self, record):
        self.job_id.data = record['job_id']
        self.customer.data = record['customer']
        self.system_id.data = record['system_id']
        self.description.data = record['description']
        self.annex.data = record['annex']
        self.reason.data = record['reason']
        self.deadline.data = record['deadline']
        self.head_of_department.data = record['head_of_department']
        self.metrologist.data = record['metrologist']
        self.control_service.data = record['control_service']
        
    def select_system(self, system_id):
        self.system_id.data = system_id

