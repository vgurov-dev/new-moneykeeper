from app import db, login_manager
from sqlalchemy import func, extract, or_, desc, select
from datetime import datetime, timedelta
from flask_login import UserMixin, AnonymousUserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import TimedJSONWebSignatureSerializer as Serializer
from flask import current_app, request
import hashlib
from app.utils import CustomCalendar, DetailedChart, AnalyticsReviewIncomeCosts
from app.models.transactions import Transaction, TransactionType
from app.models.purchases import GroupGoods, Purchase, Priority


class Role(db.Model):
    __tablename__ = 'roles'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True)
    default = db.Column(db.Boolean, index=True, default=False)
    permissions = db.Column(db.Integer)
    users = db.relationship('User', backref='role', lazy='dynamic')

    def __init__(self, **kwargs):
        super(Role, self).__init__(**kwargs)
        if self.permissions is None:
            self.permissions = 0

    def __repr__(self):
        return '<Role %r>' % self.name

    def add_permission(self, perm):
        if not self.has_permission(perm):
            self.permissions += perm

    def remove_permission(self, perm):
        if self.has_permission(perm):
            self.permissions -= perm

    def reset_permissions(self):
        self.permissions = 0

    def has_permission(self, perm):
        return self.permissions & perm == perm

    @staticmethod
    def insert_roles():
        roles = {
            'User': [Permission.ACCOUNTING],
            'Administrator': [Permission.ACCOUNTING, Permission.ADMIN]
        }
        default_role = 'User'
        for r in roles:
            role = Role.query.filter_by(name=r).first()
            if role is None:
                role = Role(name=r)
            role.reset_permissions()
            for perm in roles[r]:
                role.add_permission(perm)
            role.default = (role.name == default_role)
            db.session.add(role)
        db.session.commit()


