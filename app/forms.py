from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, IntegerField, DecimalField, SelectField, DateTimeLocalField
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional, ValidationError
from datetime import datetime, timedelta
import unicodedata

def validate_full_name(form, field):
    """Разрешает буквы, пробелы, дефис и апостроф; запрещает цифры и знаки."""
    value = (field.data or "").strip()
    if not value or not any(unicodedata.category(ch).startswith("L") for ch in value):
        raise ValidationError("Введите корректные ФИО.")
    for ch in value:
        if not (unicodedata.category(ch).startswith(("L", "M")) or ch in " -'"):
            raise ValidationError("ФИО может содержать только буквы, пробелы, дефис и апостроф.")
    if len(value) < 2:
        raise ValidationError("ФИО должно содержать не менее 2 символов.")

def validate_future_datetime(form, field):
    if field.data and field.data < datetime.now() + timedelta(minutes=1):
        raise ValidationError("Выберите дату и время не раньше следующей минуты. Заявки задним числом запрещены.")

class RegisterForm(FlaskForm):
    full_name = StringField("ФИО", validators=[DataRequired(), Length(min=2, max=120), validate_full_name])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Пароль", validators=[DataRequired(), Length(min=10, max=128)])
    submit = SubmitField("Зарегистрироваться")

class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Пароль", validators=[DataRequired()])
    submit = SubmitField("Войти")

class PropertyForm(FlaskForm):
    title = StringField("Название", validators=[DataRequired(), Length(max=180)])
    city = StringField("Город", validators=[DataRequired(), Length(max=100)])
    address = StringField("Адрес", validators=[DataRequired(), Length(max=255)])
    price = DecimalField("Цена, ₽", validators=[DataRequired(), NumberRange(min=1)])
    rooms = IntegerField("Комнат", validators=[DataRequired(), NumberRange(min=0, max=30)])
    area = DecimalField("Площадь, м²", validators=[DataRequired(), NumberRange(min=1)])
    property_type = SelectField("Тип", choices=[("Квартира","Квартира"),("Дом","Дом"),("Студия","Студия"),("Таунхаус","Таунхаус")])
    description = TextAreaField("Описание", validators=[Optional(), Length(max=5000)])
    owner_name = StringField("Имя собственника (скрыто)", validators=[Optional(), Length(max=120)])
    owner_phone = StringField("Телефон собственника (скрыто)", validators=[Optional(), Length(max=40)])
    submit = SubmitField("Сохранить")

class ViewingRequestForm(FlaskForm):
    preferred_datetime = DateTimeLocalField("Желаемая дата и время", format="%Y-%m-%dT%H:%M", validators=[DataRequired(), validate_future_datetime])
    message = TextAreaField("Комментарий", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Отправить заявку")

class StatusForm(FlaskForm):
    status = SelectField("Статус", choices=[("new","Новая"),("confirmed","Подтверждена"),("completed","Завершена"),("rejected","Отклонена")])
    submit = SubmitField("Обновить")


class UserRoleForm(FlaskForm):
    role = SelectField("Роль", choices=[("client", "Клиент"), ("employee", "Сотрудник"), ("admin", "Администратор")], validators=[DataRequired()])
    submit = SubmitField("Сохранить роль")
