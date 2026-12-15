from flask_wtf import FlaskForm
from wtforms import (StringField, TextAreaField, SubmitField, BooleanField, SelectField, DateField, DecimalField,
                     IntegerField)
from wtforms.validators import Length, DataRequired, Regexp, Email
from wtforms import ValidationError
from app.models.users import User, Role
from ..utils import months, pos, neg
from sqlalchemy import or_, and_
from flask import current_app
from .names import RusFieldNames
from flask_login import current_user
from app.models.purchases import GroupGoods, Purchase

class EditProfileForm(FlaskForm):
    first_name = StringField('Имя', validators=[Length(0, 64)])
    last_name = StringField('Фамилия', validators=[Length(0, 64)])
    location = StringField('Местонахождение', validators=[Length(0, 64)])
    about_me = TextAreaField('Обо мне')
    submit = SubmitField('Сохранить')


class EditProfileAdminForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Length(1, 64), Email()])
    username = StringField('Логин', validators=[
        DataRequired(), Length(1, 64),
        Regexp('^[A-Za-z][A-Za-z0-9_.]*$', 0,
               'Usernames must have only letters, numbers, dots or '
               'underscores')])
    role = SelectField('Роль', coerce=int)
    first_name = StringField('Имя', validators=[Length(0, 64)])
    last_name = StringField('Фаимлия', validators=[Length(0, 64)])
    location = StringField('Местоположение', validators=[Length(0, 64)])
    confirmed = BooleanField('Подтвержден')
    about_me = TextAreaField('О себе')
    submit = SubmitField('Сохранить')

    def __init__(self, user, *args, **kwargs):
        super(EditProfileAdminForm, self).__init__(*args, **kwargs)
        self.role.choices = [(role.id, role.name)
                             for role in Role.query.order_by(Role.name).all()]
        self.user = user

    def validate_email(self, field):
        if field.data != self.user.email and \
                User.query.filter_by(email=field.data).first():
            raise ValidationError('Email уже зарегистрирован.')

    def validate_username(self, field):
        if field.data != self.user.username and \
                User.query.filter_by(username=field.data).first():
            raise ValidationError('Такой пользователь уже есть.')


class MonthAndYearTrnForm(FlaskForm):
    month = SelectField('Месяц', coerce=int)
    year = SelectField('Год', coerce=int)
    submit = SubmitField('OK')

    def __init__(self, *args, **kwargs):
        super(MonthAndYearTrnForm, self).__init__(*args, **kwargs)
        self.month.choices = [(k, v.capitalize()) for k, v in months.items()]
        self.year.choices = [(yr, yr) for yr in range(current_app.config['MONEYKEEPER_MIN_TRN_DATE'].year,
                                                      current_app.config['MONEYKEEPER_MAX_TRN_DATE'].year + 1)]

    def validate_month(self, field):
        if field.data not in [m for m in range(1, 13)]:
            raise ValidationError('Неверный месяц')

    def validate_year(self, field):
        if not current_app.config['MONEYKEEPER_MIN_TRN_DATE'].year \
               <= field.data <= current_app.config['MONEYKEEPER_MAX_TRN_DATE'].year:
            raise ValidationError('Год не входит в допустимый диапазон')


class TrnAddForm(FlaskForm):
    purchase = SelectField('Затраты', coerce=int)
    date = DateField('Дата', validators=[DataRequired()])
    value = DecimalField('Сумма', validators=[DataRequired()])
    submit = SubmitField('Добавить')

    def __init__(self, user, opr_type='add', group_goods=None, purchase=None, trn=None, *args, **kwargs):
        super(TrnAddForm, self).__init__(*args, **kwargs)
        self.user = user
        if not group_goods:
            if purchase:
                self.group_goods = purchase.group_goods
            else:
                self.group_goods['id'] = None
        else:
            self.group_goods = group_goods
        self.opr_type = opr_type
        self.trn_type_id = self.group_goods.transaction_type_id
        self.purchase.choices = [
            (p.id, p.name)
            for p in Purchase.query.filter(and_(or_(Purchase.creator == self.user,
                                                    Purchase.author_id.is_(None))),
                                           GroupGoods.id == self.group_goods.id).join(GroupGoods).order_by(Purchase.name)]
        self.trn = trn

    def validate_purchase(self, field):
        p = Purchase.query.get(field.data)
        if p is None:
            raise ValidationError('Позиции не существует')
        if p.author_id not in [self.user.id, None]:
            raise ValidationError('Позиции не существует для данного пользователя')
        if p.group_goods_id != self.group_goods.id:
            raise ValidationError('Позиции не существует в указанной категории')

    def validate_value(self, field):
        try:
            val = field.data
            if self.trn_type_id == 1:
                field.data = pos(val)
            elif self.trn_type_id == 2:
                field.data = neg(val)
        except:
            raise ValidationError('Неверный формат')
        if self.opr_type == 'add':
            check_bal_error = (self.trn_type_id == 2 and abs(field.data) >= self.user.balance)
        else:
            value_delta = abs(field.data) - abs(self.trn.value)
            check_bal_error = (self.trn_type_id == 2 and value_delta >= self.user.balance)
        if check_bal_error:
            raise ValidationError('Отрицательный баланс')

    def validate_date(self, field):
        if not current_app.config['MONEYKEEPER_MIN_TRN_DATE'] \
                <= field.data <= current_app.config['MONEYKEEPER_MAX_TRN_DATE']:
            raise ValidationError('Дата не входит в допустимый диапазон')


class DateTrnForm(MonthAndYearTrnForm):
    day = SelectField('День', coerce=int)

    def __init__(self, *args, **kwargs):
        MonthAndYearTrnForm.__init__(self, *args, **kwargs)
        self.day.choices = [(d, d) for d in range(1, 32)]


class SettingsEditForm(FlaskForm):
    """General edit setting form"""
    save = SubmitField(RusFieldNames.SAVE)

    def __init__(self, *args, **kwargs):
        super(SettingsEditForm, self).__init__(*args, **kwargs)


class SettingsEditGroupsForm(SettingsEditForm):
    """Goods lookup maintance form"""
    name = StringField(RusFieldNames.NAME, validators=[Length(0, 40)])
    tr_type = SelectField(RusFieldNames.TRX_TYPE, coerce=int)
    description = TextAreaField(RusFieldNames.DESC)

    def __init__(self, *args, **kwargs):
        super(SettingsEditGroupsForm, self).__init__(*args, **kwargs)
        self.tr_type.choices = [(t.id, t.name) for t in current_user.get_tr_type_lookup().all()]


class SettingsEditPurchaseForm(SettingsEditForm):
    """Purchase lookup maintance form"""
    name = StringField(RusFieldNames.NAME, validators=[Length(0, 255)])
    group_goods = SelectField(RusFieldNames.GROUP_GOODS, coerce=int)
    priority = SelectField(RusFieldNames.PRIORITY, coerce=int)

    def __init__(self, *args, **kwargs):
        super(SettingsEditPurchaseForm, self).__init__(*args, **kwargs)
        self.group_goods.choices = [(g.id, g.name) for g in current_user.get_group_lookup().all()]
        self.priority.choices = [(p.id, p.name) for p in current_user.get_priorities_lookup().all()]


class SettingsEditPriorityForm(SettingsEditForm):
    """Priority lookup maintance form"""
    name = StringField(RusFieldNames.NAME, validators=[Length(0, 40)])
    score = IntegerField('score', default=0)

    def __init__(self, *args, **kwargs):
        super(SettingsEditPriorityForm, self).__init__(*args, **kwargs)
