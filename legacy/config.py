import os, datetime
dirname = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'J\xb5\x01?>\x9c\xb1C*c\xeb\x0e\xd6}%\xd7'
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.googlemail.com')
    MAIL_PORT = os.environ.get('MAIL_PORT', '587')
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() in ['true', '1', 'on']
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MONEYKEEPER_MAIL_SUBJECT_PREFIX = '[Moneykeeper]'
    MONEYKEEPER_MAIL_SENDER = 'Moneykeeper Admin <vgurov.dev@gmail.com>'
    MONEYKEEPER_ADMIN = os.environ.get('MONEYKEEPER_ADMIN')
    SSL_REDIRECT = False
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_RECORD_QUERIES = True

    MONEYKEEPER_SLOW_DB_QUERY_TIME = 0.5
    MONEYKEEPER_DEFAULT_DATA = os.path.join(dirname, 'data/default_data.json')
    MONEYKEEPER_MIN_TRN_DATE = datetime.date(2000, 1, 1)
    MONEYKEEPER_MAX_TRN_DATE = datetime.date(2030, 12, 31)

    MONEYKEEPER_REPORT_PARAMETER_DATE_MIN = datetime.date(2000, 1, 1)
    MONEYKEEPER_REPORT_PARAMETER_DATE_MAX = datetime.date(2030, 12, 31)
    MONEYKEEPER_REPORT_PARAMETER_MAXLIMIT = 30

    MONEYKEEPER_DOWNLOAD_DIR = os.path.join(dirname, 'files')

    @staticmethod
    def init_app(app):
        pass


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get('DEV_DATABASE_URI')


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.environ.get('DEV_DATABASE_URI')


class ProductionConfig(Config):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.environ.get('PROD_DATABASE_URI')


config = {
    'development': DevelopmentConfig,
    'testing': TestConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
