from enum import Enum

# TODO: переписать на Pydantic
class DataDeepness(Enum):
    MONTH = 'month'
    DAY = 'day'


class ReportItemType(Enum):
    """Report item types"""
    FLAT_TABLE = 1
    BAR_CHART = 2
    LINE_CHART = 3


class ReportItemAggFunc(Enum):
    """Report item types"""
    MAX = 1
    MIN = 2
    SUM = 3
    COUNT = 4
    MEAN = 5
    MEDIAN = 6


class ReportGroupName(Enum):
    GROUP_GOODS = 1
    PURCHASE = 2


class ReportColNames:
    REPORT = ''


class ReportConfigMetadataSchema:
    """Report config metadata"""
    CONTENT = {
        "type": "object",
        "properties": {
            
        }
    }


class ReportItemCharSchema:
    """Report character description"""
    CONTENT = {
        "type": "object",
        "properties": {
            "groupName": {"enum": [e.value for e in list(ReportGroupName)]}
        }
    }


class ReportItemIndicatorSchema:
    """Report indicator description"""
    CONTENT = {
        "type": "object",
        "properties": {
            "itemId": None,
            "groupName": {"enum": [e.value for e in list(ReportGroupName)]},
            "aggFunc": {"enum": [e.value for e in list(ReportItemAggFunc)]}
        }
    }


class ReportConfigItemSchema:
    """Config of one report Item"""
    CONTENT = {
        "type": "object",
        "properties": {
            "itemType": {"enum": [e.value for e in list(ReportItemType)]},
            "x": ReportItemCharSchema.CONTENT,
            "y": ReportItemCharSchema.CONTENT,
            "data": ReportItemIndicatorSchema.CONTENT,
            "metadata": ReportConfigMetadataSchema.CONTENT
        }
    }


class ReportConfigSchema:
    """Main report config"""
    CONTENT = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "properties": {
            "configItems": {
                "type": "array",
                "items": ReportConfigItemSchema.CONTENT
            },
            "filterParameters": {
                "dataGroups": {
                    "type": "array",
                    "items": ReportConfigItemSchema.CONTENT
                }
            },
            "metadata": {
                "type": "string"
            }
        }
    }

    @classmethod
    def validate(cls):
        return None

    @classmethod
    def describe_input(cls):
        return None
