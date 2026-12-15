import calendar
import datetime
import pandas as pd
import numpy as np
from . import db

months = {
    1: 'январь',
    2: 'февраль',
    3: 'март',
    4: 'апрель',
    5: 'май',
    6: 'июнь',
    7: 'июль',
    8: 'август',
    9: 'сентябрь',
    10: 'октябрь',
    11: 'ноябрь',
    12: 'декабрь'
}


class CustomCalendar:
    """Custom calendar class (used in Transactions)"""
    def __init__(self, year, month, day=1):
        self.cal = calendar.Calendar(0)
        self.year = year
        self.month = month
        self.cal_par_prev = 'prev'
        self.cal_par_next = 'next'

        try:
            self.date = datetime.date(self.year, self.month, day)
            self.day = day
        except:
            raise AttributeError('Bad parameters for date (day)')

    def __setattr__(self, key, value):
        try:
            if key == 'month':
                datetime.date(2015, value, 1)
            elif key == 'year':
                datetime.date(value, 1, 1)
        except TypeError and ValueError:
            raise AttributeError('Bad parameters for date')
        self.__dict__[key] = value

    @property
    def days(self):
        return [day for day in calendar.day_abbr]

    @property
    def rus_months(self):
        return [(k, v.capitalize()) for k, v in months.items()]

    @property
    def f_day(self):
        return datetime.date(self.year, self.month, 1)

    @property
    def l_day(self):
        return datetime.date(self.year,
                             self.month,
                             calendar.monthrange(self.year, self.month)[1])

    @property
    def prev_month_last_date(self):
        return self.f_day - datetime.timedelta(days=1)

    @property
    def next_month_first_date(self):
        return self.l_day + datetime.timedelta(days=1)

    @property
    def calendar_weeks(self):
        return self.cal.monthdayscalendar(self.year, self.month)

    @property
    def prev_date(self):
        return self.date - datetime.timedelta(days=1)

    @property
    def next_date(self):
        return self.date + datetime.timedelta(days=1)

    @property
    def ru_month_name(self):
        return months.get(self.month)

    @staticmethod
    def get_rus_month(month_code):
        return months.get(month_code)

    def get_date_by_step(self, step:int) -> datetime.date:
        m = self.date.month
        y = self.date.year
        if step > 0:
            for s in range(1, step + 1):
                my_turple = calendar._nextmonth(y, m)
                m = my_turple[1]
                y = my_turple[0]
            d = calendar._monthlen(y, m)
            return datetime.date(y, m, d)
        if step < 0:
            for s in range(1, abs(step) + 1):
                my_turple = calendar._prevmonth(y, m)
                m = my_turple[1]
                y = my_turple[0]
            return datetime.date(y, m, 1)
        return self.date

    def __change_date(self, new_month, new_year):
        self.cal_month, self.cal_year = [new_month, new_year]
        return self.cal_month, self.cal_year


def pos(val: float):
    """Postive num"""
    return abs(val)


def neg(val: float):
    """Negative num"""
    return abs(val) * -1


