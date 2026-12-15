from flask import current_app
from app import db


class ReportConfig:
    def __init__(self):
        self.connection = db.engine
        self.session = db.session


class ReportSettings:
    def __init__(self):
        self.MAX_LIMIT_PARAMETER = current_app.config['MONEYKEEPER_REPORT_PARAMETER_MAXLIMIT']
        self.MIN_DATE = current_app.config['MONEYKEEPER_REPORT_PARAMETER_DATE_MIN']
        self.MAX_DATE = current_app.config['MONEYKEEPER_REPORT_PARAMETER_DATE_MAX']
