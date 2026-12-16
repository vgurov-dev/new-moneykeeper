'''
    Text names, descriptions, messages, links of main blueprint
'''

class RusFieldNames:
    """Russian field names"""
    NAME = 'Наименование'
    DESC = 'Описание'
    CREATOR = 'Cоздал'
    GROUP_GOODS = 'Группа'
    PRIORITY = 'Приоритет'
    SAVE = 'Сохранить'
    GROUP_SETTINGS = 'Настройка групп'
    PURCHASE_SETTINGS = 'Настройка позиций'
    PRIORITY_SETTINGS = 'Настройка приоритетов'
    TRX_TYPE = 'Тип транзакции'


class MainMsgClass:
    """Class for storing messages of main blueprint"""
    CHOOSE_SETTING_WARNING = 'Выберите необхоидую настройку'
    EDIT_TYPE_ERROR = 'Type of setting does not exist'
    VIEW_NOT_ALLOWED_ERROR = 'View of current type is not allowed'
    FORM_PROCESSING_ERROR = 'Object for changing not found'
    FORM_CHANGES_ERROR = 'Form processing is not succesful'
    CHANGES_SAVED_INFO = 'Изменения сохранены'
    ROW_ADDED_INFO = 'Данные добавлены'
    ROW_DELETE_ERROR = 'Data deleting is not susccesful'
    ROW_DELETE_INFO = 'Данные удалены'


class MainTemplates:
    """Templates of main blueprint"""
    SETTINGS_BASE_TEMPLATE = 'settings/settings.html'
    SETTINGS_TABLE_TEMPLATE = 'settings/table_view.html'
    SETTINGS_CARD_TEMPLATE = 'settings/card.html'


class SettingsTypes:
    """Setting type names"""
    PRIORITY = 'priorities'
    GROUP_GOODS = 'groups'
    PURCHASES = 'purchases'
