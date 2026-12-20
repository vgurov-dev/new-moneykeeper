from app import db
from enum import Enum
from datetime import datetime
from app.models.transactions import Transaction
from app.models.purchases import Purchase
from app.accounts.exceptions import AccountsValidationError, LoansValidationsError
from app.accounts.utils import AccountHelper, LoanHepler, AccountUtils
from sqlalchemy import func


class AccountType(Enum):
    UNDEFINED = -1
    LIFE = 0
    SAVING = 1
    LOANS = 2


class AccountStatus(Enum):
    UNDEFINED = -1
    DRAFT = 0
    ACTIVE = 1
    FREEZED = 2
    CLOSED = 3
    ARCHIVE = 4

    @staticmethod
    def is_status_valid(current_status:Enum, new_status:Enum) -> bool:
        # Logic check
        if AccountStatus.is_logic_correct(current_status, new_status):
            return True
        return False

    @staticmethod
    def is_logic_correct(status:Enum, new_status:Enum) -> bool:
        logic_dict = {
            AccountStatus.UNDEFINED: [AccountStatus.DRAFT],
            AccountStatus.DRAFT: [AccountStatus.ACTIVE, AccountStatus.ARCHIVE],
            AccountStatus.ACTIVE: [AccountStatus.FREEZED, AccountStatus.CLOSED],
            AccountStatus.FREEZED: [AccountStatus.ACTIVE, AccountStatus.CLOSED],
            AccountStatus.CLOSED: [AccountStatus.ARCHIVE],
            AccountStatus.ARCHIVE: []
        }
        status_logic = logic_dict.get(status)
        if status_logic is None:
            return False
        return new_status in status_logic


class Account(db.Model):
    __tablename__ = 'accounts'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    status_num = db.Column(db.Integer)
    type_num = db.Column(db.Integer)
    created_on = db.Column(db.DateTime, default=datetime.utcnow)
    active_from = db.Column(db.Date)
    active_to = db.Column(db.Date)
    outcome_track = db.Column(db.Boolean, default=True)

    loans = db.relationship('Loan', backref='account', lazy='dynamic')
    fonds = db.relationship('Fond', backref='account', lazy='dynamic')
    transactions = db.relationship('Transaction', backref='account', lazy='dynamic')

    def __repr__(self):
        return '<Account %r>' % self.id

    @property
    def type(self) -> AccountType:
        try:
            return AccountType(self.type_num)
        except:
            return AccountType.UNDEFINED


    @type.setter
    def type(self, p_type:AccountType):
        if not isinstance(p_type, AccountType):
            raise AccountsValidationError('Incorrect type of Account type')
        self.type_num = p_type.value

    @property
    def status(self):
        try:
            return AccountStatus(self.status_num)
        except:
            return AccountStatus.UNDEFINED

    @status.setter
    def status(self, p_status:AccountStatus):
        self.__status_check(self.status, p_status)
        self.status_num = p_status.value

    @property
    def balance(self) -> float:
        q = db.session.query(
            func.sum(Transaction.value)). \
            filter(Transaction.user_id == self.user_id, Transaction.account_id == self.id). \
            scalar()
        try:
            return float(q)
        except:
            return 0

    def __init__(self, name:str, user_id:int, type:AccountType, outcome_track:bool, **kwargs):
        super(Account, self).__init__(**kwargs)
        self.user_id = user_id
        self.name = name
        self.type = type
        self.outcome_track = outcome_track
        self.status = AccountStatus.DRAFT
        db.session.add(self)

    def __status_check(self, old_status:Enum, new_status:Enum):
        if not AccountStatus.is_status_valid(old_status, new_status):
            raise AccountsValidationError(f'New account status {new_status} is not valid')

    def set_type(self):
        pass

    def get_type(self):
        pass

    def get_status(self):
        pass

    def set_active(self):
        self.status = AccountStatus.ACTIVE
        db.session.add(self)

    def set_freezed(self):
        pass

    def set_closed(self):
        self.status = AccountStatus.CLOSED
        db.session.add(self)


class RegularAccount:
    def __init__(self, user_id):
        self.user_id = user_id
        self.type = AccountType.LIFE
        self.status = AccountStatus.ACTIVE

    @property
    def balance(self):
        return 0


class Fond(db.Model):
    __tablename__ = 'fonds'
    id = db.Column(db.Integer, primary_key=True)
    type = db.Column(db.Integer, db.ForeignKey('fond_types.id'))
    name = db.Column(db.String(100), index=True)
    description = db.Column(db.Text())
    status = db.Column(db.Integer)
    approval_days_interval = db.Column(db.Integer)
    account_id = db.Column(db.Integer, db.ForeignKey('accounts.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    purcahse_id = db.Column(db.Integer, db.ForeignKey('purchase.id'))
    active_from = db.Column(db.Date)
    active_to = db.Column(db.Date)
    limit = db.Column(db.Numeric(10, 2))
    last_approval_date = db.Column(db.Date)
    outcome_track = db.Column(db.Boolean, default=False)

    def __repr__(self):
        return '<Fond %r>' % self.id

    @property
    def balance(self) -> float:
        return 0

    @staticmethod
    def get_total_balance_by_user_id(user_id: int):
        Transaction.query.filter_by(user_id=user_id)


class FondType(db.Model):
    __tablename__ = 'fond_types'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), index=True)
    description = db.Column(db.Text())
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))


