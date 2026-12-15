from app.models.users import User, Purchase
from app.models.transactions import Transaction, TransactionType
from faker import Faker
from app import db
from random import random, randint
from sqlalchemy.exc import IntegrityError


def users(count=1):
    i = 0
    while count > i:
        fake = Faker('ru_RU')
        u = User(email=fake.email(),
                 username=fake.user_name(),
                 password='password',
                 confirmed=True,
                 first_name=fake.first_name(),
                 last_name=fake.last_name(),
                 location=fake.city_name(),
                 about_me=fake.job())
        db.session.add(u)
        i += 1
    try:
        db.session.commit()
        i += 1
    except IntegrityError:
        db.session.rollback()


def transactions(count=100):
    import datetime

    fake = Faker()
    user_count = User.query.count()
    p_count = Purchase.query.count()
    for i in range(count):
        u = User.query.offset(randint(0, user_count - 1)).first()
        p = Purchase.query.offset(randint(0, p_count - 1)).first()
        if p.group_goods.transaction_type_id == 2:
            t = Transaction(transaction_date=fake.date_between_dates(date_start=datetime.date(2021, 2, 1),
                                                                     date_end=datetime.datetime.utcnow().date()),
                            value=random()*-1000,
                            purchase=p,
                            creator=u)
        else:
            t = Transaction(transaction_date=fake.date_between_dates(date_start=datetime.date(2021, 2, 1),
                                                                     date_end=datetime.datetime.utcnow().date()),
                            value=random()*1000,
                            purchase=p,
                            creator=u)
        db.session.add(t)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()

