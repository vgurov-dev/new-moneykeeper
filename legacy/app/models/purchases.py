from app import db
from flask import current_app
import json
from sqlalchemy import desc


class GroupGoods(db.Model):
    __tablename__ = 'group_goods'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(40))
    transaction_type_id = db.Column(db.Integer, db.ForeignKey('transaction_types.id'))
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), index=True)
    description = db.Column(db.Text())
    purchases = db.relationship('Purchase', backref='group_goods', lazy='dynamic')

    def __repr__(self):
        return '<GroupGoods %r>' % self.name

    @staticmethod
    def insert_default_group_goods():
        with open(current_app.config['MONEYKEEPER_DEFAULT_DATA'], 'r') as json_outfile:
            purchase_data = json.load(json_outfile)['group_goods']
            for purchase_obj in purchase_data:
                gg_in_db = GroupGoods.query.filter(GroupGoods.id==int(purchase_obj['id'])).first()
                if gg_in_db is None:
                    gg = GroupGoods(id=purchase_obj['id'],
                                    name=purchase_obj['name'],
                                    description=purchase_obj['description'],
                                    transaction_type_id=purchase_obj['transaction_type_id'])
                    db.session.add(gg)
            db.session.commit()


class Purchase(db.Model):
    __tablename__ = 'purchase'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255))
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), index=True)
    group_goods_id = db.Column(db.Integer, db.ForeignKey('group_goods.id'))
    priority_id = db.Column(db.Integer, db.ForeignKey('priority.id'))
    disabled = db.Column(db.Boolean, default=False)
    internal = db.Column(db.Boolean, default=False)
    account_id = db.Column(db.Integer, db.ForeignKey('accounts.id'))
    transactions = db.relationship('Transaction', backref='purchase', lazy='dynamic')
    loans = db.relationship('Loan', backref='purchase', lazy='dynamic')
    fonds = db.relationship('Fond', backref='purchase', lazy='dynamic')

    def disable(self):
        self.disabled = True
        db.session.add(self)

    def enable(self):
        self.disabled = False
        db.session.add(self)

    @staticmethod
    def insert_default_purchase():
        with open(current_app.config['MONEYKEEPER_DEFAULT_DATA'], 'r') as json_outfile:
            purchase_data = json.load(json_outfile)['purchase']
            for purchase_obj in purchase_data:
                p_in_db = Purchase.query.filter(Purchase.id==int(purchase_obj['id'])).first()
                if p_in_db is None:
                    p = Purchase(id=purchase_obj['id'],
                                 name=purchase_obj['name'],
                                 group_goods_id=purchase_obj['group_goods_id'],
                                 priority_id=purchase_obj['priority_id'])
                    db.session.add(p)
            db.session.commit()


class Priority(db.Model):
    __tablename__ = 'priority'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(30))
    score = db.Column(db.Integer)
    purchase = db.relationship('Purchase', backref='priority', lazy='dynamic')

    @staticmethod
    def insert_default_priority():
        with open(current_app.config['MONEYKEEPER_DEFAULT_DATA'], 'r') as json_outfile:
            purchase_data = json.load(json_outfile)['priority']
            for purchase_obj in purchase_data:
                prior = Priority(id=purchase_obj['id'],
                                 name=purchase_obj['name'],
                                 score=purchase_obj['score'])
                db.session.add(prior)
            db.session.commit()

    @staticmethod
    def get_max_priority_score():
        max_prior = Priority.query.order_by(desc(Priority.score)).first()
        return max_prior.score

    @staticmethod
    def get_high_priority():
        high_prior = Priority.query.filter(Priority.score == Priority.get_max_priority_score()).first()
        return high_prior

    @staticmethod
    def get_low_priority():
        low_prior = Priority.query.filter(Priority.score < Priority.get_max_priority_score())\
            .order_by(Priority.score)\
            .first()
        return low_prior