class FondStatus(Enum):
    UNDEFINDED = -1
    CREATED = 0
    FREEZED = 1
    ACTIVE = 2
    REJECTED = 3
    CLOSED = 4
    ARCHIVE = 5

    @staticmethod
    def is_status_valid(current_status_int:int, new_status:Enum) -> bool:
        if current_status_int < new_status.value:
            return True
        return False


class LoanStatus(Enum):
    UNDEFINED = -1
    DRAFT = 0
    ACTIVE = 1
    CLOSED = 2
    ARCHIVE = 3

    @staticmethod
    def is_status_valid(current_status:Enum, new_status:Enum) -> bool:
        # NULL checking
        if current_status is None or new_status is None:
            return False

        # Status logic
        if LoanStatus.is_logic_correct(current_status, new_status):
            return True
        return False

    @staticmethod
    def is_logic_correct(status:Enum, new_status:Enum) -> bool:
        logic_dict = {
            LoanStatus.UNDEFINED: [LoanStatus.DRAFT],
            LoanStatus.DRAFT: [LoanStatus.ACTIVE, LoanStatus.ARCHIVE],
            LoanStatus.ACTIVE: [LoanStatus.CLOSED],
            LoanStatus.CLOSED: [LoanStatus.ARCHIVE],
            LoanStatus.ARCHIVE: []
        }
        status_logic = logic_dict.get(status)
        if status_logic is None:
            return False
        return new_status in status_logic


class Loan(db.Model):
    __tablename__ = 'loans'
    id = db.Column(db.Integer, primary_key=True)
    type_id = db.Column(db.Integer, db.ForeignKey('loan_types.id'))
    name = db.Column(db.String(100), index=True)
    description = db.Column(db.Text())
    created_on = db.Column(db.DateTime, default=datetime.utcnow)
    status_num = db.Column(db.Integer)
    account_id = db.Column(db.Integer, db.ForeignKey('accounts.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    purchase_id = db.Column(db.Integer, db.ForeignKey('purchase.id'))
    active_from = db.Column(db.Date)
    active_to = db.Column(db.Date)
    outcome_track = db.Column(db.Boolean, default=True)
    value = db.Column(db.Numeric(10, 2))

    def __repr__(self):
        return '<Loan %r>' % self.id

    def __init__(self, name:str, user_id:int, value: int, **kwargs):
        super(Loan, self).__init__(**kwargs)
        self.name = name
        self.value = value
        self.user_id = user_id
        self.purchase = None
        self.__create()

    def __create(self):
        self.status = LoanStatus.DRAFT
        self.account = Account(name=f'{AccountHelper.prefix_name+self.name}',
                          user_id=self.user_id,
                          type=AccountType.LOANS,
                          outcome_track=self.outcome_track)
        db.session.add(self)

    def __status_check(self, new_status:LoanStatus) -> bool:
        old_status = self.status
        # New parameter is correct?
        if not isinstance(new_status, LoanStatus):
            raise LoansValidationsError(
                f'Incorrect status New: {new_status}')

        # Ok, if its first status
        if new_status == LoanStatus.DRAFT and old_status != LoanStatus.UNDEFINED:
            return True

        # Status logic is correct?
        if not LoanStatus.is_status_valid(old_status, new_status):
            raise LoansValidationsError(
                f'You cannot change LoanStatus from {old_status.value} to {new_status.value}')

        # If account is null - we can't do anything with this loan -> throw error
        if self.account_id is None and self.status.value >= LoanStatus.ACTIVE.value \
                and new_status != LoanStatus.ARCHIVE:
            raise LoansValidationsError(f'Account cannot be null status for {new_status}')

        return True

    @property
    def status(self) -> LoanStatus:
        try:
            return LoanStatus(self.status_num)
        except:
            return LoanStatus.UNDEFINED

    @status.setter
    def status(self, p_status:LoanStatus):
        self.__status_check(p_status)
        self.status_num = p_status.value

    def set_active(self):
        self.status = LoanStatus.ACTIVE
        self.purchase = Purchase(name=LoanHepler.purchase_prefix_name+self.name,
                                 internal=True,
                                 account_id=self.account_id,
                                 author_id=self.user_id)
        db.session.add(self.purchase)

        if self.account is not None:
            self.account.set_active()
        else:
            raise LoansValidationsError('There is no account for Loan')
        db.session.add(self)

    def set_closed(self):
        self.status = LoanStatus.CLOSED

        # Purchase deactivation
        AccountUtils.disable_purchase(self)

        # Account deactivation
        AccountUtils.disable_account(self)

        db.session.add(self)

    def set_archived(self):
        self.status = LoanStatus.ARCHIVE
        db.session.add(self)

    def pay(self, value:float, transaction_date):
        Transaction.add_from_regular_to_loan(trx_date=transaction_date, trx_value=value, loan=self)

    def send_to_regular(self, value:float, transaction_date):
        Transaction.add_from_loan_to_regular(trx_date=transaction_date, trx_value=value, loan=self)

    def transfer_to_account(self, account:Account):
        raise NotImplementedError('Transfer to account not implemented')

    @property
    def balance(self) -> float:
        return self.account.balance - self.value

    @staticmethod
    def get_total_balance_by_user_id(user_id: int) -> float:
        return Transaction.query.filter_by(user_id=user_id).first()

    @staticmethod
    def get_loans_by_user_id(user_id:int) -> list:
        return Loan.query.filter_by(user_id=user_id).all()


class LoanType(db.Model):
    __tablename__ = 'loan_types'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), index=True)
    description = db.Column(db.Text())
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))

    transactions = db.relationship('Loan', backref='type', lazy='dynamic')
