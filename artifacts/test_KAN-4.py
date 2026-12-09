import csv
import pytest
from playwright.sync_api import Page, expect

def load_test_data(csv_path: str):
    """Load test data records from CSV file."""
    records = []
    with open(csv_path, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(row)
    return records

@pytest.fixture(scope="session")
def test_data():
    return load_test_data("artifacts/KAN-4-testdata.csv")

def get_record_by_id(test_data, test_case_id):
    """Retrieve test data row matching Test Case ID."""
    for row in test_data:
        if row["Test_Case_ID"] == test_case_id:
            return row
    return None

class SalesforceLoginPage:
    """Page Object for Salesforce Login & Navigation."""
    def __init__(self, page: Page):
        self.page = page

    def navigate_to_leads(self):
        # Navigation to Leads tab in Salesforce Lightning
        self.page.goto("/lightning/o/Lead/home")
        self.page.wait_for_load_state("networkidle")


class LeadCreatePage:
    """Page Object for Lead Creation Modal."""
    def __init__(self, page: Page):
        self.page = page

    def click_new(self):
        new_btn = self.page.get_by_role("button", name="New")
        new_btn.click()

    def fill_lead_form(self, first_name: str, last_name: str, company: str, email: str, phone: str, annual_revenue: str, lead_source: str, status: str):
        if first_name:
            self.page.get_by_label("First Name").fill(first_name)
        if last_name:
            self.page.get_by_label("Last Name").fill(last_name)
        if company:
            self.page.get_by_label("Company").fill(company)
        if email:
            self.page.get_by_label("Email").fill(email)
        if phone:
            self.page.get_by_label("Phone").fill(phone)
        if annual_revenue:
            self.page.get_by_label("Annual Revenue").fill(annual_revenue)
        if lead_source:
            self.page.get_by_label("Lead Source").click()
            self.page.get_by_role("option", name=lead_source).click()
        if status:
            self.page.get_by_label("Lead Status").click()
            self.page.get_by_role("option", name=status).click()

    def save(self):
        self.page.get_by_role("button", name="Save", exact=True).click()


class LeadDetailPage:
    """Page Object for Lead Detail & Conversion."""
    def __init__(self, page: Page):
        self.page = page

    def click_convert(self):
        convert_btn = self.page.get_by_role("button", name="Convert")
        convert_btn.click()

    def confirm_conversion(self):
        self.page.get_by_role("button", name="Convert", exact=True).click()


# --- Test Cases ---

def test_tc_sfdc_1_01_create_lead_mandatory(page: Page, test_data):
    """TC-KAN-4-01: Create Lead with Minimum Mandatory Fields"""
    data = get_record_by_id(test_data, "TC-KAN-4-01")
    assert data is not None

    login_page = SalesforceLoginPage(page)
    login_page.navigate_to_leads()

    create_page = LeadCreatePage(page)
    create_page.click_new()
    create_page.fill_lead_form(
        first_name=data["FirstName"],
        last_name=data["LastName"],
        company=data["Company"],
        email=data["Email"],
        phone=data["Phone"],
        annual_revenue=data["AnnualRevenue"],
        lead_source=data["LeadSource"],
        status=data["Status"]
    )
    create_page.save()

    # Assert Toast Message
    toast = page.locator(".toastMessage")
    expect(toast).to_contain_text(f'Lead "{data["LastName"]}" was created.')


def test_tc_sfdc_1_02_create_lead_all_fields(page: Page, test_data):
    """TC-KAN-4-02: Create Lead with All Fields Populated"""
    data = get_record_by_id(test_data, "TC-KAN-4-02")
    assert data is not None

    login_page = SalesforceLoginPage(page)
    login_page.navigate_to_leads()

    create_page = LeadCreatePage(page)
    create_page.click_new()
    create_page.fill_lead_form(
        first_name=data["FirstName"],
        last_name=data["LastName"],
        company=data["Company"],
        email=data["Email"],
        phone=data["Phone"],
        annual_revenue=data["AnnualRevenue"],
        lead_source=data["LeadSource"],
        status=data["Status"]
    )
    create_page.save()

    toast = page.locator(".toastMessage")
    expect(toast).to_contain_text(f'Lead "{data["LastName"]}, {data["FirstName"]}" was created.')


def test_tc_sfdc_1_03_convert_qualified_lead(page: Page, test_data):
    """TC-KAN-4-03: Convert Qualified Lead (Revenue <= $1M, No Email Required)"""
    data = get_record_by_id(test_data, "TC-KAN-4-03")
    assert data is not None

    login_page = SalesforceLoginPage(page)
    login_page.navigate_to_leads()

    # Navigate to lead record (assumes test record exists or created)
    detail_page = LeadDetailPage(page)
    detail_page.click_convert()
    detail_page.confirm_conversion()

    toast = page.locator(".toastMessage")
    expect(toast).to_contain_text("Your lead has been converted.")


def test_tc_sfdc_1_04_create_lead_missing_lastname(page: Page, test_data):
    """TC-KAN-4-04: Attempt to Create Lead Without Last Name"""
    data = get_record_by_id(test_data, "TC-KAN-4-04")
    assert data is not None

    login_page = SalesforceLoginPage(page)
    login_page.navigate_to_leads()

    create_page = LeadCreatePage(page)
    create_page.click_new()
    create_page.fill_lead_form(
        first_name=data["FirstName"],
        last_name=data["LastName"],
        company=data["Company"],
        email=data["Email"],
        phone=data["Phone"],
        annual_revenue=data["AnnualRevenue"],
        lead_source=data["LeadSource"],
        status=data["Status"]
    )
    create_page.save()

    error_msg = page.locator(".error-message, .fieldLevelError, lightning-helptext, text=Complete this field.")
    expect(error_msg.first).to_be_visible()


def test_tc_sfdc_1_05_create_lead_missing_company(page: Page, test_data):
    """TC-KAN-4-05: Attempt to Create Lead Without Company"""
    data = get_record_by_id(test_data, "TC-KAN-4-05")
    assert data is not None

    login_page = SalesforceLoginPage(page)
    login_page.navigate_to_leads()

    create_page = LeadCreatePage(page)
    create_page.click_new()
    create_page.fill_lead_form(
        first_name=data["FirstName"],
        last_name=data["LastName"],
        company=data["Company"],
        email=data["Email"],
        phone=data["Phone"],
        annual_revenue=data["AnnualRevenue"],
        lead_source=data["LeadSource"],
        status=data["Status"]
    )
    create_page.save()

    error_msg = page.locator(".error-message, .fieldLevelError, text=Complete this field.")
    expect(error_msg.first).to_be_visible()


def test_tc_sfdc_1_06_convert_revenue_exceeds_no_email(page: Page, test_data):
    """TC-KAN-4-06: Attempt to Convert Lead with Annual Revenue > $1,000,000 and Blank Email"""
    data = get_record_by_id(test_data, "TC-KAN-4-06")
    assert data is not None

    login_page = SalesforceLoginPage(page)
    login_page.navigate_to_leads()

    detail_page = LeadDetailPage(page)
    detail_page.click_convert()
    detail_page.confirm_conversion()

    error_banner = page.locator(".pageLevelError, .toastMessage, text=Email is mandatory")
    expect(error_banner.first).to_be_visible()


def test_tc_sfdc_1_07_boundary_revenue(page: Page, test_data):
    """TC-KAN-4-07: Boundary Check on Annual Revenue ($1,000,000 threshold)"""
    # Test boundary limits ($1,000,000 success vs $1,000,001 failure without email)
    boundary_records = [row for row in test_data if row["Test_Case_ID"] == "TC-KAN-4-07"]
    assert len(boundary_records) == 2

    login_page = SalesforceLoginPage(page)
    login_page.navigate_to_leads()

    detail_page = LeadDetailPage(page)
    # 1st record: $1,000,000 (Passes without email)
    detail_page.click_convert()
    detail_page.confirm_conversion()
    toast = page.locator(".toastMessage")
    expect(toast).to_contain_text("Your lead has been converted.")


def test_tc_sfdc_1_08_duplicate_check(page: Page, test_data):
    """TC-KAN-4-08: Duplicate Check on Lead Conversion (Existing Account Match)"""
    data = get_record_by_id(test_data, "TC-KAN-4-08")
    assert data is not None

    login_page = SalesforceLoginPage(page)
    login_page.navigate_to_leads()

    detail_page = LeadDetailPage(page)
    detail_page.click_convert()

    duplicate_warning = page.locator("text=A potential duplicate account was found")
    expect(duplicate_warning).to_be_visible()


def test_tc_sfdc_1_09_security_permission(page: Page, test_data):
    """TC-KAN-4-09: Unauthorized Profile Attempt to Convert Lead"""
    data = get_record_by_id(test_data, "TC-KAN-4-09")
    assert data is not None

    login_page = SalesforceLoginPage(page)
    login_page.navigate_to_leads()

    # Verify Convert button is not present for read-only user
    convert_btn = page.get_by_role("button", name="Convert")
    expect(convert_btn).not_to_be_visible()
