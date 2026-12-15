from ..core.models import ReportQuery
from ..core.config import ReportConfig
from .models import QueryValidator
from typing import Any
import pandas as pd


class BaseReportData:
    _df: pd.DataFrame
    _query: ReportQuery
    _connection: Any

    def __init__(self, query: ReportQuery, connection: Any):
        self._query = QueryValidator.get_validated_object(query)
        self._connection = connection

    @property
    def dataframe(self):
        return self._df

    def to_json(self):
        return self._df.to_json()

    def read_sql_data(self):
        self._df = pd.read_sql(self._query.get_object(),
                               con=self._connection,
                               parse_dates=self._query.parse_dates)
        return self


class BaseReport:
    config: ReportConfig
    _query: ReportQuery
    data: BaseReportData
    __is_launched: bool = False

    def __init__(self, query: ReportQuery):
        self._config = ReportConfig()
        self._query = query
        self.__is_launched = False


    @property
    def query(self):
        return self._query

    @query.setter
    def query(self, q: ReportQuery):
        if not self._query.is_equal(q) and self.__is_launched:
            self._query = q
            self.__check_updates()

    def _collect_data(self):
        brd = BaseReportData(connection=self._config.connection,
                             query=self._query)
        self.data = brd.read_sql_data()

    def __check_updates(self):
        self._collect_data()

    def launch(self):
        self._collect_data()
        self.__is_launched = True
