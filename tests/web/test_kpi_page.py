import pytest
import allure

from pages.web.kpi_page import KPIPage, MonthlyChart
from pages.web.login_page import LoginPage


@allure.epic("KPI Page")
@allure.feature("KPI Monthly")
class TestKPIPage:
    @allure.story("Successful access — all users")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.smoke
    @pytest.mark.web
    def test_access_kpi_success(self, browser, user):
        """
        Parametrized: chạy với từng user truyền vào CLI.
        Mỗi user = 1 test case riêng trong Allure report.
        """
        login_page = LoginPage()
        home = login_page.navigate().login(user)
        kpi_page = home.verify_loaded().go_to_section("KPIs").go_to_section("KPI", page=KPIPage).verify_loaded()

        kpi_page.verify_kpi_monthly_chart_loaded(chart_name=MonthlyChart.IWE)
        kpi_page.verify_kpi_monthly_chart_loaded(chart_name=MonthlyChart.ER)
        kpi_page.verify_kpi_monthly_chart_loaded(chart_name=MonthlyChart.VTR)
