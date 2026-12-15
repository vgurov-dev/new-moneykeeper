from . import main
from flask import render_template, flash, abort, redirect, url_for, request, make_response, current_app, jsonify
from flask_login import current_user, login_required
from .forms import EditProfileForm, EditProfileAdminForm, MonthAndYearTrnForm, TrnAddForm, DateTrnForm
from .. import db
from ..decorators import admin_required
from app.models.users import User, Role, Permission
from app.models.transactions import Transaction
from app.models.transaction_comment import TransactionComment
from ..utils import CustomCalendar
from datetime import datetime, date
from .utils import SettingsViewData, SettingsModuleConfig, EditSettings
from .names import MainMsgClass, MainTemplates
from app.models.purchases import GroupGoods, Purchase


@main.route('/')
def index():
    return render_template('index.html')


@main.route('/view-profile')
@login_required
def profile():
    user = current_user._get_current_object()
    transactions = current_user.get_last_transactions(30)
    comments = TransactionComment.query\
        .join(Transaction)\
        .filter(Transaction.user_id == user.id)\
        .order_by(TransactionComment.created_at.desc())\
        .paginate(page=1, per_page=10)
    return render_template('profile.html', user=user, trx_table=transactions, comments=comments)


@main.route('/user/<username>')
@login_required
def user(username):
    user = User.query.filter_by(username=username).first_or_404()
    transactions = user.get_last_transactions(30)
    comments = TransactionComment.query\
        .join(Transaction)\
        .filter(Transaction.user_id == user.id)\
        .order_by(TransactionComment.created_at.desc())\
        .paginate(page=1, per_page=10)
    return render_template('profile.html', user=user, trx_table=transactions, comments=comments)


