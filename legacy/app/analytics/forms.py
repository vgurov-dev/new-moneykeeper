from flask import current_app
from flask_wtf import FlaskForm
from wtforms import SelectField, IntegerField, BooleanField
from ..utils import months


class MonthAndYearAnalyticsForm(FlaskForm):
    month = SelectField('Месяц', coerce=int)
    year = SelectField('Год', coerce=int)

    def __init__(self, *args, **kwargs):
        super(MonthAndYearAnalyticsForm, self).__init__(*args, **kwargs)
        self.month.choices = [(k, v.capitalize()) for k, v in months.items()]
        self.year.choices = [(yr, yr) for yr in range(current_app.config['MONEYKEEPER_MIN_TRN_DATE'].year,
                                                      current_app.config['MONEYKEEPER_MAX_TRN_DATE'].year + 1)]


class ViewForm(FlaskForm):
    view = SelectField('Период')
    month = IntegerField('Месяц')
    year = IntegerField('Год')

    def __init__(self, *args, **kwargs):
        super(ViewForm, self).__init__(*args, **kwargs)
        view_dict = {'6m': 'полгода', 'year': 'год'}
        self.view.choices = [(k, v) for k, v in view_dict.items()]

class ReportParametersForm(FlaskForm):
    last_month = SelectField('Месяц', coerce=int)
    last_year = SelectField('Год', coerce=int)
    limit = SelectField('Диапазон, мес', coerce=int)
    total_only = BooleanField('Только итог')

    def __init__(self, *args, **kwargs):
        super(ReportParametersForm, self).__init__(*args, **kwargs)
        self.last_month.choices = [(k, v.capitalize()) for k, v in months.items()]
        self.last_year.choices = [(yr, yr) for yr in range(current_app.config['MONEYKEEPER_MIN_TRN_DATE'].year,
                                                      current_app.config['MONEYKEEPER_MAX_TRN_DATE'].year + 1)]
        self.limit.choices = [i for i in range (1, 13)]

