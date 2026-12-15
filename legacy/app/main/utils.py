from flask_login import current_user
from .exceptions import SettingsEditTypeError, SettingsViewNotAllowed
from .forms import SettingsEditGroupsForm, SettingsEditPurchaseForm, SettingsEditPriorityForm
from .names import SettingsTypes, RusFieldNames, MainMsgClass
from app.models.users import TransactionType
from .. import db
from .exceptions import FormProcessingLogicError
from sqlalchemy.exc import IntegrityError
from app.models.purchases import GroupGoods, Purchase, Priority


class SettingsSet:
    """Allowed set of settings"""
    INCLUDE_LIST = (SettingsTypes.PRIORITY, SettingsTypes.PURCHASES, SettingsTypes.GROUP_GOODS)


class SettingsModuleConfig:
    """Settings module view configuration"""
    PARS = [
        {
            'description': RusFieldNames.GROUP_SETTINGS,
            'type': SettingsTypes.GROUP_GOODS
        },
        {
            'description': RusFieldNames.PURCHASE_SETTINGS,
            'type': SettingsTypes.PURCHASES
        },
        {
            'description': RusFieldNames.PRIORITY_SETTINGS,
            'type': SettingsTypes.PRIORITY
        }
    ]

    @staticmethod
    def get_module_by_type(type_name):
        res_obj = None
        for obj in SettingsModuleConfig.PARS:
            if type_name == obj['type']:
                return obj
        return res_obj


class SettingsViewData:
    """Class for configuring viewing of settings"""
    def __init__(self, type_name, description=None, page=1, per_page=30, error_out=False):
        # Reject query if type is unknown
        if type_name not in SettingsSet.INCLUDE_LIST:
            raise SettingsEditTypeError(MainMsgClass.EDIT_TYPE_ERROR)

        # Check required type in mapping
        self.type = type_name
        self.__bind_obj = SettingsModuleConfig.get_module_by_type(self.type)
        self.__column_map_obj = self.__get_model_by_type()

        # Reject query if setting is not settable
        if self.__bind_obj is None or self.__column_map is None:
            raise SettingsViewNotAllowed(MainMsgClass.VIEW_NOT_ALLOWED_ERROR)

        # Init parameters
        self.description = self.__init_desc(description)
        self.page = page
        self.per_page = per_page
        self.error_out = error_out
        self.__data = []
        self.headers = []
        self.result_fields = []
        self.__get_view_data()

    @property
    def __model_map(self):
        return  \
            {SettingsTypes.PURCHASES:
                 {'columns': None,
                  'data': current_user.get_purchases_lookup,
                  'exclude': ['id', 'priority_id', 'group_goods_id']},
             SettingsTypes.GROUP_GOODS:
                 {'columns': None,
                  'data': current_user.get_group_lookup,
                  'exclude': ['id', 'transaction_type_id']},
             SettingsTypes.PRIORITY:
                 {'columns': None,
                  'data': current_user.get_priorities_lookup,
                  'exclude': ['id']}
             }

    def __get_model_by_type(self):
        return self.__model_map.get(self.type)

    @property
    def __column_map(self):
        return {
            'name': RusFieldNames.NAME,
            'author': RusFieldNames.CREATOR,
            'group': RusFieldNames.GROUP_GOODS,
            'prior': RusFieldNames.PRIORITY,
            'trtype': RusFieldNames.TRX_TYPE
        }

    @property
    def pagination(self):
        """Final result of query"""
        return  self.__data.paginate(
            self.page,
            per_page=self.per_page,
            error_out=self.error_out
        )

    @property
    def result(self):
        return self.pagination.items

    def __get_result_fields(self, exclude_list) -> list:
        """List of fields for final result"""
        return [f for f in self.__data.statement.columns.keys() if f not in exclude_list]

    def __get_view_data(self):
        """Method for quering data from layer below"""
        self.__data = self.__get_data(self.__column_map_obj.get('data'))
        self.headers = self.__get_headers(self.__column_map_obj.get('exclude'))
        self.result_fields = self.__get_result_fields(self.__column_map_obj.get('exclude'))

    def __get_data(self, data_get_func):
        return data_get_func()

    def __get_col_name(self, name):
        """Get russian col name by local mapping (__column_map)"""
        r_col_name = self.__column_map.get(name)
        if r_col_name is None:
            return name
        return r_col_name

    def __get_headers(self, exclude_list):
        return [self.__get_col_name(f) for f in self.__data.statement.columns.keys() if f not in exclude_list]

    def __init_desc(self, desc):
        # if par desc was required for rewriting
        if desc is not None:
            return desc

        # Attempting to set default desc
        try:
            return self.__bind_obj['description']
        except KeyError:
            return None


