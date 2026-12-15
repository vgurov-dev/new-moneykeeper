from . import analytics
from .. import db
from flask import render_template, request, make_response, url_for, redirect, json, current_app, flash, send_from_directory
from flask_login import current_user, login_required
import pandas as pd
import numpy as np
from .forms import MonthAndYearAnalyticsForm, ViewForm, ReportParametersForm
from ..utils import CustomCalendar
from datetime import datetime
from .utils import AnalyticTemplateNames, ReportViewUtils
from .reports import BaseReport, ReportParameters, ReportQuery
from .reports.utils import ReportList


@analytics.route('/dashboard/main')
@login_required
def analytics_main():
    form = MonthAndYearAnalyticsForm()
    try:
        m = int(request.cookies.get('dashboard_month', datetime.utcnow().month))
        y = int(request.cookies.get('dashboard_year', datetime.utcnow().year))
        c = CustomCalendar(y, m, 1)
        if c.year < 2015:
            raise AttributeError('Year is too low')
    except:
        m = datetime.utcnow().month
        y = datetime.utcnow().year
    form.month.data = m
    form.year.data = y

    # Определение нужных дат
    last_month_date = c.get_date_by_step(-1)
    last_6m_date = c.get_date_by_step(-6)
    last_year_date = c.get_date_by_step(-12)

    # Считывание данных из БД
    # TODO: желательно считывать данные 1 раз. Поэтому проще переписать все на 1 годовой массив
    dataset = pd.read_sql(current_user.get_raw_trns_by_month(m, y), db.engine, parse_dates=['transaction_date'],
                          index_col=['gg_name', 'purchase_name'])
    dataset_last_month = pd.read_sql(current_user.get_raw_trns_by_month(last_month_date.month, last_month_date.year),
                                     db.engine,
                                     parse_dates=['transaction_date'], index_col=['gg_name', 'purchase_name'])
    dataset_6m = pd.read_sql(current_user.get_raw_trns_by_month(last_6m_date.month, last_6m_date.year),
                             db.engine,
                             parse_dates=['transaction_date'], index_col=['gg_name', 'purchase_name'])
    dataset_last_year = pd.read_sql(current_user.get_raw_trns_by_month(last_year_date.month, last_year_date.year),
                                    db.engine,
                                    parse_dates=['transaction_date'], index_col=['gg_name', 'purchase_name'])
    dataset_grouped_year = pd.read_sql(current_user.grouped_trns_by_months(m, y), db.engine,
                                       index_col=['trn_month', 'trn_year', 'tr_type_name'])

    # Переименование столбцов
    dataset_last_month = dataset_last_month.rename(columns={'value': 'value_last_month'})
    dataset_6m = dataset_6m.rename(columns={'value': 'value_6m_ago'})
    dataset_last_year = dataset_last_year.rename(columns={'value': 'value_last_year'})
    dataset_grouped_year = dataset_grouped_year.rename(columns={'trn_sum': 'value_year_mean'})

    # Группировка и слияние датасетов
    dataset_current_gr = dataset.groupby('tr_type_name')
    dataset_last_month_gr = dataset_last_month.groupby('tr_type_name')
    dataset_6m_gr = dataset_6m.groupby('tr_type_name')
    dataset_last_year_gr = dataset_last_year.groupby('tr_type_name')
    dataset_year_gr = dataset_grouped_year.groupby('tr_type_name')
    dataset_concat = pd.concat([dataset_current_gr.sum(), dataset_last_month_gr.sum(),
                                dataset_6m_gr.sum(), dataset_last_year_gr.sum()], axis=1)
    dataset_concat.loc['Остаток', 'value'] = current_user.balance_for_month(y, m)
    dataset_concat.loc['Остаток', 'value_last_month'] = current_user.balance_for_month(last_month_date.year,
                                                                                       last_month_date.month)
    dataset_concat.loc['Остаток', 'value_6m_ago'] = current_user.balance_for_month(last_6m_date.year,
                                                                                   last_6m_date.month)
    dataset_concat.loc['Остаток', 'value_last_year'] = current_user.balance_for_month(last_year_date.year,
                                                                                      last_year_date.month)
    try:
        dataset_concat = pd.concat([dataset_concat, dataset_year_gr.mean().abs()], axis=1)
    except:
        dataset_concat = pd.concat([dataset_concat, dataset_year_gr.sum().abs()], axis=1)
    dataset_concat = dataset_concat.fillna(0)

    # Расчет показателей
    dataset_concat['diff_last_m'] = dataset_concat['value'] - dataset_concat['value_last_month']
    dataset_concat['diff_6m_ago'] = dataset_concat['value'] - dataset_concat['value_6m_ago']
    dataset_concat['diff_last_y'] = dataset_concat['value'] - dataset_concat['value_last_year']
    dataset_concat['diff_year_mean'] = dataset_concat['value'] - dataset_concat['value_year_mean']

    dataset_concat['perc_last_m'] = dataset_concat['diff_last_m'] / dataset_concat['value_last_month'] * 100
    dataset_concat['perc_6m_ago'] = dataset_concat['diff_6m_ago'] / dataset_concat['value_6m_ago'] * 100
    dataset_concat['perc_last_y'] = dataset_concat['diff_last_y'] / dataset_concat['value_last_year'] * 100
    dataset_concat['perc_year_mean'] = dataset_concat['diff_year_mean'] / dataset_concat['value_year_mean'] * 100

    # Группировка данных для диаграмм
    dataset_for_costs, dataset_for_incomes = [dataset[dataset['tr_type_name'] == 'Расход'],
                                              dataset[dataset['tr_type_name'] == 'Доход']]
    dataset_for_costs_sum, dataset_for_incomes_sum = [dataset_for_costs.groupby('gg_name').sum(),
                                                      dataset_for_incomes.groupby('gg_name').sum()]
    dataset_for_vs = dataset.groupby('tr_type_name').sum()
    ds_dict = {'costs': {'values': list(dataset_for_costs_sum['value'].values),
                         'labels': list(dataset_for_costs_sum.index.values)},
               'incomes': {'values': list(dataset_for_incomes_sum['value'].values),
                           'labels': list(dataset_for_incomes_sum.index.values)},
               'vs': {'values': list(dataset_for_vs['value'].values),
                      'labels': list(dataset_for_vs.index.values)}
                }
    ds_json = json.dumps(ds_dict)

    return render_template('analytics/dashboard_main.html', form=form,
                           ds=ds_json, calendar=c, statistics=dataset_concat)


