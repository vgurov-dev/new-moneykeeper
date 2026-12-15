import unittest
from flask import current_app
from app import create_app, db
from app.models.users import Role
from app.models.transactions import Transaction, TransactionType
from app.models.purchases import GroupGoods, Purchase, Priority

class BasicTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        Role.insert_roles()
        TransactionType.insert_transaction_types()
        GroupGoods.insert_default_group_goods()
        Priority.insert_default_priority()
        Purchase.insert_default_purchase()

    def tearDown(self) -> None:
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_app_exists(self):
        self.assertFalse(current_app is None)

    def test_app_is_testing(self):
        self.assertTrue(current_app.config['TESTING'])

    def test_default_data_loading(self):
        self.assertFalse(GroupGoods.query.first() is None)
        self.assertFalse(TransactionType.query.first() is None)
        self.assertFalse(Purchase.query.first() is None)
        self.assertTrue(Transaction.query.first() is None)