@main.route('/edit-profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    form = EditProfileForm()
    if form.validate_on_submit():
        current_user.first_name = form.first_name.data
        current_user.last_name = form.last_name.data
        current_user.about_me = form.about_me.data
        current_user.location = form.location.data
        db.session.add(current_user._get_current_object())
        db.session.commit()
        flash('Изменения сохранены')
    form.first_name.data = current_user.first_name
    form.last_name.data = current_user.last_name
    form.about_me.data = current_user.about_me
    form.location.data = current_user.location
    return render_template('edit_profile.html', form=form, user=current_user._get_current_object())


@main.route('/edit-profile/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_profile_admin(id):
    user = User.query.get_or_404(id)
    form = EditProfileAdminForm(user=user)
    if form.validate_on_submit():
        user.username = form.username.data
        user.email = form.email.data
        user.first_name = form.first_name.data
        user.last_name = form.last_name.data
        user.confirmed = form.confirmed.data
        user.role = Role.query.get(form.role.data)
        user.location = form.location.data
        user.about_me = form.about_me.data
        db.session.add(user)
        db.session.commit()
        flash('Данные пользователя %r изменены' % user.username)
    form.username.data = user.username
    form.email.data = user.email
    form.first_name.data = user.first_name
    form.last_name.data = user.last_name
    form.confirmed.data = user.confirmed
    form.role.data = user.role_id
    form.location.data = user.location
    form.about_me.data = user.about_me
    return render_template('edit_profile.html', form=form, user=user)


@main.route('/my-transactions/', methods=['GET', 'POST'])
@login_required
def trn_maintaining():
    form = MonthAndYearTrnForm()
    if form.validate_on_submit():
        m = form.month.data
        y = form.year.data
    else:
        try:
            m = int(request.cookies.get('user_month', datetime.utcnow().month))
            y = int(request.cookies.get('user_year', datetime.utcnow().year))
        except:
            m = datetime.utcnow().month
            y = datetime.utcnow().year
        for errs in form.errors.values():
            for err in errs:
                flash(err)
    transactions = current_user.sums_per_date(m, y)
    form.month.data = m
    form.year.data = y
    calendar = CustomCalendar(y, m)
    return render_template('transaction.html',
                           form=form,
                           transactions=transactions,
                           calendar=calendar)


@main.route('/my-transactions/by_selected_date/<int:year>/<int:month>/<int:day>', methods=['GET', 'POST'])
@login_required
def trn_maintaining_by_date(year, month, day):
    form = DateTrnForm()
    if form.validate_on_submit():
        d = form.day.data
        m = form.month.data
        y = form.year.data
    else:
        d = day
        m = month
        y = year
    try:
        calendar = CustomCalendar(y, m, d)
    except AttributeError:
        calendar = CustomCalendar(datetime.utcnow().year,
                                  datetime.utcnow().month,
                                  datetime.utcnow().day)
        flash('Нет такой даты. Выбрана текущая дата')
    form.day.data = calendar.day
    form.month.data = calendar.month
    form.year.data = calendar.year
    is_date_similar = (calendar.year == year) and (calendar.month == month) and (calendar.day == day)
    if is_date_similar:
        return render_template('transaction_selected_date.html', form=form, calendar=calendar)
    return redirect(url_for('.trn_maintaining_by_date', year=calendar.year, month=calendar.month, day=calendar.day))


@main.route('/my-transactions/change_date')
@login_required
def trn_maintain_select_date():
    day = request.args.get('day', 1, type=int)
    month = request.args.get('month', datetime.utcnow().month, type=int)
    year = request.args.get('year', datetime.utcnow().year, type=int)
    min_d = current_app.config['MONEYKEEPER_MIN_TRN_DATE']
    max_d = current_app.config['MONEYKEEPER_MAX_TRN_DATE']
    try:
        d = date(year, month, day)
    except:
        return redirect(url_for('main.trn_maintaining'))
    if d < min_d:
        d = min_d
        flash('Достигли минимальной даты')
    elif d > max_d:
        d = max_d
        flash('Достигли максимальной даты')
    resp = make_response(redirect(url_for('.trn_maintaining')))
    resp.set_cookie('user_day', str(d.day), max_age=30*24*60*60)
    resp.set_cookie('user_month', str(d.month), max_age=30*24*60*60)
    resp.set_cookie('user_year', str(d.year), max_age=30*24*60*60)
    return resp


@main.route('/my-transactions/add/<int:group_goods_id>', methods=['GET', 'POST'])
@login_required
def add_transaction(group_goods_id):
    u = current_user._get_current_object()
    gg = GroupGoods.query.filter_by(id=group_goods_id).first_or_404()
    if gg.creator not in [None, u]:
        abort(403)
    form = TrnAddForm(user=u, group_goods=gg)
    if form.validate_on_submit():
        new_trn = Transaction(transaction_date=form.date.data,
                              value=form.value.data,
                              purchase=Purchase.query.get(form.purchase.data),
                              creator=u)
        db.session.add(new_trn)
        db.session.commit()
        flash('Транзакция добавлена')
    p_day = request.args.get('day', datetime.utcnow().day, type=int)
    p_month = request.args.get('month', datetime.utcnow().month, type=int)
    p_year = request.args.get('year', datetime.utcnow().year, type=int)
    try:
        calendar = CustomCalendar(p_year, p_month, p_day)
        form.date.data = calendar.date
    except:
        d = datetime.utcnow()
        form.date.data = d.date()
        calendar = CustomCalendar(d.year, d.month, d.day)
    return render_template('transaction_input.html', form=form, calendar=calendar, group_goods=gg)


@main.route('/my-transactions/delete/<int:transaction_id>')
@login_required
def delete_trn(transaction_id):
    trn = Transaction.query.get_or_404(transaction_id)
    gg_id = trn.purchase.group_goods_id
    if current_user != trn.creator and \
            not current_user.can(Permission.ADMIN):
        abort(403)
    db.session.delete(trn)
    db.session.commit()
    flash('Траназакция успешно удалена')
    if current_user.balance < 0:
        flash('Внимание. На данный момент Ваш баланс меньше 0. '
              'Вы не сможете добавлять расходы, пока не выровняете баланс')
    go_back = request.args.get('go_back', 0, type=int)
    if go_back:
        return redirect(request.referrer)
    return redirect(url_for('.add_transaction', group_goods_id=gg_id))


@main.route('/my-transactions/edit/<int:transaction_id>', methods=['GET', 'POST'])
@login_required
def edit_trn(transaction_id):
    trn = Transaction.query.get_or_404(transaction_id)
    if current_user != trn.creator and \
            not current_user.can(Permission.ADMIN):
        abort(403)
    form = TrnAddForm(user=current_user, purchase=trn.purchase, opr_type='edit', trn=trn)
    if form.validate_on_submit():
        trn.purchase = Purchase.query.get(form.purchase.data)
        trn.value = form.value.data
        trn.transaction_date = form.date.data
        db.session.add(trn)
        db.session.commit()
        flash('Транзакция успешно изменена')
        return redirect(url_for('.add_transaction', group_goods_id=form.group_goods.id))
    form.purchase.data = trn.purchase_id
    form.value.data = trn.value
    form.date.data = trn.transaction_date
    return render_template('transaction_edit.html', form=form)


@main.route('/settings')
@login_required
def settings():
    flash(MainMsgClass.CHOOSE_SETTING_WARNING)
    return render_template(MainTemplates.SETTINGS_BASE_TEMPLATE,
                           settings_base_data=SettingsModuleConfig.PARS)


@main.route('/settings/<string:type_name>', methods=['GET'])
def settings_select(type_name):
    page = request.args.get('page', 1, type=int)
    try:
        page_data = SettingsViewData(type_name=type_name,
                                     page=page)
        return render_template(MainTemplates.SETTINGS_TABLE_TEMPLATE,
                               settings_base_data=SettingsModuleConfig.PARS,
                               page_data=page_data,
                               page_type=page_data.type)
    except Exception as e:
        flash(str(e))
        return redirect(url_for('main.settings'))


@main.route('/settings/<string:type_name>/edit/<int:item_id>', methods=['GET', 'POST'])
@login_required
def settings_edit_card(type_name, item_id):
    #try:
    es = EditSettings(type_name, item_id)
    if es.is_form_processed:
        flash(MainMsgClass.CHANGES_SAVED_INFO)
        aim_url = f'{url_for("main.settings")+"/"+es.type}'
        return redirect(aim_url)
    return render_template(MainTemplates.SETTINGS_CARD_TEMPLATE,
                           es=es,
                           settings_base_data=SettingsModuleConfig.PARS,
                           page_type=es.type)
    #except Exception as e:
    #    flash(str(e))
    #    return redirect(url_for('main.settings'))


@main.route('/settings/<string:type_name>/add', methods=['GET', 'POST'])
@login_required
def settings_add_card(type_name):
    #try:
    es = EditSettings(type_name)
    if es.is_form_processed:
        flash(MainMsgClass.ROW_ADDED_INFO)
        aim_url = f'{url_for("main.settings")+"/"+es.type}'
        return redirect(aim_url)
    return render_template(MainTemplates.SETTINGS_CARD_TEMPLATE,
                           es=es,
                           settings_base_data=SettingsModuleConfig.PARS,
                           page_type=es.type)
    #except Exception as e:
    #    flash(str(e))
    #    return redirect(url_for('main.settings'))


@main.route('/settings/<string:type_name>/delete/<int:item_id>', methods=['GET'])
@login_required
def settings_delete_card(type_name, item_id):
    #try:
    es = EditSettings(type_name, item_id, delete=True)
    if es.is_form_processed:
        flash(MainMsgClass.ROW_DELETE_INFO)
    else:
        flash(MainMsgClass.ROW_DELETE_ERROR)
    aim_url = f'{url_for("main.settings") + "/" + es.type}'
    return redirect(aim_url)
    #except Exception as e:
    #    flash(str(e))
    #    return redirect(url_for('main.settings'))


@main.route('/obligations')
@login_required
def obligaiton_view():
    return 'Smth'


@main.route('/periodical_payments')
@login_required
def periodical_payments():
    return None


@main.route('/my-transactions/batch_update_dates', methods=['POST'])
@login_required
def batch_update_dates():
    if not request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'error': 'Invalid request'}), 400
        
    data = request.get_json()
    transaction_ids = data.get('transaction_ids', [])
    new_date = data.get('new_date')
    
    if not transaction_ids or not new_date:
        return jsonify({'error': 'Missing required data'}), 400

    try:
        # First check if all transactions belong to the current user
        transactions = Transaction.query.filter(Transaction.id.in_(transaction_ids)).all()
        for trn in transactions:
            if trn.user_id != current_user.id and not current_user.can(Permission.ADMIN):
                return jsonify({
                    'error': 'Access denied',
                    'details': f'Transaction {trn.id} does not belong to you'
                }), 403

        # If all checks pass, update the transactions
        updated_count = Transaction.query.filter(
            Transaction.id.in_(transaction_ids),
            Transaction.user_id == current_user.id
        ).update(
            {Transaction.transaction_date: new_date},
            synchronize_session=False
        )
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'updated_count': updated_count
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