class DetailedChart:
    def __init__(self, user, month, year, view='year', level='tr_type'):
        try:
            self.__view = view
            self.__level = level
            self.__limit = 0

            if self.__view == 'year':
                self.__limit = 12
            elif self.__view == '6m':
                self.__limit = 6

            if self.__limit == 0:
                self.__view = 'month'

            q = user.raw_trns_by_months(month, year, limit=self.__limit)
        except:
            raise TypeError('Ошибка в передаче параметров')

        self.__month = month
        self.__year = year
        self.username = user.username
        self.__data = pd.read_sql(q, db.engine,
                                  parse_dates=['trn_date'])

        c = CustomCalendar(self.__year, self.__month)
        self.__fdate = c.get_date_by_step(-self.__limit)
        self.__ldate = c.l_day

        self.__get_balance = user.balance_for_month

    def __repr__(self):
        return '<DetailedChart %r>' % self.username

    @property
    def income_data(self):
        return self.__data[self.__data['tr_type_name'] == 'Доход']

    @property
    def costs_data(self):
        return self.__data[self.__data['tr_type_name'] == 'Расход']

    @property
    def sum_df(self):
        grouped_data = None
        if self.__level == 'tr_type':
            grouped_data = self.__grouped_df_by_tr_type
        elif self.__level == 'gg_name':
            grouped_data = self.__grouped_df_by_gg
        try:
            index = None
            if self.__limit >= 1:
                index = pd.period_range(self.__fdate, self.__ldate, freq='M')
            elif self.__limit == 0:
                index = pd.date_range(self.__fdate, self.__ldate, freq='D')

            summed_data = pd.concat([grouped_data['income'].sum(),
                                     grouped_data['costs'].sum().abs()],
                                    axis=1)
            if self.__limit >= 1:
                summed_data = summed_data.to_period()
            summed_data = summed_data.reindex(index).fillna(0)

            summed_data.columns = ['income', 'costs']

            summed_data['balance'] = 0
            f_date = summed_data.iloc[0].name
            c = CustomCalendar(f_date.year, f_date.month)
            prev_month_l_date = c.prev_month_last_date
            summed_data['balance'] = self.__get_balance(prev_month_l_date.year, prev_month_l_date.month)
            summed_data['balance'] = summed_data['balance'] + summed_data['income'].cumsum() \
                                     - summed_data['costs'].cumsum()
        except:
            summed_data = None
        return summed_data

    def convert_to_chartjs(self, items='tr_types'):
        chart = dict()
        if self.__limit >= 1:
            chart['labels'] = [str(d) for d in list(self.sum_df.index.values)]
        elif self.__limit == 0:
            chart['labels'] = [str(d)[0:10] for d in list(self.sum_df.index.values)]
        if items == 'tr_types':
            chart['datasets'] = [{'label': 'Доходы',
                                  'data': [float(v) for v in list(self.sum_df['income'].values)],
                                  'borderColor': 'green',
                                  'backgroundColor': '#28a745'},
                                 {'label': 'Расходы',
                                  'data': [float(v) for v in list(self.sum_df['costs'].values)],
                                  'borderColor': 'red',
                                  'backgroundColor': '#ffc2b3'}]
        elif items == 'balance':
            balance_dict = {'label': 'Баланс',
                            'data': [float(v) for v in list(self.sum_df['balance'].values)],
                            'borderColor': 'blue',
                            'backgroundColor': '#36a2eb'}
            chart['datasets'] = [balance_dict]

        if items == 'mixed':
            chart['datasets'] = [{'label': 'Доходы',
                                  'data': [float(v) for v in list(self.sum_df['income'].values)],
                                  'borderColor':'green',
                                  'backgroundColor': '#46d267',
                                  'order': 1},
                                 {'label': 'Расходы',
                                  'data': [float(v) for v in list(self.sum_df['costs'].values)],
                                  'borderColor': 'red',
                                  'backgroundColor': '#ff8080',
                                  'order': 1},
                                 {'label': 'Баланс',
                                  'data': [float(v) for v in list(self.sum_df['balance'].values)],
                                  'backgroundColor': '#36a2eb',
                                  'borderColor': '#36a2eb',
                                  'type': 'line',
                                  'order': 0}]
        if items == 'income_cost':
            chart['datasets'] = [{'label': 'Доходы',
                                  'data': [float(v) for v in list(self.sum_df['income'].values)],
                                  'borderColor':'green',
                                  'backgroundColor': '#99ffcc'},
                                 {'label': 'Расходы',
                                  'data': [float(v) for v in list(self.sum_df['costs'].values)],
                                  'borderColor': 'red',
                                  'backgroundColor': '#ffc2b3'}]
        return chart

    @property
    def __grouped_df_by_tr_type(self):
        grouped_data_income = None
        grouped_data_costs = None

        if self.__limit >= 1:
            grouped_data_income = self.__group_data_for_year(self.income_data)
            grouped_data_costs = self.__group_data_for_year(self.costs_data)

        elif self.__limit == 0:
            grouped_data_income = self.__group_data_for_month(self.income_data)
            grouped_data_costs = self.__group_data_for_month(self.costs_data)

        return {
            'income': grouped_data_income,
            'costs': grouped_data_costs
        }

    @property
    def __grouped_df_by_gg(self):
        grouped_data = None
        if self.__view == 'year':
            grouped_data = self.__group_data_for_year_by_gg()
        elif self.__view == 'month':
            grouped_data = self.__group_data_for_month_by_gg()
        return grouped_data

    @staticmethod
    def __group_data_for_month_by_gg(data):
        try:
            return data.groupby(['trn_date', 'tr_type_name', 'gg_name'])
        except:
            return None

    @staticmethod
    def __group_data_for_month(data):
        try:
            return data.resample('D', on='trn_date')['trn_value']
        except:
            return None

    @staticmethod
    def __group_data_for_year_by_gg(data):
        try:
            return data.groupby(['trn_year', 'trn_month', 'tr_type_name', 'gg_name'])
        except:
            return None

    @staticmethod
    def __group_data_for_year(data):
        try:
            return data.resample('M', on='trn_date')['trn_value']
        except:
            return None