@analytics.route('/dashboard/detailed_charts')
@login_required
def dashboard_detailed_charts():
    form_m_y = MonthAndYearAnalyticsForm()
    form_view = ViewForm()
    try:
        m = int(request.args.get('month', datetime.utcnow().month))
        y = int(request.args.get('year', datetime.utcnow().year))
        c = CustomCalendar(y, m)
    except:
        m = datetime.utcnow().month
        y = datetime.utcnow().year
        c = CustomCalendar(y, m)
    view = request.args.get('view', '6m')
    chart_incomes = current_user.detailed_chart_tr_type_by_month(m, y, items='tr_types')
    chart_balance = current_user.detailed_chart_tr_type_by_month(m, y, items='balance')

    if view == 'year':
        chart_by_per = current_user.detailed_chart_tr_type_by_year(m, y)
    else:
        chart_by_per = current_user.detailed_chart_tr_type_by_6m(m, y)

    chart_incomes_json = json.dumps(chart_incomes)
    chart_balance_json = json.dumps(chart_balance)
    chart_by_per_json = json.dumps(chart_by_per)

    form_m_y.month.data = m
    form_m_y.year.data = y

    form_view.view.data = view
    form_view.month.data = m
    form_view.year.data = y

    return render_template('/analytics/dashboard_detailed.html',
                           chart_incomes=chart_incomes_json,
                           form_m_y=form_m_y, calendar=c, chart_balance=chart_balance_json,
                           chart_by_per=chart_by_per_json, form_view=form_view)


@analytics.route('/dashboard/summary')
@login_required
def dashboard_summary():
    form_m_y = MonthAndYearAnalyticsForm()
    try:
        m = int(request.args.get('month', datetime.utcnow().month))
        y = int(request.args.get('year', datetime.utcnow().year))
        c = CustomCalendar(y, m)
    except:
        m = datetime.utcnow().month
        y = datetime.utcnow().year
        c = CustomCalendar(y, m)

    form_m_y.month.data = m
    form_m_y.year.data = y

    charts = {'income': current_user.analytics_summary_income_preview(m, y),
              'costs': current_user.analytics_summary_costs_preview(m, y)}
    charts_json = json.dumps(charts)

    top_purchases = {'general': {'income': current_user.analytics_top_purchases_income(m, y),
                                 'costs': current_user.analytics_top_purchases_costs(m, y)},
                     'useless': {'income': current_user.analytics_useless_purchases(m, y, 'income'),
                                 'costs': current_user.analytics_useless_purchases(m, y, 'costs')},
                     'useful': {'income': current_user.analytics_useful_purchases(m, y, 'income'),
                                'costs': current_user.analytics_useful_purchases(m, y, 'costs')}}

    return render_template('/analytics/analytics_review.html', form_m_y=form_m_y,
                           charts_preview=charts_json, top_purchases=top_purchases,
                           calendar=c)


