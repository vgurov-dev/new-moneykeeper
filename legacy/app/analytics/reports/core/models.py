from ..utils import DateValidator
from ..exceptions import ParameterValidationError, QueryValidationError
from .config import ReportSettings
from typing import Optional
from abc import ABC, abstractmethod
from app.utils import CustomCalendar
from ..schema.models import DataDeepness


class ReportValidator(ABC):
    @staticmethod
    @abstractmethod
    def validate_object(obj: object) -> bool:
        raise NotImplementedError('Validating logic is not implemented')


class ReportParameters:
    year: int
    month: int
    limit: int

    def __init__(self, year, month, day=1, limit=12):
        self.year = year
        self.month = month
        self.day = day
        self.limit = limit
        self.__settings = ReportSettings()

        if not self.__validate():
            raise ParameterValidationError('Parameters are not correct')

    def __validate(self) -> bool:
        # Date checking
        try:
            c = CustomCalendar(self.year, self.month, self.day)
        except AttributeError:
            return False

        # Limit checking
        return self.limit <= self.__settings.MAX_LIMIT_PARAMETER

    def is_equal(self, p: object) -> bool:
        # Parameter validation
        if not ReportParameterValidator.validate_object(p):
            raise ParameterValidationError(f'Parameter with type {type(p)} is uncorrect')

        # Compare Logic
        is_eq = self.year == p.year and \
                self.month == p.month and \
                self.day == p.day

        return is_eq


class ReportQuery:
    __queryparameters: ReportParameters
    parse_dates: Optional[bool]

    def __init__(self, parameters, query_method, deepness=DataDeepness.MONTH, parse_dates=None):
        # Validation
        ReportParameterValidator.validate_object(parameters)

        # Assigning
        self.__queryparameters = parameters
        self.parse_dates = parse_dates
        self.deepness = deepness

        # Query method binding
        self.__query_object = query_method

    @property
    def query_object(self):
        return self.__query_object

    @query_object.setter
    def query_object(self, query_object):
        if query_object is None:
            raise QueryValidationError('Your instance must be not null')

    @property
    def query_parameters(self):
        return self.__queryparameters

    @query_parameters.setter
    def query_parameters(self, par: ReportParameters):
        if par is None:
            raise QueryValidationError('Your instance must be not null')

        if not self.__queryparameters.is_equal(par):
            self.__queryparameters = par

    def is_equal(self, rq) -> bool:
        # Query validation
        QueryValidator.validate_object(rq)

        # Comparing Logic
        is_eq = self.query_parameters.is_equal(rq.query_parameters) and \
                   (self.query_object == rq.query_object)

        return is_eq

    def get_object(self):
        # Month deep queries
        if self.deepness == DataDeepness.MONTH:
            return self.__query_object(self.__queryparameters.month, self.__queryparameters.year,
                                       self.__queryparameters.limit)

        # Day deep queries
        elif self.deepness == DataDeepness.DAY:
            return self.__query_object(self.__queryparameters.year, self.__queryparameters.month,
                                       self.__queryparameters.day, self.__queryparameters.limit)

        raise NotImplementedError(f'There is no data deepness {self.deepness}')


class ReportMetadata:
    name: str
    report_type: str

    def __init__(self, name, report_type=None):
        self.name = name
        self.report_type = report_type

    def to_dict(self) -> dict:
        return {
            'name': self.name,
            'report_type': self.report_type
        }


class ReportParameterValidator(ReportValidator):
    @staticmethod
    def validate_object(obj: object) -> bool:
        if isinstance(obj, ReportParameters):
            return True
        raise ParameterValidationError(f'Object with type {type(object)} is incorrect')


class QueryValidator(ReportValidator):
    @staticmethod
    def validate_object(obj: object) -> bool:
        if isinstance(obj, ReportQuery):
            return True
        raise QueryValidationError(f'Object with type {type(object)} is incorrect')

    @staticmethod
    def get_validated_object(obj) -> ReportQuery:
        if isinstance(obj, ReportQuery):
            return obj
        raise QueryValidationError(f'Object with type {type(object)} is incorrect')
