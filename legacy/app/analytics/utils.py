from app.models.users import User
from .reports.repbuilder import TrxGroupsReport, TrxPurchaseReport
from .reports.utils import ReportType


class AnalyticTemplateNames:
    ANALYTICS_REPORT_LIST_TEMPLATE = '/analytics/reports/report_list.html'
    ANALYTICS_REPORT_CARD_TEMPLATE = '/analytics/reports/report_card.html'


class AnalyticsUserReports:
    """Analytics report for user"""
    user_id: int
    reports: list

    def __init__(self, user_id):
        u = User.query.get(user_id)
        if u is None:
            raise # TODO: Not found error
        self.user_id = user_id


    def get_items(self):
        pass


class ReportViewUtils:
    @staticmethod
    def get_report_by_report_type(report_type):
        if report_type == ReportType.GROUP_REPORT:
            return TrxGroupsReport
        elif report_type == ReportType.PURCHASE_REPORT:
            return TrxPurchaseReport
        raise NotImplementedError(f'There is no report {report_type}')