@analytics.route('/dashboard/summary/full')
@login_required
def dashboard_summary_full():
    form_m_y = MonthAndYearAnalyticsForm()
    try:
        m = int(request.args.get('month', datetime.utcnow().month))
        y = int(request.args.get('year', datetime.utcnow().year))
        c = CustomCalendar(y, m)
    except:
        m = datetime.utcnow().month
        y = datetime.utcnow().year
        c = CustomCalendar(y, m)
    mode = request.args.get('mode', 'groups')
    form_m_y.month.data = m
    form_m_y.year.data = y

    review_chart = current_user.detailed_chart_tr_type_by_year(m, y, items='income_cost')

    charts = [{'data': None, 'name': 'Доходы', 'key': 'income',
               'bootstrap_class': 'success'},
              {'data': None, 'name': 'Расходы', 'key': 'costs',
               'bootstrap_class': 'danger'}]
    if mode == 'groups':
        charts[0]['data'] = current_user.analytics_summary_income_full(m, y)
        charts[1]['data'] = current_user.analytics_summary_costs_full(m, y)
    elif mode == 'priors':
        charts[0]['data'] = current_user.analytics_summary_income_full_prior(m, y)
        charts[1]['data'] = current_user.analytics_summary_costs_full_prior(m, y)
    else:
        flash('Такого ракурса для просмотра не существует')

    charts_json = json.dumps(charts)
    review_chart_json = json.dumps(review_chart)

    return render_template('/analytics/analytics_review_full.html',
                           calendar=c, charts_json=charts_json, charts=charts,
                           form_m_y=form_m_y, mode=mode,
                           review_chart_json=review_chart_json)


@analytics.route('/dashboard/reports')
@login_required
def dashboard_reports():
    try:
        m = int(request.args.get('month', datetime.utcnow().month))
        y = int(request.args.get('year', datetime.utcnow().year))
        c = CustomCalendar(y, m)
    except:
        m = datetime.utcnow().month
        y = datetime.utcnow().year
        c = CustomCalendar(y, m)
    report_list = ReportList.get_list()
    return render_template(AnalyticTemplateNames.ANALYTICS_REPORT_LIST_TEMPLATE,
                           calendar=c, report_list=report_list)


@analytics.route('/dashboard/reports/<report_type>')
@login_required
def dashboard_report_type(report_type):
    form = ReportParametersForm()
    try:
        m = int(request.args.get('last_month', datetime.utcnow().month))
        y = int(request.args.get('last_year', datetime.utcnow().year))
        total_only = bool(request.args.get('total_only', 0))
        c = CustomCalendar(y, m)
    except:
        m = datetime.utcnow().month
        y = datetime.utcnow().year
        c = CustomCalendar(y, m)
    lim = int(request.args.get('limit', 6))

    par = ReportParameters(y, m, limit=lim)
    try:
        rep_object = ReportViewUtils.get_report_by_report_type(report_type)
    except NotImplementedError as e:
        flash(str(e))
        return redirect(url_for('analytics.dashboard_reports'))
    rep = rep_object(current_user, par)

    form.last_month.data = m
    form.last_year.data = y
    form.limit.data = lim

    return render_template(AnalyticTemplateNames.ANALYTICS_REPORT_CARD_TEMPLATE,
                           data=rep.get_summary(format='html', classes=['table', 'table-hover']),
                           report_metadata=rep.get_metadata(),
                           form=form)



@analytics.route('/dashboard/reports/<report_type>/excel')
@login_required
def dashboard_report_type_excel(report_type):
    form = ReportParametersForm()
    try:
        m = int(request.args.get('last_month', datetime.utcnow().month))
        y = int(request.args.get('last_year', datetime.utcnow().year))
        c = CustomCalendar(y, m)
    except:
        m = datetime.utcnow().month
        y = datetime.utcnow().year
        c = CustomCalendar(y, m)
    lim = int(request.args.get('limit', 6))
    par = ReportParameters(y, m, limit=lim)
    try:
        rep_object = ReportViewUtils.get_report_by_report_type(report_type)
    except NotImplementedError as e:
        flash(str(e))
        return redirect(url_for('analytics.dashboard_reports'))
    rep = rep_object(current_user, par)

    form.last_month.data = m
    form.last_year.data = y
    form.limit.data = lim

    excel_file_dir, filename = rep.get_summary(format='excel')

    try:
        return send_from_directory(excel_file_dir, filename, as_attachment=True)
    except FileNotFoundError:
        flash('Файл не найден')


@analytics.route('/dashboard/change_date')
@login_required
def dashboard_select_date():
    month = request.args.get('month', datetime.utcnow().month, type=int)
    year = request.args.get('year', datetime.utcnow().year, type=int)
    resp = make_response(redirect(url_for('.analytics_main')))
    resp.set_cookie('dashboard_month', str(month), max_age=30*24*60*60)
    resp.set_cookie('dashboard_year', str(year), max_age=30*24*60*60)
    return resp
