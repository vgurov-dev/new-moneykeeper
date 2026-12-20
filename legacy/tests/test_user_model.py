import unittest
import time
from datetime import datetime
from app import create_app, db
from app.models.users import User, AnonymousUser, Role, Permission
from app.models.transactions import Transaction, TransactionType
from app.models.purchases import GroupGoods, Purchase, Priority


class UserModelTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        Role.insert_roles()
        TransactionType.insert_transaction_types()
        Priority.insert_default_priority()
        GroupGoods.insert_default_group_goods()
        Purchase.insert_default_purchase()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_password_setter(self):
        u = User(password='cat')
        self.assertTrue(u.password_hash is not None)

    def test_no_password_getter(self):
        u = User(password='cat')
        with self.assertRaises(AttributeError):
            u.password

    def test_password_verification(self):
        u = User(password='cat')
        self.assertTrue(u.verify_password('cat'))
        self.assertFalse(u.verify_password('dog'))

    def test_password_salts_are_random(self):
        u = User(password='cat')
        u2 = User(password='cat')
        self.assertTrue(u.password_hash != u2.password_hash)

    def test_valid_confirmation_token(self):
        u = User(password='cat')
        db.session.add(u)
        db.session.commit()
        token = u.generate_confirmation_token()
        self.assertTrue(u.confirm(token))

    def test_invalid_confirmation_token(self):
        u1 = User(password='cat')
        u2 = User(password='dog')
        db.session.add(u1)
        db.session.add(u2)
        db.session.commit()
        token = u1.generate_confirmation_token()
        self.assertFalse(u2.confirm(token))

    def test_expired_confirmation_token(self):
        u = User(password='cat')
        db.session.add(u)
        db.session.commit()
        token = u.generate_confirmation_token(1)
        time.sleep(2)
        self.assertFalse(u.confirm(token))

    def test_valid_reset_token(self):
        u = User(password='cat')
        db.session.add(u)
        db.session.commit()
        token = u.generate_reset_token()
        self.assertTrue(User.reset_password(token, 'dog'))
        self.assertTrue(u.verify_password('dog'))

    def test_invalid_reset_token(self):
        u = User(password='cat')
        db.session.add(u)
        db.session.commit()
        token = u.generate_reset_token()
        self.assertFalse(User.reset_password(token + 'a', 'horse'))
        self.assertTrue(u.verify_password('cat'))

    def test_valid_email_change_token(self):
        u = User(email='john@example.com', password='cat')
        db.session.add(u)
        db.session.commit()
        token = u.generate_email_change_token('susan@example.org')
        self.assertTrue(u.change_email(token))
        self.assertTrue(u.email == 'susan@example.org')

    def test_invalid_email_change_token(self):
        u1 = User(email='john@example.com', password='cat')
        u2 = User(email='susan@example.org', password='dog')
        db.session.add(u1)
        db.session.add(u2)
        db.session.commit()
        token = u1.generate_email_change_token('david@example.net')
        self.assertFalse(u2.change_email(token))
        self.assertTrue(u2.email == 'susan@example.org')

    def test_duplicate_email_change_token(self):
        u1 = User(email='john@example.com', password='cat')
        u2 = User(email='susan@example.org', password='dog')
        db.session.add(u1)
        db.session.add(u2)
        db.session.commit()
        token = u2.generate_email_change_token('john@example.com')
        self.assertFalse(u2.change_email(token))
        self.assertTrue(u2.email == 'susan@example.org')

    def test_user_role(self):
        u = User(email='john@example.com', password='cat')
        self.assertTrue(u.can(Permission.ACCOUNTING))
        self.assertFalse(u.can(Permission.ADMIN))

    def test_administrator_role(self):
        r = Role.query.filter_by(name='Administrator').first()
        u = User(email='john@example.com', password='cat', role=r)
        self.assertTrue(u.can(Permission.ACCOUNTING))
        self.assertTrue(u.can(Permission.ADMIN))

    def test_anonymous_user(self):
        u = AnonymousUser()
        self.assertFalse(u.can(Permission.ACCOUNTING))
        self.assertFalse(u.can(Permission.ADMIN))

    def test_timestamps(self):
        u = User(password='cat')
        db.session.add(u)
        db.session.commit()
        self.assertTrue(
            (datetime.utcnow() - u.member_since).total_seconds() < 3)
        self.assertTrue(
            (datetime.utcnow() - u.last_seen).total_seconds() < 3)

    def test_ping(self):
        u = User(password='cat')
        db.session.add(u)
        db.session.commit()
        time.sleep(2)
        last_seen_before = u.last_seen
        u.ping()
        self.assertTrue(u.last_seen > last_seen_before)

    def test_user_transactions(self):
        # Добавить пользователя
        u = User(password='tst')
        db.session.add(u)
        db.session.commit()

        # Добавить пару транзакций и проверить правильность расчета баланса
        income = Transaction(value=2000, creator=u, purchase_id=1)
        db.session.add(income)
        cost = Transaction(value=-1500.70, creator=u, purchase_id=50)
        db.session.add(cost)
        db.session.commit()
        self.assertEqual(u.balance, 499.30)
        self.assertNotEqual(u.balance, 499)

        # Тест месячных сумм
        i1 = Transaction(value=5000, creator=u, purchase_id=1, transaction_date=datetime(2020, 1, 1))
        i2 = Transaction(value=5000, creator=u, purchase_id=1, transaction_date=datetime(2020, 2, 1))
        i3 = Transaction(value=1000, creator=u, purchase_id=1, transaction_date=datetime(2020, 1, 4))
        db.session.add(i1)
        db.session.add(i2)
        db.session.add(i3)
        db.session.commit()
        self.assertEqual(u.incomes_for_month(1, 2020), 6000)
        self.assertEqual(u.incomes_for_month(2, 2020), 5000)
        c1 = Transaction(value=-5000, creator=u, purchase_id=46, transaction_date=datetime(2020, 1, 21))
        c2 = Transaction(value=-1500, creator=u, purchase_id=47, transaction_date=datetime(2020, 2, 21))
        c3 = Transaction(value=-3000, creator=u, purchase_id=48, transaction_date=datetime(2020, 1, 10))
        db.session.add(c1)
        db.session.add(c2)
        db.session.add(c3)
        db.session.commit()
        self.assertEqual(u.costs_for_month(1, 2020), -8000)
        self.assertEqual(u.costs_for_month(2, 2020), -1500)
        self.assertFalse(u.is_successful_period(1, 2020))
        self.assertTrue(u.is_successful_period(2, 2020))

        # Тест дневных сумм
        self.assertEqual(u.incomes_for_day(datetime(2020, 1, 1)), 5000)
        self.assertEqual(u.costs_for_day(datetime(2020, 2, 21)), -1500)
        self.assertTrue(u.is_successful_day(datetime(2020, 1, 1)))
        self.assertFalse(u.is_successful_day(datetime(2020, 2, 21)))


    def test_to_json(self):
        '''u = User(email='john@example.com', password='cat')
        db.session.add(u)
        db.session.commit()
        with self.app.test_request_context('/'):
            json_user = u.to_json()
        expected_keys = ['url', 'username', 'member_since', 'last_seen',
                         'posts_url', 'followed_posts_url', 'post_count']
        self.assertEqual(sorted(json_user.keys()), sorted(expected_keys))
        self.assertEqual('/api/v1/users/' + str(u.id), json_user['url'])'''
        self.skipTest(reason='Not now')

    def test_lookup_purchase_view(self):
        # Users adding
        u = User(password='cat')
        u2 = User(password='dog')
        db.session.add(u)
        db.session.add(u2)
        db.session.commit()

        # Purchase check
        pass

    def test_lookup_purchase_view(self):
        u = User(password='cat')
        db.session.add(u)
        db.session.commit()

    def test_lookup_purchase_view(self):
        u = User(password='cat')
        u2 = User(password='dog')
        db.session.add(u)
        db.session.commit()
