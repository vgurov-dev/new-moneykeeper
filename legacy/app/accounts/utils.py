class AccountHelper:
    prefix_name = 'Счет для '

class LoanHepler:
    purchase_prefix_name = 'Для долга '


class AccountUtils:
    @staticmethod
    def disable_account(ctx):
        try:
            pur = ctx.purchase
        except:
            raise AttributeError('Invalid object - I can\'t disable account')
        if ctx.purchase is not None:
            pur.disable()

    @staticmethod
    def disable_purchase(ctx):
        try:
            acc = ctx.account
        except:
            raise AttributeError('Invalid object - I can\'t disable purchase')

        if acc is not None:
            acc.set_closed()
