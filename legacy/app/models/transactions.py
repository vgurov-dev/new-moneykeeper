from app import db
from datetime import datetime
from flask import current_app
import json
from sqlalchemy.exc import IntegrityError



class TrxTypeConst:
    INCOME = 1
    OUTCOME = 2
    INTERNAL = 3

class Transaction(db.Model):
    __tablename__ = 'transactions'
    id = db.Column(db.Integer, primary_key=True)
    transaction_date = db.Column(db.Date, default=datetime.utcnow().date, index=True, nullable=False)
    value = db.Column(db.Numeric(10, 2))
    purchase_id = db.Column(db.Integer, db.ForeignKey('purchase.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), index=True)
    loading_date = db.Column(db.DateTime, default=datetime.utcnow)
    account_id = db.Column(db.Integer, db.ForeignKey('accounts.id'))

    def __init__(self, **kwargs):
        super(Transaction, self).__init__(**kwargs)
        self.__validation_of_parameters()
        self.__value_correction()

    def __validation_of_parameters(self):
        if self.purchase is None:
            raise AttributeError('Purchase is NULL')
        if self.purchase.group_goods is None:
            raise AttributeError('Purchase.GroupGoods is NULL')
        if self.purchase.group_goods.transaction_type_id not in [TrxTypeConst.INCOME, TrxTypeConst.OUTCOME, TrxTypeConst.INTERNAL]:
            raise AttributeError('TrxType of GroupGoods is incorrect')
        if self.value is None or self.value == 0:
            raise AttributeError('Value must not null or zero')

    def __value_correction(self):
        trx_type = self.purchase.group_goods.transaction_type_id
        if trx_type == TrxTypeConst.INCOME:
            self.value = abs(self.value)
        elif trx_type == TrxTypeConst.OUTCOME:
            self.value = -abs(self.value)
        elif trx_type == TrxTypeConst.INTERNAL:
            pass
        else:
            raise NotImplementedError('There is not any other trx types...')

    def __repr__(self):
        return '<Transaction %r>' % self.id

    @staticmethod
    def add_from_loan_to_regular(loan, trx_value, trx_date):
        user_id = loan.user_id
        trx_value_abs = abs(trx_value)
        trx_from_loan = Transaction(
            value=-trx_value_abs,
            purchase=loan.purchase,
            account=loan.account,
            user_id=user_id,
            transaction_date=trx_date
        )
        db.session.add(trx_from_loan)

        trx_to_regular = Transaction(
            value=trx_value_abs,
            purchase=loan.purchase,
            account=None,
            user_id=user_id,
            transaction_date=trx_date
        )
        db.session.add(trx_to_regular)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()

    @staticmethod
    def add_from_regular_to_loan(loan, trx_value, trx_date):
        user_id = loan.user_id
        trx_value_abs = abs(trx_value)
        trx_from_regular = Transaction(
            value=-trx_value_abs,
            purchase=loan.purchase,
            account=None,
            user_id=user_id,
            transaction_date=trx_date
        )
        db.session.add(trx_from_regular)

        trx_to_loan = Transaction(
            value=trx_value_abs,
            purchase=loan.purchase,
            account=loan.account,
            user_id=user_id,
            transaction_date=trx_date
        )
        db.session.add(trx_to_loan)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()

    @staticmethod
    def add_from_fond_to_regular():
        pass

    @staticmethod
    def add_from_regular():
        pass

    @staticmethod
    def add_to_fond():
        pass

    @staticmethod
    def add_to_regular():
        pass


class TransactionType(db.Model):
    __tablename__ = 'transaction_types'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), unique=True)
    group_goods = db.relationship('GroupGoods', backref='transaction_type', lazy='dynamic')

    def __repr__(self):
        return '<TransactionType %r>' % self.name

    @staticmethod
    def insert_transaction_types():
        with open(current_app.config['MONEYKEEPER_DEFAULT_DATA'], 'r') as json_outfile:
            purchase_data = json.load(json_outfile)['transaction_type']
            for purchase_obj in purchase_data:
                tt_in_db = TransactionType.query.filter(TransactionType.id==purchase_obj['id']).first()
                if tt_in_db is None:
                    tt = TransactionType(id=purchase_obj['id'], name=purchase_obj['name'])
                    db.session.add(tt)
            db.session.commit()
