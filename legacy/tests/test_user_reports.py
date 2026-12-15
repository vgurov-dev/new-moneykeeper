import unittest
from app import create_app, db
from app.models.users import User
from app.models.transactions import Transaction, TransactionType
from app.analytics.reports import ReportQuery, ReportParameters, BaseReport
from app.analytics.reports.exceptions import ParameterValidationError
from app.utils import CustomCalendar
import datetime
from app.models.purchases import GroupGoods, Purchase, Priority


class UserReportsTestCase(unittest.TestCase):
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

    # def test_analytics_user_view(self):
    #     # Adding user
    #     u1 = User(password='cat')
    #     u2 = User(password='dog')
    #     db.session.add(u1)
    #     db.session.add(u2)
    #     db.session.commit()
    #
    #     # Adding analytics report
    #     a1 = AnalyticsReport(name='Report1',
    #                          description='Desc1',
    #                          creator=u1)
    #     a2 = AnalyticsReport(name='Report2',
    #                          description='Desc1',
    #                          creator=u2)
    #     a3 = AnalyticsReport(name='Report3',
    #                          description='Desc1')
    #     db.session.add(a1)
    #     db.session.add(a2)
    #     db.session.add(a3)
    #     db.session.commit()
    #
    #     # Checking resultset for each user
    #     rs_u1 = AnalyticsReport.get_user_reports_by_user_id(u1.id)
    #     rs_u2 = AnalyticsReport.get_user_reports_by_user_id(u2.id)
    #
    #     # Asserting first user
    #     self.assertIn(a1, rs_u1)
    #     self.assertEqual(len(rs_u1), 2)
    #     self.assertNotIn(a2, rs_u1)
    #     self.assertIn(a3, rs_u1)
    #
    #     # Asserting second user
    #     self.assertEqual(len(rs_u2), 2)
    #     self.assertIn(a2, rs_u2)
    #     self.assertIn(a3, rs_u2)
    #     self.assertNotIn(a1, rs_u2)
    #
    #     # Adding exception for second user
    #     ae1 = AnalyticsReportVisionExclude(
    #         creator=u2,
    #         report=a3)
    #     db.session.add(ae1)
    #     db.session.commit()
    #
    #     # Asserting second user report exclude
    #     rs_u2 = AnalyticsReport.get_user_reports_by_user_id(u2.id)
    #     self.assertEqual(len(rs_u2), 1)
    #     self.assertIn(a2, rs_u2)

    def test_report_parameters(self):
        # Incorrect month
        with self.assertRaises(ParameterValidationError):
            rp = ReportParameters(2023, 13)

        # Incorrect day
        with self.assertRaises(ParameterValidationError):
            rp = ReportParameters(2023, 12, 33)

        # Incorrect limit
        with self.assertRaises(ParameterValidationError):
            rp = ReportParameters(2023, 12, limit=101)

        # Correct default
        rp = ReportParameters(2023, 12)
        self.assertEqual(rp.year, 2023)
        self.assertEqual(rp.month, 12)
        self.assertEqual(rp.day, 1)
        self.assertEqual(rp.limit, 12)

        # Correct w day
        rp = ReportParameters(2023, 12, 10)
        self.assertEqual(rp.year, 2023)
        self.assertEqual(rp.month, 12)
        self.assertEqual(rp.day, 10)
        self.assertEqual(rp.limit, 12)

        # Correct w limit
        rp = ReportParameters(2023, 12, limit=30)
        self.assertEqual(rp.year, 2023)
        self.assertEqual(rp.month, 12)
        self.assertEqual(rp.day, 1)
        self.assertEqual(rp.limit, 30)

        # Correct w day and limit
        rp = ReportParameters(2023, 12, 10, 30)
        self.assertEqual(rp.year, 2023)
        self.assertEqual(rp.month, 12)
        self.assertEqual(rp.day, 10)
        self.assertEqual(rp.limit, 30)

    def test_report_query_success(self):
        u = User(username='test', password='1235t')
        db.session.add(u)
        db.session.commit()
        rp = ReportParameters(2023, 12)
        q = ReportQuery(rp, u.get_raw_trns_by_month)
        self.assertTrue(isinstance(q, ReportQuery))

    def test_report_query_fail(self):
        # When another type is inserted (CustomCalendar, e.g.)
        u = User(username='test', password='1235t')
        db.session.add(u)
        db.session.commit()
        rp = CustomCalendar(2023, 1, 1)
        with self.assertRaises(ParameterValidationError):
            q = ReportQuery(rp, u.get_raw_trns_by_month)

        # When another type is inserted (Integer, e.g)
        rp = 1
        with self.assertRaises(ParameterValidationError):
            q = ReportQuery(rp, u.get_raw_trns_by_month)

    def test_base_report(self):
        # Testing user report (shape compare + sum compare)
        u = User(username='test_user', password='1234rt')
        db.session.add(u)
        db.session.commit()

        # Trx adding
        values = [10, 10, 20, 30, 40]
        d = 1
        for val in values:
            trx = Transaction(transaction_date=datetime.date(2023, 1, d),
                              value=val,
                              user_id=u.id,
                              purchase_id=10)
            d+=1
            db.session.add(trx)
        db.session.commit()

        # Testing report pars
        rp = ReportParameters(2023, 1)
        rq = ReportQuery(rp, u.get_raw_trns_by_month)
        br = BaseReport(rq)
        br.launch()

        # Shape comparing
        len_v = len(values)
        self.assertEqual(br.data.dataframe.shape[0], len_v)

        # Sum comparing
        sum_v = sum(values)
        self.assertEqual(br.data.dataframe['value'].sum(), sum_v)
