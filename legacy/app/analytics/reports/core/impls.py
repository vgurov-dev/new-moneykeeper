from .base import BaseReportData, ReportQuery


class TableReportData(BaseReportData):
    def __init__(self, q: ReportQuery, connection):
        super(BaseReportData).__init__(q, connection)

    def to_json(self):
        return None