class Permission:
    ACCOUNTING = 1
    ADMIN = 2


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, index=True)
    email = db.Column(db.String(64), unique=True, index=True)
    password_hash = db.Column(db.String(128))
    role_id = db.Column(db.Integer, db.ForeignKey('roles.id'))
    confirmed = db.Column(db.Boolean, default=False)
    first_name = db.Column(db.String(40))
    last_name = db.Column(db.String(40))
    avatar_hash = db.Column(db.String(32))
    about_me = db.Column(db.Text())
    location = db.Column(db.String(128))
    member_since = db.Column(db.DateTime(), default=datetime.utcnow)
    last_seen = db.Column(db.DateTime(), default=datetime.utcnow)
    transactions = db.relationship('Transaction', backref='creator', lazy='dynamic')
    group_goods = db.relationship('GroupGoods', backref='creator', lazy='dynamic')
    purchases = db.relationship('Purchase', backref='creator', lazy='dynamic')
    accounts = db.relationship('Account', backref='creator', lazy='dynamic')
    loans = db.relationship('Loan', backref='creator', lazy='dynamic')

    def __init__(self, **kwargs):
        super(User, self).__init__(**kwargs)
        if self.role is None:
            if self.email == current_app.config['MONEYKEEPER_ADMIN']:
                self.role = Role.query.filter_by(name='Administrator').first()
            if self.role is None:
                self.role = Role.query.filter_by(default=True).first()
        if self.email is not None and self.avatar_hash is None:
            self.avatar_hash = self.gravatar_hash()

    @property
    def password(self):
        raise AttributeError('password is not readable attribute')

    @password.setter
    def password(self, password):
        self.password_hash = generate_password_hash(password)

    def verify_password(self, password):
        return check_password_hash(self.password_hash, password)

    def generate_confirmation_token(self, expiration=3600):
        s = Serializer(current_app.config['SECRET_KEY'], expiration)
        return s.dumps({'confirm': self.id}).decode('utf-8')

    def generate_reset_token(self, expiration=3600):
        s = Serializer(current_app.config['SECRET_KEY'], expiration)
        return s.dumps({'reset': self.id}).decode('utf-8')

    def generate_auth_token(self, expiration):
        s = Serializer(current_app.config['SECRET_KEY'], expires_in=expiration)
        return s.dumps({'id': self.id}).decode('utf-8')

    @staticmethod
    def verify_auth_token(token):
        s = Serializer(current_app.config['SECRET_KEY'])
        try:
            data = s.loads(token)
        except:
            return None
        return User.query.get(data['id'])

    @staticmethod
    def reset_password(token, new_password):
        s = Serializer(current_app.config['SECRET_KEY'])
        try:
            data = s.loads(token.encode('utf-8'))
        except:
            return False
        user = User.query.get(data.get('reset'))
        if user is None:
            return False
        user.password = new_password
        db.session.add(user)
        return True

    def confirm(self, token):
        s = Serializer(current_app.config['SECRET_KEY'])
        try:
            data = s.loads(token)
        except:
            return False
        if data.get('confirm') != self.id:
            return False
        self.confirmed = True
        db.session.add(self)
        return True

    def generate_email_change_token(self, new_email, expiration=3600):
        s = Serializer(current_app.config['SECRET_KEY'], expiration)
        return s.dumps({'change_email': self.id, 'new_email': new_email}).decode('utf-8')

    def change_email(self, token):
        s = Serializer(current_app.config['SECRET_KEY'])
        try:
            data = s.loads(token.encode('utf-8'))
        except:
            return False
        if data.get('change_email') != self.id:
            return False
        new_email = data.get('new_email')
        if new_email is None:
            return False
        if self.query.filter_by(email=new_email).first() is not None:
            return False
        self.email = new_email
        self.avatar_hash = self.gravatar_hash()
        db.session.add(self)
        return True

    def can(self, perm):
        return self.role is not None and self.role.has_permission(perm)

    def is_administrator(self):
        return self.can(Permission.ADMIN)

    def ping(self):
        self.last_seen = datetime.utcnow()
        db.session.add(self)
        db.session.commit()

    def gravatar_hash(self):
        return hashlib.md5(self.email.lower().encode('utf-8')).hexdigest()

    def gravatar(self, size=100, default='identicon', rating='g'):
        if request.is_secure:
            url = 'https://secure.gravatar.com/avatar'
        else:
            url = 'httP://www.gravatar.com/avatar'
        hash = self.avatar_hash or self.gravatar_hash()
        return '{url}/{hash}?s={size}&d={default}&r={rating}'.format(
            url=url, hash=hash, size=size, default=default, rating=rating)

    @property
    def balance(self):
        q = db.session.query(
            func.sum(Transaction.value)).\
            filter(Transaction.user_id == self.id, Transaction.account_id.is_(None)).\
            scalar()
        try:
            return float(q)
        except:
            return 0

    def balance_for_month(self, year, month):
        try:
            d = CustomCalendar(year, month)
            q = db.session.query(
                func.sum(Transaction.value)).\
                filter(Transaction.user_id == self.id,
                       Transaction.transaction_date <= d.l_day).\
                scalar()

            return float(q)
        except:
            return 0

    def incomes_per_day_in_month(self, month, year):
        try:
            d = CustomCalendar(year, month)
        except AttributeError:
            return None

        q = db.session.query(Transaction.transaction_date,
                             func.sum(Transaction.value).label('value')).\
            filter(Transaction.user_id == self.id,
                   Transaction.value > 0,
                   Transaction.transaction_date >= d.f_day,
                   Transaction.transaction_date <= d.l_day).\
            group_by(Transaction.transaction_date).\
            order_by(Transaction.transaction_date).all()
        return q

    def costs_per_day_in_month(self, month, year):
        try:
            d = CustomCalendar(year, month)
        except AttributeError:
            return None

        q = db.session.query(Transaction.transaction_date,
                             func.sum(Transaction.value).label('value')).\
            filter(Transaction.user_id == self.id,
                   Transaction.value < 0,
                   Transaction.transaction_date >= d.f_day,
                   Transaction.transaction_date <= d.l_day).\
            group_by(Transaction.transaction_date).\
            order_by(Transaction.transaction_date).all()
        return q

    def sums_per_date(self, month, year):
        incomes = self.incomes_per_day_in_month(month, year)
        costs = self.costs_per_day_in_month(month, year)
        custom_cal = CustomCalendar(year, month)
        return [{'day': d,
                 'income': [i[1] for i in incomes if i[0].day == d],
                 'cost': [c[1] for c in costs if c[0].day == d]}
                for w in custom_cal.calendar_weeks for d in w]

    def incomes_for_month(self, month, year):
        try:
            d = CustomCalendar(year, month)
        except:
            return None

        q = db.session.query(extract('month', Transaction.transaction_date),
                             extract('year', Transaction.transaction_date),
                             func.sum(Transaction.value).label('value'))\
            .filter(Transaction.user_id == self.id,
                    Transaction.value > 0,
                    Transaction.transaction_date >= d.f_day,
                    Transaction.transaction_date <= d.l_day)\
            .group_by(extract('month', Transaction.transaction_date),
                      extract('year', Transaction.transaction_date)) \
            .order_by(extract('month', Transaction.transaction_date),
                      extract('year', Transaction.transaction_date))\
            .first()
        try:
            return q.value
        except AttributeError:
            return 0

    def costs_for_month(self, month, year):
        d = CustomCalendar(year, month)
        q = db.session.query(extract('month', Transaction.transaction_date),
                             extract('year', Transaction.transaction_date),
                             func.sum(Transaction.value).label('value')) \
            .filter(Transaction.user_id == self.id,
                    Transaction.value < 0,
                    Transaction.transaction_date >= d.f_day,
                    Transaction.transaction_date <= d.l_day) \
            .group_by(extract('month', Transaction.transaction_date),
                      extract('year', Transaction.transaction_date)) \
            .order_by(extract('month', Transaction.transaction_date),
                      extract('year', Transaction.transaction_date)) \
            .first()
        try:
            return q.value
        except AttributeError:
            return 0

    def is_successful_period(self, month, year):
        return abs(self.incomes_for_month(month, year)) > abs(self.costs_for_month(month, year))

    def incomes_group_goods(self):
        q = GroupGoods.query.filter(or_(GroupGoods.creator == self, GroupGoods.author_id.is_(None)),
                                    GroupGoods.transaction_type_id == 1)\
            .order_by(GroupGoods.name).all()
        return q

    def costs_group_goods(self):
        q = GroupGoods.query.filter(or_(GroupGoods.creator == self, GroupGoods.author_id.is_(None)),
                                    GroupGoods.transaction_type_id == 2)\
            .order_by(GroupGoods.name).all()
        return q

    def today_transactions(self, group_goods):
        today_trns = Transaction.query.filter(Transaction.loading_date > datetime.utcnow().date(),
                                              Transaction.creator == self,
                                              GroupGoods.id == group_goods.id)\
            .join(Purchase)\
            .join(GroupGoods)\
            .order_by(desc(Transaction.loading_date))\
            .all()
        return today_trns

    def get_last_transactions(self, limit=100):
        last_trns = Transaction.query.filter(Transaction.creator == self)\
            .join(Purchase)\
            .join(GroupGoods)\
            .order_by(desc(Transaction.loading_date)) \
            .limit(limit) \
            .all()
        return last_trns

    def group_goods_sums(self, date):
        gg_sums = db.session.query(GroupGoods.id, GroupGoods.name, func.sum(Transaction.value).label('sum_val'))\
            .select_from(GroupGoods)\
            .filter(Transaction.creator == self,
                    Transaction.transaction_date == date)\
            .join(TransactionType).join(Purchase).join(Transaction)\
            .group_by(GroupGoods.id, GroupGoods.name)\
            .order_by(TransactionType.id, desc(func.abs(func.sum(Transaction.value))))\
            .all()
        return gg_sums

    def purchases_sums(self, date, group_goods_id):
        trns_q = db.session.query(Purchase.id, Purchase.name, func.sum(Transaction.value).label('sum_val'))\
            .filter(Transaction.transaction_date == date,
                    Purchase.group_goods_id == group_goods_id,
                    Transaction.creator == self)\
            .join(Transaction)\
            .group_by(Purchase.id, Purchase.name)\
            .order_by(desc(func.abs(func.sum(Transaction.value)))).all()

        return trns_q

    def transactions_by_purchase(self, date, purchase_id):
        trns = Transaction.query.filter(Transaction.purchase_id == purchase_id,
                                        Transaction.creator == self,
                                        Transaction.transaction_date == date)\
            .order_by(Transaction.value)\
            .all()
        return trns

    def incomes_for_day(self, date):
        try:
            incomes_sum = db.session.query(func.sum(Transaction.value).label('sum_val'))\
                .filter(Transaction.creator == self,
                        Transaction.transaction_date == date,
                        Transaction.value > 0)\
                .first()
            if incomes_sum.sum_val is None:
                return 0
            return incomes_sum.sum_val
        except AttributeError:
            return 0

    def costs_for_day(self, date):
        try:
            costs_sum = db.session.query(func.sum(Transaction.value).label('sum_val')) \
                .filter(Transaction.creator == self,
                        Transaction.transaction_date == date,
                        Transaction.value < 0)\
                .first()
            if costs_sum.sum_val is None:
                return 0
            return costs_sum.sum_val
        except AttributeError:
            return 0

    def is_successful_day(self, date):
        return abs(self.incomes_for_day(date)) > abs(self.costs_for_day(date))

    def get_raw_trns_by_month(self, month, year, limit=12):
        try:
            d = CustomCalendar(year, month)
            d_start = d.f_day
            d_end = d.l_day
        except:
            return None

        # returns executable query
        trns = select(TransactionType.name.label('tr_type_name'),
                      GroupGoods.name.label('gg_name'),
                      Purchase.name.label('purchase_name'),
                      Transaction.transaction_date,
                      func.abs(Transaction.value).label('value'))\
            .select_from(Transaction)\
            .filter(Transaction.transaction_date >= d_start,
                    Transaction.transaction_date <= d_end,
                    Transaction.user_id == self.id)\
            .join(Purchase).join(GroupGoods).join(TransactionType)\
            .order_by(Transaction.transaction_date)
        return trns

    def grouped_trns_by_months(self, lmonth, lyear, limit=12):
        c = CustomCalendar(lyear, lmonth)
        fdate = c.get_date_by_step(-limit)
        ldate = c.l_day
        trns = select(extract('month', Transaction.transaction_date).label('trn_month'),
                      extract('year', Transaction.transaction_date).label('trn_year'),
                      TransactionType.name.label('tr_type_name'),
                      func.sum(Transaction.value).label('trn_sum'))\
            .select_from(Transaction).filter(Transaction.transaction_date >= fdate,
                                             Transaction.transaction_date <= ldate,
                                             Transaction.user_id == self.id)\
            .join(Purchase).join(GroupGoods).join(TransactionType)\
            .group_by(extract('month', Transaction.transaction_date),
                      extract('year', Transaction.transaction_date),
                      TransactionType.name)\
            .order_by(extract('month', Transaction.transaction_date),
                      extract('year', Transaction.transaction_date),
                      TransactionType.name)
        return trns

    def raw_trns_by_months(self, lmonth, lyear, limit=12):
        c = CustomCalendar(lyear, lmonth)
        fdate = c.get_date_by_step(-limit)
        ldate = c.l_day

        trns = select(Transaction.transaction_date.label('trn_date'),
                      extract('month', Transaction.transaction_date).label('trn_month'),
                      extract('year', Transaction.transaction_date).label('trn_year'),
                      TransactionType.name.label('tr_type_name'),
                      GroupGoods.name.label('gg_name'),
                      Purchase.name.label('trn_purchase_name'),
                      Transaction.value.label('trn_value'))\
            .select_from(Transaction).filter(Transaction.transaction_date >= fdate,
                                             Transaction.transaction_date <= ldate,
                                             Transaction.user_id == self.id)\
            .join(Purchase).join(GroupGoods).join(TransactionType)\
            .order_by(Transaction.transaction_date,
                      TransactionType.name,
                      Purchase.name)
        return trns

    def raw_incomes_by_months(self, lmonth, lyear, limit=12):
        c = CustomCalendar(lyear, lmonth)
        fdate = c.get_date_by_step(-limit)
        ldate = c.l_day

        trns = select(Transaction.transaction_date.label('trn_date'),
                      GroupGoods.name.label('gg_name'),
                      Purchase.name.label('trn_purchase_name'),
                      Transaction.value.label('trn_value'))\
            .select_from(Transaction).filter(Transaction.transaction_date >= fdate,
                                             Transaction.transaction_date <= ldate,
                                             Transaction.user_id == self.id,
                                             TransactionType.name == 'Доход')\
            .join(Purchase).join(GroupGoods).join(TransactionType)\
            .order_by(Transaction.transaction_date,
                      TransactionType.name,
                      Purchase.name)
        return trns

    def raw_costs_by_months(self, lmonth, lyear, limit=12):
        c = CustomCalendar(lyear, lmonth)
        fdate = c.get_date_by_step(-limit)
        ldate = c.l_day

        trns = select(Transaction.transaction_date.label('trn_date'),
                      GroupGoods.name.label('gg_name'),
                      Purchase.name.label('trn_purchase_name'),
                      Transaction.value.label('trn_value'))\
            .select_from(Transaction).filter(Transaction.transaction_date >= fdate,
                                             Transaction.transaction_date <= ldate,
                                             Transaction.user_id == self.id,
                                             TransactionType.name == 'Расход')\
            .join(Purchase).join(GroupGoods).join(TransactionType)\
            .order_by(Transaction.transaction_date,
                      TransactionType.name,
                      Purchase.name)
        return trns

    def raw_incomes_by_months_priors(self, lmonth, lyear, limit=12):
        c = CustomCalendar(lyear, lmonth)
        fdate = c.get_date_by_step(-limit)
        ldate = c.l_day

        trns = select(Transaction.transaction_date.label('trn_date'),
                      GroupGoods.name.label('gg_name'),
                      Purchase.name.label('trn_purchase_name'),
                      Transaction.value.label('trn_value'),
                      Priority.score.label('trn_prior_score'),
                      Priority.name.label('trn_prior_name'))\
            .select_from(Transaction).filter(Transaction.transaction_date >= fdate,
                                             Transaction.transaction_date <= ldate,
                                             Transaction.user_id == self.id,
                                             TransactionType.name == 'Доход')\
            .join(Purchase).join(GroupGoods).join(TransactionType).join(Priority)\
            .order_by(extract('month', Transaction.transaction_date),
                      extract('year', Transaction.transaction_date),
                      desc(Priority.score),
                      desc(Transaction.value))

        return trns

    def raw_costs_by_months_priors(self, lmonth, lyear, limit=12):
        c = CustomCalendar(lyear, lmonth)
        fdate = c.get_date_by_step(-limit)
        ldate = c.l_day

        trns = select(Transaction.transaction_date.label('trn_date'),
                      GroupGoods.name.label('gg_name'),
                      Purchase.name.label('trn_purchase_name'),
                      Transaction.value.label('trn_value'),
                      Priority.score.label('trn_prior_score'),
                      Priority.name.label('trn_prior_name'))\
            .select_from(Transaction).filter(Transaction.transaction_date >= fdate,
                                             Transaction.transaction_date <= ldate,
                                             Transaction.user_id == self.id,
                                             TransactionType.name == 'Расход')\
            .join(Purchase).join(GroupGoods).join(TransactionType).join(Priority)\
            .order_by(extract('month', Transaction.transaction_date),
                      extract('year', Transaction.transaction_date),
                      desc(Priority.score),
                      desc(func.abs(Transaction.value)))

        return trns

    def detailed_chart_tr_type_by_month(self, month, year, items='tr_types'):
        d = DetailedChart(self, month, year, view='month', level='tr_type')
        return d.convert_to_chartjs(items=items)

    def detailed_chart_tr_type_by_year(self, month, year, items='mixed'):
        d = DetailedChart(self, month, year, view='year', level='tr_type')
        return d.convert_to_chartjs(items=items)

    def detailed_chart_tr_type_by_6m(self, month, year, items='mixed'):
        d = DetailedChart(self, month, year, view='6m', level='tr_type')
        return d.convert_to_chartjs(items=items)

    def analytics_summary_income_preview(self, month, year):
        view = 'income'
        level = 'preview'
        try:
            analytics_review = AnalyticsReviewIncomeCosts(self, month, year, view, level)
            return analytics_review.to_chart_js()
        except:
            return dict()

    def analytics_summary_costs_preview(self, month, year):
        view = 'costs'
        level = 'preview'
        try:
            analytics_review = AnalyticsReviewIncomeCosts(self, month, year, view, level)
            return analytics_review.to_chart_js()
        except:
            return dict()

    def analytics_summary_income_full(self, month, year):
        view = 'income'
        level = 'deep'
        try:
            analytics_review = AnalyticsReviewIncomeCosts(self, month, year, view, level)
            chart = analytics_review.to_chart_js()
            analytics_review_preview = AnalyticsReviewIncomeCosts(self, month, year, view, level='preview_for_deep')
            chart.insert(0, analytics_review_preview.to_chart_js())
            return chart
        except:
            return list()

    def analytics_summary_costs_full(self, month, year):
        view = 'costs'
        level = 'deep'
        try:
            analytics_review = AnalyticsReviewIncomeCosts(self, month, year, view, level)
            chart = analytics_review.to_chart_js()
            analytics_review_preview = AnalyticsReviewIncomeCosts(self, month, year, view, level='preview_for_deep')
            chart.insert(0, analytics_review_preview.to_chart_js())
            return chart
        except:
            return list()

    def analytics_summary_income_full_prior(self, month, year):
        mode = 'priors'
        level = 'deep'
        view = 'income'
        try:
            analytics_review = AnalyticsReviewIncomeCosts(self, view=view,
                                                          month=month, year=year, mode=mode, level=level)
            chart = analytics_review.to_chart_js()
            analytics_review_preview = AnalyticsReviewIncomeCosts(self, month=month, year=year, mode=mode, view=view,
                                                                  level='preview_for_deep')
            chart.insert(0, analytics_review_preview.to_chart_js())
            return chart
        except:
            return list()

    def analytics_summary_costs_full_prior(self, month, year):
        mode = 'priors'
        level = 'deep'
        view = 'costs'
        try:
            analytics_review = AnalyticsReviewIncomeCosts(self, view=view,
                                                          month = month, year=year, mode=mode, level=level)
            chart = analytics_review.to_chart_js()
            analytics_review_preview = AnalyticsReviewIncomeCosts(self, month=month, year=year, mode=mode,
                                                                  level='preview_for_deep', view=view)
            chart.insert(0, analytics_review_preview.to_chart_js())
            return chart
        except:
            return list()

    def analytics_top_purchases_income(self, month, year, limit=10):
        try:
            d = CustomCalendar(year, month)
            d_start = d.f_day
            d_end = d.l_day
        except:
            return None

        top_purchases = Transaction.query.filter(Transaction.creator == self,
                                                 Transaction.value > 0,
                                                 Transaction.transaction_date >= d_start,
                                                 Transaction.transaction_date <= d_end) \
            .order_by(desc(Transaction.value)) \
            .limit(limit)
        return top_purchases.all()

    def analytics_top_purchases_costs(self, month, year, limit=10):
        try:
            d = CustomCalendar(year, month)
            d_start = d.f_day
            d_end = d.l_day
        except:
            return None

        top_purchases = Transaction.query.filter(Transaction.creator == self,
                                                 Transaction.value < 0,
                                                 Transaction.transaction_date >= d_start,
                                                 Transaction.transaction_date <= d_end) \
            .order_by(desc(func.abs(Transaction.value))) \
            .limit(limit)
        return top_purchases.all()

    def analytics_useful_purchases(self, month, year, trn_type, limit=10):
        try:
            d = CustomCalendar(year, month)
            d_start = d.f_day
            d_end = d.l_day
        except:
            return None

        useful_purchases = db.session.query(Transaction.purchase_id,
                                            Purchase.name.label('purchase_name'),
                                            func.sum(Transaction.value).label('trn_sum'))
        if trn_type == 'income':
            useful_purchases = useful_purchases.filter(Transaction.value > 0)
        elif trn_type == 'costs':
            useful_purchases = useful_purchases.filter(Transaction.value < 0)

        useful_purchases = useful_purchases.filter(Transaction.creator == self,
                                                   Priority.score <= Priority.get_high_priority().score,
                                                   Priority.id != Priority.get_low_priority().id,
                                                   Transaction.transaction_date >= d_start,
                                                   Transaction.transaction_date <= d_end)

        useful_purchases = useful_purchases.group_by(Transaction.purchase_id, Purchase.name)

        useful_purchases = useful_purchases.join(Purchase).join(Priority) \
            .order_by(desc(func.abs(func.sum(Transaction.value))))

        if limit is not None:
            useful_purchases = useful_purchases.limit(limit)

        try:
            return useful_purchases.all()
        except:
            return None

    def analytics_useless_purchases(self, month, year, trn_type, limit=10):
        try:
            d = CustomCalendar(year, month)
            d_start = d.f_day
            d_end = d.l_day
        except:
            return None

        useless_purchases = db.session.query(Transaction.purchase_id,
                                             Purchase.name.label('purchase_name'),
                                             func.sum(Transaction.value).label('trn_sum'))
        if trn_type == 'income':
            useless_purchases = useless_purchases.filter(Transaction.value > 0)
        elif trn_type == 'costs':
            useless_purchases = useless_purchases.filter(Transaction.value < 0)
        useless_purchases = useless_purchases.filter(Transaction.creator == self,
                                                     Priority.id == Priority.get_low_priority().id,
                                                     Transaction.transaction_date >= d_start,
                                                     Transaction.transaction_date <= d_end)
        useless_purchases = useless_purchases.join(Purchase).join(Priority)
        useless_purchases = useless_purchases.group_by(Purchase.id, Purchase.name)
        useless_purchases = useless_purchases.order_by(desc(func.abs(func.sum(Transaction.value))))

        if limit is not None:
            useless_purchases = useless_purchases.limit(limit)

        try:
            return useless_purchases.all()
        except:
            return None

    def purchases_by_priority(self):
        pass

    def get_purchases_lookup(self):
        q = db.session.query(
            Purchase.id,
            Purchase.name,
            Purchase.priority_id,
            Priority.name.label('prior'),
            Purchase.group_goods_id,
            GroupGoods.name.label('group'),
            User.username.label('author')
        )
        q = q.select_from(Purchase).outerjoin(User).outerjoin(GroupGoods, Purchase.group_goods_id == GroupGoods.id)\
            .outerjoin(Priority)
        q = q.order_by(Purchase.name)
        return q.filter(or_(Purchase.creator == self, Purchase.author_id.is_(None)))

    def get_group_lookup(self, desc=False):
        q = db.session.query(
            GroupGoods.id,
            GroupGoods.name,
            GroupGoods.transaction_type_id,
            TransactionType.name.label('trtype'),
            User.username.label('author')
        )
        q = q.select_from(GroupGoods).outerjoin(User).outerjoin(TransactionType)

        # Desc is necessary only in several cases
        if desc:
            q = q.add_columns(GroupGoods.description)

        return q.filter(or_(GroupGoods.creator == self, GroupGoods.author_id.is_(None)))

    def get_priorities_lookup(self):
        return Priority.query

    def get_tr_type_lookup(self):
        return TransactionType.query

    def to_json(self):
        '''json_user = {
            'url': url_for('api.get_user', id=self.id),
            'username': self.username,
            'member_since': self.member_since,
            'last_seen': self.last_seen,
            'posts_url': url_for('api.get_user_posts', id=self.id),
            'followed_posts_url': url_for('api.get_user_followed_posts', id=self.id),
            'post_count': self.posts.count()
        }'''
        # return json_user
        pass


class AnonymousUser(AnonymousUserMixin):
    def can(self, permissions):
        return False

    def is_administrator(self):
        return False


login_manager.anonymous_user = AnonymousUser


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))
