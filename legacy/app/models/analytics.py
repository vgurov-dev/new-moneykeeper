# from app import db
# from datetime import datetime

'''
class AnalyticsReportVisionExclude(db.Model):
    """Report include exceptions for standard reports"""
    __tablename__ = 'analytics_report_vision_exclude'
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey('analytics_reports.id'), primary_key=True)
    created = db.Column(db.DateTime(), default=datetime.utcnow)


class AnalyticsReport(db.Model):
    "Analytics report storage"
    __tablename__ = 'analytics_reports'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255))
    description = db.Column(db.Text())
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), index=True)
    created = db.Column(db.DateTime(), default=datetime.utcnow)
    last_updated = db.Column(db.DateTime(), default=datetime.utcnow)
    config = db.Column(db.JSON)
    exclude_reps = db.relationship('AnalyticsReportVisionExclude',
                               foreign_keys=[AnalyticsReportVisionExclude.report_id],
                               backref=db.backref('report', lazy='joined'),
                               lazy='dynamic',
                               cascade='all, delete-orphan')

    def __init__(self, **kwargs):
        super(AnalyticsReport, self).__init__(**kwargs)

    @staticmethod
    def insert_default_reports():
        raise NotImplementedError("Default vaules are unavailable")

    @staticmethod
    def get_user_reports_by_user_id(user_id):
        # Check user exists
        u = User.query.get(user_id)
        if u is None:
            # User not found
            return list()

        # Check excluded reports
        ax = db.session.query(AnalyticsReportVisionExclude.report_id)\
            .filter(AnalyticsReportVisionExclude.author_id == u.id)

        # Result set
        q = AnalyticsReport.query.filter(or_(AnalyticsReport.author_id == u.id,
                                             AnalyticsReport.author_id.is_(None)))
        q = q.filter(~AnalyticsReport.id.in_(ax))

        # Processing result set
        try:
            return q.all()
        except:
            return list()
'''
