from ... import db

class AnalyticsReportConfig:
    pass


class AnalyticsReportConfigItem:
    pass


class AnalyticReportItemChar:
    item_id: None
    group_name: None


class AnalyticsReportItemIndicator:
    item_id: int
    group_name: str
    aggFunc: str


class DataGrouptUtils:
    @staticmethod
    def get_transaction_periods(df, how=''):
        pass


class DateValidator:
    @staticmethod
    def validate_by_sep():
        pass

class ReportType:
    GROUP_REPORT = 'group_report'
    PURCHASE_REPORT =  'purchase_report'


class ReportName:
    GROUP_REPORT = 'Отчет по группам'
    PURCHASE_REPORT =  'Отчет по позициям внутри групп'


class ReportList:
    @staticmethod
    def get_list():
        return [
            {
                'report_name': ReportName.GROUP_REPORT,
                'report_type': ReportType.GROUP_REPORT
            },
            {
                'report_name': ReportName.PURCHASE_REPORT,
                'report_type': ReportType.PURCHASE_REPORT
            },
        ]