class AnalyticsReviewIncomeCosts:
    def __init__(self, user, month, year, view, level, mode='groups'):
        self.__view = view
        self.__level = level
        self.__month = month
        self.__year = year
        self.__mode = mode

        self.__limit = 1

        if self.__level == 'preview':
            self.__limit = 5
        elif self.__level == 'deep':
            self.__limit = 11
        elif self.__level == 'preview_for_deep':
            self.__limit = 11

        try:
            q = self.__get_query_by_trtype_mode(u=user)
            self.__data = pd.read_sql(q, db.engine, parse_dates=['trn_date'], index_col=['trn_date'])
        except:
            raise AttributeError('Ошибка при передаче параметров')

        try:
            self.__data = self.__data.to_period(freq='M')
        except:
            raise TypeError('Невозможно преобразовать дату в период')

        self.username = user.username

        c = CustomCalendar(self.__year, self.__month)
        self.__fdate = c.get_date_by_step(-self.__limit)
        self.__ldate = c.l_day

        self.__period_range = pd.period_range(self.__fdate, self.__ldate, freq='M')

    def __repr__(self):
        return '<AnalyticsReview  %r>' % self.username

    @property
    def test_data(self):
        return self.__data

    @property
    def pivot_t(self):
        index = self.__get_index_for_pivot_t()
        columns = 'trn_date'

        try:
            piv = self.__data.pivot_table(index=index,
                                          columns=columns,
                                          aggfunc='sum')['trn_value']
            piv = piv._reindex_columns(self.__period_range, method=None, level=None, copy=None)

            return piv.fillna(0).abs()
        except:
            return None

    @property
    def t_aggr(self):
        index = self.__get_index_by_mode_for_aggr_t()

        if index is not None:
            gr_data = self.__data.groupby(index)
            aggr_data = pd.concat([gr_data['trn_value'].sum(),
                                   gr_data['trn_value'].mean()], axis=1)
            aggr_data.columns = ['sum', 'mean']
            return aggr_data
        else:
            return None

    def __get_query_by_trtype_mode(self, u):
        q = None
        if self.__view == 'income' and self.__mode == 'groups':
            q = u.raw_incomes_by_months(self.__month, self.__year, self.__limit)
        elif self.__view == 'costs' and self.__mode == 'groups':
            q = u.raw_costs_by_months(self.__month, self.__year, self.__limit)
        elif self.__view == 'income' and self.__mode == 'priors':
            q = u.raw_incomes_by_months_priors(self.__month, self.__year, self.__limit)
        elif self.__view == 'costs' and self.__mode == 'priors':
            q = u.raw_costs_by_months_priors(self.__month, self.__year, self.__limit)

        return q

    def __get_index_by_mode_for_aggr_t(self):
        index = None
        if self.__level == 'preview':
            if self.__mode == 'groups':
                index = 'gg_name'
            elif self.__mode == 'priors':
                index = 'trn_prior_name'

        elif self.__level == 'preview_for_deep':
            if self.__mode == 'groups':
                index = 'gg_name'
            elif self.__mode == 'priors':
                index = 'trn_prior_name'

        elif self.__level == 'deep':
            if self.__mode == 'groups':
                index = 'gg_name'
            elif self.__mode == 'priors':
                index = 'trn_prior_name'
        return index

    def __get_index_for_pivot_t(self):
        if self.__level in ['preview', 'preview_for_deep']:
            if self.__mode == 'groups':
                index = 'gg_name'
            elif self.__mode == 'priors':
                index = 'trn_prior_name'

        elif self.__level == 'deep':
            if self.__mode == 'groups':
                index = ['gg_name', 'trn_purchase_name']
            elif self.__mode == 'priors':
                index = ['trn_prior_name', 'trn_purchase_name']

        else:
            if self.__mode == 'groups':
                index = 'gg_name'
            elif self.__mode == 'priors':
                index = 'trn_prior_name'
        return index

    def to_chart_js(self):
        charts = None
        if self.__level == 'deep':
            charts = self.__get_deep_chart()
        elif self.__level == 'preview':
            charts = self.__get_preview_chart()
        elif self.__level == 'preview_for_deep':
            charts = {'name': 'Oбщее',
                      'gg_data': self.__get_preview_chart(),
                      'chart_id': 'general' + self.__view + 'Chart'}
        return charts

    def __get_deep_chart(self) -> list:
        chart = [{'name': gg_name,
                  'gg_data': {'labels': [str(label) for label in self.pivot_t.columns.tolist()],
                              'datasets': [{'label': dataset_label,
                                            'data': self.pivot_t.loc[gg_name].loc[dataset_label].values.tolist()}
                                           for dataset_label in self.pivot_t.loc[gg_name].index.tolist()]},
                  'sum': round(self.t_aggr.loc[gg_name]['sum'], 2),
                  'mean': round(self.t_aggr.loc[gg_name]['mean'], 2),
                  'chart_id': 'chart' + self.__view + str(num)
                  } for num, gg_name in enumerate(self.pivot_t.index.levels[0].tolist())]
        return chart

    def __get_preview_chart(self) -> dict:
        chart = {'datasets': [{'label': dataset_label,
                               'data': list(self.pivot_t.loc[dataset_label].values)}
                              for dataset_label in list(self.pivot_t.index.values)],
                 'labels': [str(label) for label in list(self.pivot_t.columns.values)]}
        return chart