class EditSettings:
    """Class for settings edit processing"""
    def __init__(self, type, row_id=None, delete=False):
        # Checking settings type
        if type not in SettingsSet.INCLUDE_LIST:
            raise SettingsEditTypeError(MainMsgClass.EDIT_TYPE_ERROR)
        self.type = type
        self.__item_id = row_id
        self.delete = delete

        # Binding form logic
        self.__form_logic = SettingsFormLogic(self.type, self.__item_id, self.delete)

    @property
    def form(self):
        return self.__form_logic.structure

    @property
    def form_fields(self):
        return self.__form_logic.fields

    @property
    def is_form_processed(self):
        return  self.__form_logic.written

    @property
    def item_id(self):
        return self.__item_id

    def process_input_data(self):
        if self.form.validate_on_submit():
            self.__form_logic.write(self.form)
        self.__form_logic.read(self.form, self.__item_id)


class SettingsFormLogic:
    """Class for executing form logic"""
    def __init__(self, type, item_id=None, delete=False):
        # Init pars
        self.type=type
        self.__item_id = item_id

        # Get form and proc methods
        if not delete:
            self.structure = self.__define_form()
            self.fields = self.__get_fields()
            self.write = self.__get_write_method()
            self.read = self.__get_read_method()
        else:
            self.structure = None
            self.fields = None
            self.write = None
            self.read = None
            self.delete = self.__get_delete_method()
        self.written = False

        # Adding and editing logic
        if not delete:
            self.__form_processing()

        # Delete Logic
        if delete:
            self.__delete_data()

    @property
    def __form_mapping(self):
        """Forms configuration"""
        return {
            SettingsTypes.PURCHASES:
                {'form': SettingsEditPurchaseForm,
                 'form_fields': ['name', 'group_goods' ,'priority'],
                 'write_logic': FormLogicMethods.set_purchase_data,
                 'read_logic': FormLogicMethods.get_purchase_data,
                 'delete_logic': FormLogicMethods.remove_purchase_data},
            SettingsTypes.GROUP_GOODS:
                {'form': SettingsEditGroupsForm,
                 'form_fields': ['name', 'tr_type', 'description'],
                 'write_logic': FormLogicMethods.set_goods_data,
                 'read_logic': FormLogicMethods.get_goods_data,
                 'delete_logic': FormLogicMethods.remove_goods_data},
            SettingsTypes.PRIORITY:
                {'form': SettingsEditPriorityForm,
                 'form_fields': ['name', 'score'],
                 'write_logic': FormLogicMethods.set_priority_data,
                 'read_logic': FormLogicMethods.get_priority_data,
                 'delete_logic': FormLogicMethods.remove_priority_data}
        }

    def __form_processing(self):
        # Form processing
        if self.structure.validate_on_submit():
            self.write(self.structure, self.__item_id)
            self.written = True
        if self.__item_id is not None:
            self.read(self.structure, self.__item_id)

    def __delete_data(self):
        # Data removing
        self.delete(self.__item_id)
        self.written = True

    def __get_form_obj(self):
        form_obj = self.__form_mapping.get(self.type)
        if form_obj is None:
            raise SettingsViewNotAllowed(MainMsgClass.VIEW_NOT_ALLOWED_ERROR)
        return form_obj

    def __define_form(self):
        form_obj = self.__get_form_obj()
        if form_obj is None:
            raise SettingsViewNotAllowed(MainMsgClass.VIEW_NOT_ALLOWED_ERROR)
        return form_obj['form']()

    def __get_write_method(self):
        form_obj = self.__get_form_obj()
        return form_obj['write_logic']

    def __get_read_method(self):
        form_obj = self.__get_form_obj()
        return form_obj['read_logic']

    def __get_delete_method(self):
        form_obj = self.__get_form_obj()
        return form_obj['delete_logic']

    def __get_fields(self):
        form_obj = self.__get_form_obj()
        return form_obj['form_fields']


