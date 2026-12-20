import unittest
from app import create_app, db
from app.models.users import User
from app.models.transactions import Transaction, TransactionType
from app.models.purchases import GroupGoods, Purchase, Priority
from app.models.accounts import Account, AccountType, AccountStatus, Fond, FondType, FondStatus,\
    Loan, LoanStatus, LoanType
from app.accounts.exceptions import LoansValidationsError



class UserAccountsTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        TransactionType.insert_transaction_types()
        Priority.insert_default_priority()
        GroupGoods.insert_default_group_goods()
        Purchase.insert_default_purchase()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_account_created(self):
        u = User(username='test_user', password='1234rt')
        db.session.add(u)
        db.session.commit()

        a = Account(name='TestAcc',
                    user_id=u.id,
                    type=AccountType.LIFE,
                    outcome_track=False)
        db.session.commit()
        a_id = a.id
        self.assertTrue(a_id is not None)

        a_selected = Account.query.get(a_id)
        self.assertTrue(a_selected is not None)
        self.assertTrue(a_selected.status == AccountStatus.DRAFT)
        self.assertTrue(a_selected.type == AccountType.LIFE)
        self.assertTrue(a_selected.user_id == u.id)
        self.assertTrue(a_selected.outcome_track == False)


    def test_loan_created(self):
        u = User(username='test_user', password='1234rt')
        db.session.add(u)
        db.session.commit()

        l = Loan(name='TestAcc',
                 user_id=u.id,
                 outcome_track=True, description='test loan in bank')
        db.session.commit()
        l_id = l.id
        self.assertTrue(l_id is not None)

        l_selected = Loan.query.get(l_id)
        self.assertTrue(l_selected is not None)
        self.assertTrue(l_selected.status == LoanStatus.DRAFT)
        self.assertTrue(l_selected.type_id is None)
        self.assertTrue(l_selected.user_id == u.id)
        self.assertTrue(l_selected.outcome_track == True)

    def test_loan_created_w_correct_account(self):
        u = User(username='test_user', password='1234rt')
        db.session.add(u)
        db.session.commit()

        l = Loan(name='TestAcc',
                 user_id=u.id,
                 outcome_track=True, description='test loan in bank')
        db.session.commit()
        l_id = l.id
        self.assertTrue(l_id is not None)

        l_selected = Loan.query.get(l_id)
        l_account = l_selected.account
        self.assertTrue(l_selected.user_id is not None)
        self.assertTrue(l_account is not None)
        self.assertTrue(l_account.user_id == u.id)
        self.assertTrue(l_account.status == AccountStatus.DRAFT)
        self.assertTrue(l_account.type == AccountType.LOANS)
        self.assertTrue(l_selected.status == LoanStatus.DRAFT)

    def test_loan_active_from_draft(self):
        u: User
        l_selected: Loan

        u = User(username='test_user', password='1234rt')
        db.session.add(u)
        db.session.commit()

        # set DRAFT
        l = Loan(name='TestAcc',
                 user_id=u.id,
                 outcome_track=True, description='test loan in bank')
        db.session.commit()
        l_id = l.id

        # set ACTIVE
        l_selected = Loan.query.get(l_id)
        l_selected.set_active()

        l_selected = None
        l_selected = Loan.query.get(l_id)

        l_account = l_selected.account
        self.assertTrue(l_selected.user_id is not None)
        self.assertTrue(l_account is not None)
        self.assertTrue(l_account.user_id == u.id)
        self.assertTrue(l_account.status == AccountStatus.ACTIVE)
        self.assertTrue(l_account.type == AccountType.LOANS)
        self.assertTrue(l_selected.status == LoanStatus.ACTIVE)

    def test_loan_close_from_opened(self):
        u: User
        l_selected: Loan

        u = User(username='test_user', password='1234rt')
        db.session.add(u)
        db.session.commit()

        # set DRAFT
        l = Loan(name='TestAcc',
                 user_id=u.id,
                 outcome_track=True, description='test loan in bank')
        db.session.commit()
        l_id = l.id

        # set ACTIVE
        l_selected = Loan.query.get(l_id)
        l_selected.set_active()

        # set CLOSED
        l_selected = None
        l_selected = Loan.query.get(l_id)
        l_selected.set_closed()

        # checking
        l_selected = None
        l_selected = Loan.query.get(l_id)
        l_account = l_selected.account
        self.assertTrue(l_selected.user_id is not None)
        self.assertTrue(l_account is not None)
        self.assertTrue(l_account.user_id == u.id)
        self.assertTrue(l_account.status == AccountStatus.CLOSED)
        self.assertTrue(l_account.type == AccountType.LOANS)
        self.assertTrue(l_selected.status == LoanStatus.CLOSED)

    def test_loan_close_from_draft(self):
        u: User
        l_selected: Loan

        u = User(username='test_user', password='1234rt')
        db.session.add(u)
        db.session.commit()

        # set DRAFT
        l = Loan(name='TestAcc',
                 user_id=u.id,
                 outcome_track=True, description='test loan in bank')
        db.session.commit()
        l_id = l.id

        # set CLOSED
        l_selected = None
        l_selected = Loan.query.get(l_id)
        with self.assertRaises(LoansValidationsError):
            l_selected.set_closed()

        # check
        l_selected = None
        l_selected = Loan.query.get(l_id)
        l_account = l_selected.account
        self.assertTrue(l_selected.user_id is not None)
        self.assertTrue(l_account is not None)
        self.assertTrue(l_account.user_id == u.id)
        self.assertTrue(l_account.status == AccountStatus.DRAFT)
        self.assertTrue(l_account.type == AccountType.LOANS)
        self.assertTrue(l_selected.status == LoanStatus.DRAFT)


    def test_loan_active_from_closed(self):
        u: User
        l_selected: Loan

        u = User(username='test_user', password='1234rt')
        db.session.add(u)
        db.session.commit()

        # set DRAFT
        l = Loan(name='TestAcc',
                 user_id=u.id,
                 outcome_track=True, description='test loan in bank')
        db.session.commit()
        l_id = l.id

        # set ACTIVE
        l_selected = Loan.query.get(l_id)
        l_selected.set_active()

        # set CLOSED
        l_selected = None
        l_selected = Loan.query.get(l_id)
        l_selected.set_closed()

        # checking
        l_selected = None
        l_selected = Loan.query.get(l_id)
        with self.assertRaises(LoansValidationsError):
            l_selected.set_active()

        l_selected = Loan.query.get(l_id)
        l_account = l_selected.account
        self.assertTrue(l_selected.user_id is not None)
        self.assertTrue(l_account is not None)
        self.assertTrue(l_account.user_id == u.id)
        self.assertTrue(l_account.status == AccountStatus.CLOSED)
        self.assertTrue(l_account.type == AccountType.LOANS)
        self.assertTrue(l_selected.status == LoanStatus.CLOSED)

    def test_loan_type(self):
        u: User
        l_selected: Loan

        u = User(username='test_user', password='1234rt')
        db.session.add(u)
        db.session.commit()

        loan_type = LoanType(name='test')
        db.session.add(loan_type)
        # set DRAFT
        l = Loan(name='TestAcc',
                 user_id=u.id,
                 outcome_track=True,
                 description='test loan in bank',
                 type=loan_type)
        db.session.commit()
        l_id = l.id
        l_selected = Loan.query.get(l_id)
        l_account = l_selected.account
        self.assertTrue(l_selected.user_id is not None)
        self.assertTrue(l_account is not None)
        self.assertTrue(l_account.user_id == u.id)
        self.assertTrue(l_account.status == AccountStatus.DRAFT)
        self.assertTrue(l_account.type == AccountType.LOANS)
        self.assertTrue(l_selected.status == LoanStatus.DRAFT)
        self.assertTrue(l_selected.type.name == 'test')

    def test_loan_active_from_draft(self):
        u: User
        l_selected: Loan

        u = User(username='test_user', password='1234rt')
        db.session.add(u)
        db.session.commit()

        # set DRAFT
        l = Loan(name='TestAcc',
                 user_id=u.id,
                 outcome_track=True, description='test loan in bank')
        db.session.commit()
        l_id = l.id

        # set CLOSED
        l_selected = None
        l_selected = Loan.query.get(l_id)
        with self.assertRaises(LoansValidationsError):
            l_selected.set_closed()

        # check
        l_selected = None
        l_selected = Loan.query.get(l_id)
        l_account = l_selected.account
        self.assertTrue(l_selected.user_id is not None)
        self.assertTrue(l_account is not None)
        self.assertTrue(l_account.user_id == u.id)
        self.assertTrue(l_account.status == AccountStatus.DRAFT)
        self.assertTrue(l_account.type == AccountType.LOANS)
        self.assertTrue(l_selected.status == LoanStatus.DRAFT)
