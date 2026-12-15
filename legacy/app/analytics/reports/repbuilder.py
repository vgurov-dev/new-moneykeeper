from . import ReportParameters, BaseReport, ReportQuery
from .core.models import ReportMetadata
from abc import ABC, abstractmethod
import pandas as pd
from .utils import ReportType, ReportName
from flask import current_app
import os
from datetime import datetime
import uuid


class AnalyticsUserReport(ABC):
    report_parameters: ReportParameters

    def __init__(self, u, report_parameters: ReportParameters, parse_dates=None, report_name=None, report_type=None):
        self.__user = u
        self.report_parameters = report_parameters
        self.query_method = None
        self._src_data = None
        self._agg_df = None
        self._report_metadata = None
        self.__parse_dates = parse_dates
        self._report_metadata = ReportMetadata(name=report_name,
                                               report_type=report_type)

    def _init_parameters(self):
        if self.query_method is None:
            raise NotImplementedError("Query link for user is empty")
        query = ReportQuery(self.report_parameters, self.__user.raw_trns_by_months,
                            parse_dates=self.__parse_dates)
        br = BaseReport(query)
        br.launch()

        self._src_df = br.data.dataframe
        self._change_source_data()

        try:
            self._transform_data()
        except KeyError:
            self._agg_df = pd.DataFrame()

        self._agg_df['Total'] = self._agg_df.sum(numeric_only=True, axis=1)

    @abstractmethod
    def _change_source_data(self):
        self._src_df.resample()

    @abstractmethod
    def _transform_data(self):
        pass

    def get_summary(self, format='df', **kwargs):
        if format == 'df':
            return self._agg_df
        elif format == 'html':
            return self.__to_html(**kwargs)
        elif format == 'excel':
            return self.__to_excel()

    def get_metadata(self) -> dict:
        return  self._report_metadata.to_dict()

    def __to_html(self, **kwargs):
        return self._agg_df.to_html(**kwargs)

    def __to_excel(self) -> tuple:
        base_dirname = current_app.config['MONEYKEEPER_DOWNLOAD_DIR']
        dirname = os.path.join(base_dirname, str(self.__user.id))
        try:
            os.mkdir(dirname)
        except FileExistsError:
            pass
        filename = f'{self._report_metadata.report_type}_{datetime.utcnow().strftime("%d%m%Y%H%M%S")}_{str(uuid.uuid4())}.xlsx'
        filedir = os.path.join(dirname, filename)
        self._agg_df.to_excel(filedir,
                              engine='openpyxl',
                              freeze_panes=(0, 1),
                              sheet_name='report',
                              merge_cells=False)
        return dirname, filename


class TrxGroupsReport(AnalyticsUserReport):
    def __init__(self, u, report_parameters: ReportParameters):
        super().__init__(u, report_parameters, 'trn_date',
                         report_name=ReportName.GROUP_REPORT,
                         report_type=ReportType.GROUP_REPORT)
        self.query_method = u.raw_trns_by_months
        self._init_parameters()

    def _change_source_data(self):
        pass

    def _transform_data(self):
        sapmled_agg_df = self._src_df = self._src_df.groupby("gg_name").resample('M', on='trn_date').sum()
        self._agg_df = sapmled_agg_df.pivot_table(index='gg_name', columns='trn_date',
                                                values='trn_value', aggfunc='sum', fill_value=0)


class TrxPurchaseReport(AnalyticsUserReport):
    def __init__(self, u, report_parameters: ReportParameters):
        super().__init__(u, report_parameters, 'trn_date',
                         report_name=ReportName.PURCHASE_REPORT,
                         report_type=ReportType.PURCHASE_REPORT)
        self.query_method = u.raw_trns_by_months
        self._init_parameters()

    def _change_source_data(self):
        pass

    def _transform_data(self):
        sapmled_agg_df = self._src_df = self._src_df.groupby(['gg_name', 'trn_purchase_name'])\
            .resample('M', on='trn_date').sum()
        self._agg_df = sapmled_agg_df.pivot_table(index=['gg_name', 'trn_purchase_name'],
                                                  columns='trn_date',
                                                  values='trn_value', aggfunc='sum', fill_value=0)