class FormLogicMethods:
    """Class for defining form processing"""
    @staticmethod
    def get_purchase_data(form, row_id):
        # Getting row by id from view
        p = current_user.get_purchases_lookup().filter(Purchase.id == row_id).first()
        if p is None:
            raise FormProcessingLogicError(MainMsgClass.FORM_PROCESSING_ERROR)

        # Assign values to form fields
        form.name.data = p.name
        form.group_goods.data = p.group_goods_id
        form.priority.data = p.priority_id

    @staticmethod
    def set_purchase_data(form, row_id=None):
        if row_id is not None:
            # Edit row
            # Purchases getting
            p = current_user.get_purchases_lookup().filter(Purchase.id == row_id).first()
            if p is None:
                raise FormProcessingLogicError(MainMsgClass.FORM_PROCESSING_ERROR)
            p = Purchase.query.get(row_id)
        else:
            # Adding new item
            p = Purchase(name=form.name.data, creator=current_user)

        # Group and Priors getting and checking
        g = current_user.get_group_lookup().filter(GroupGoods.id == form.group_goods.data).first()
        pr = current_user.get_priorities_lookup().filter(Priority.id == form.priority.data).first()
        if g is None or pr is None:
            raise FormProcessingLogicError(MainMsgClass.FORM_PROCESSING_ERROR)

        # Assigning values to purchase
        p.name = form.name.data
        p.priority_id = pr.id
        p.group_goods_id = g.id

        # Trying to commit changes
        try:
            db.session.add(p)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise FormProcessingLogicError(MainMsgClass.FORM_CHANGES_ERROR)

    @staticmethod
    def remove_purchase_data(row_id):
        # Get purchase data and valid for removing
        p = current_user.get_purchases_lookup().filter(Purchase.id == row_id).first()
        if p is None:
            raise FormProcessingLogicError(MainMsgClass.FORM_PROCESSING_ERROR)
        p = Purchase.query.get(row_id)

        # Trying to commit changes
        try:
            db.session.delete(p)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise FormProcessingLogicError(MainMsgClass.ROW_DELETE_ERROR)

    @staticmethod
    def get_priority_data(form, row_id):
        p = current_user.get_priorities_lookup().filter(Priority.id == row_id).first()
        form.name.data = p.name
        form.score.data = p.score

    @staticmethod
    def set_priority_data(form, row_id=None):
        if row_id is not None:
            # Edit row
            # Priors getting
            pr = current_user.get_priorities_lookup().filter(Priority.id == row_id).first()
            if pr is None:
                raise FormProcessingLogicError(MainMsgClass.FORM_PROCESSING_ERROR)
            pr = Priority.query.get(row_id)
        else:
            # Adding new item
            pr = Priority(name=form.name.data)

        # Assigning values to purchase
        pr.name = form.name.data
        pr.score = form.score.data

        # Trying to commit changes
        try:
            db.session.add(pr)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise FormProcessingLogicError(MainMsgClass.FORM_CHANGES_ERROR)

    @staticmethod
    def remove_priority_data(row_id):
        pr = current_user.get_priorities_lookup().filter(Priority.id == row_id).first()
        if pr is None:
            raise FormProcessingLogicError(MainMsgClass.FORM_PROCESSING_ERROR)
        pr = Priority.query.get(row_id)

        # Trying to commit changes
        try:
            db.session.delete(pr)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise FormProcessingLogicError(MainMsgClass.ROW_DELETE_ERROR)


    @staticmethod
    def get_goods_data(form, row_id):
        g = current_user.get_group_lookup(desc=True).filter(GroupGoods.id == row_id).first()
        form.name.data = g.name
        form.tr_type.data = g.transaction_type_id
        form.description.data = g.description

    @staticmethod
    def set_goods_data(form, row_id=None):
        if row_id is not None:
            # Edit row
            # Group goods getting
            g = current_user.get_group_lookup().filter(GroupGoods.id == row_id).first()
            if g is None:
                raise FormProcessingLogicError(MainMsgClass.FORM_PROCESSING_ERROR)
            g = GroupGoods.query.get(row_id)
        else:
            # Adding new item
            g = GroupGoods(name=form.name.data, creator=current_user)

        # TrType getting and checking
        tr = current_user.get_tr_type_lookup().filter(TransactionType.id == form.tr_type.data).first()
        if tr is None:
            raise FormProcessingLogicError(MainMsgClass.FORM_PROCESSING_ERROR)

        # Assigning values to purchase
        g.name = form.name.data
        g.transaction_type_id = tr.id
        g.description = form.description.data

        # Trying to commit changes
        try:
            db.session.add(g)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise FormProcessingLogicError(MainMsgClass.FORM_CHANGES_ERROR)

    @staticmethod
    def remove_goods_data(row_id):
        # Removing group goods data
        g = current_user.get_group_lookup().filter(GroupGoods.id == row_id).first()
        if g is None:
            raise FormProcessingLogicError(MainMsgClass.FORM_PROCESSING_ERROR)
        g = GroupGoods.query.get(row_id)

        # Trying to commit changes
        try:
            db.session.delete(g)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise FormProcessingLogicError(MainMsgClass.ROW_DELETE_ERROR)


