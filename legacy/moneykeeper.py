import os
from app import create_app, db
from flask_migrate import Migrate
from app.models.users import User, Role, Permission
from app.models.accounts import Account, Loan, Fond
from app.models.transactions import Transaction, TransactionType
from app.models.purchases import GroupGoods, Purchase
import click

app = create_app(os.environ.get('FLASK_CONFIG') or 'default')
migrate = Migrate(app, db)


@app.shell_context_processor
def make_shell_context():
    return dict(db=db, User=User, Role=Role, Transaction=Transaction, TransactionType=TransactionType,
                Permission=Permission, GroupGoods=GroupGoods, Purchase=Purchase,
                Account=Account, Loan=Loan, Fond=Fond)


@app.cli.command()
@click.argument('test_names', nargs=-1)
def test(test_names):
    """Run the unit tests"""
    import unittest
    if test_names:
        tests = unittest.TestLoader().loadTestsFromNames(test_names)
    else:
        tests = unittest.TestLoader().discover('tests')
    unittest.TextTestRunner(verbosity=2).run(tests)


@app.template_filter()
def getfromnparr(v):
    from numpy import inf, nan
    try:
        val = v.values[0]
        if val == inf or val == nan:
            return 0
        return val
    except:
        return 0
