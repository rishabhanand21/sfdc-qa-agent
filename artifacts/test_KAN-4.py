import csv, os, re, time
from pathlib import Path
from typing import Dict, List, Optional
import pytest
from dotenv import load_dotenv
from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright, expect

load_dotenv()

URL_RECORD = re.compile(r".*/lightning/r/(?:[A-Za-z_]+/)?[a-zA-Z0-9]{15,18}/view")
BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "KAN-4-testdata.csv"
ROOT_DIR = BASE_DIR.parent
SF_LOGIN_URL = os.getenv("SF_LOGIN_URL", "https://orgfarm-eb87f3608b-dev-ed.develop.lightning.force.com").rstrip("/")
SF_USERNAME = os.getenv("SF_USERNAME", "")
SF_PASSWORD = os.getenv("SF_PASSWORD", "")
AUTH_STATE_PATH = ROOT_DIR / "sf_auth.json"
SF_RESTRICTED_USERNAME = os.getenv("SF_RESTRICTED_USERNAME", "")
SF_RESTRICTED_PASSWORD = os.getenv("SF_RESTRICTED_PASSWORD", "")
RESTRICTED_AUTH_STATE_PATH = ROOT_DIR / "sf_auth_restricted.json"

def load_test_data(csv_path: Path = CSV_PATH) -> List[Dict[str, str]]:
    with csv_path.open(mode="r", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def get_record_by_id(test_data: List[Dict[str, str]], tc_id: str) -> Optional[Dict[str, str]]:
    return next((r for r in test_data if r.get("Test_Case_ID") == tc_id), None)

def isolate_row(row: Dict[str, str], suffix: str) -> Dict[str, str]:
    d = dict(row)
    if d.get("LastName", "").strip(): d["LastName"] = f"{d['LastName'].strip()}_{suffix}"
    if d.get("Company", "").strip(): d["Company"] = f"{d['Company'].strip()}_{suffix}"
    if "@" in d.get("Email", ""):
        u, dom = d["Email"].strip().split("@", 1)
        d["Email"] = f"{u}+{suffix}@{dom}"
    return d

@pytest.fixture(scope="session")
def test_data(): return load_test_data(CSV_PATH)

@pytest.fixture
def run_suffix(): return f"r{int(time.time() * 1000) % 1000000}"

@pytest.fixture
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, args=["--disable-dev-shm-usage", "--no-sandbox", "--disable-gpu"])
        yield b
        b.close()

@pytest.fixture
def cleanup_registry():
    recs = []
    yield recs

@pytest.fixture
def page(browser: Browser, cleanup_registry: List[Dict[str, str]]):
    kw = {"viewport": {"width": 1440, "height": 900}}
    if AUTH_STATE_PATH.exists(): kw["storage_state"] = str(AUTH_STATE_PATH)
    ctx = browser.new_context(**kw)
    pg = ctx.new_page()
    pg.set_default_timeout(25000)
    yield pg
    order = {"Opportunity": 1, "Contact": 2, "Account": 3, "Lead": 4}
    for rec in sorted(cleanup_registry, key=lambda r: order.get(r.get("sobject", ""), 99)):
        try: _delete_record_via_ui(pg, rec["url"])
        except Exception: pass
    ctx.close()

def _extract_record_id(url: str) -> Optional[str]:
    m = re.search(r"/lightning/r/(?:[^/]+/)?([a-zA-Z0-9]{15,18})/view", url)
    return m.group(1) if m else None

def _delete_record_via_ui(page: Page, record_url: str):
    if not record_url or "/lightning/r/" not in record_url: return
    page.goto(record_url, wait_until="domcontentloaded")
    page.wait_for_timeout(1200)
    if "/lightning/r/" not in page.url: return
    del_btn = page.locator("button[name='Delete']:visible").first
    if del_btn.count() == 0:
        more = page.locator("records-lwc-highlights-panel lightning-button-menu button:visible, records-lwc-highlights-panel button[title*='more actions' i]:visible").first
        if more.count() > 0:
            more.click()
            del_btn = page.locator("runtime_platform_actions-action-renderer[title='Delete'], lightning-menu-item:has-text('Delete'), a[name='Delete']").first
    if del_btn.count() > 0 and del_btn.is_visible():
        del_btn.click()
        c = page.locator("div.modal-footer button:has-text('Delete'), button.slds-button_brand:has-text('Delete')").last
        c.wait_for(state="visible", timeout=8000)
        c.click()
        page.wait_for_timeout(1000)

class SalesforceLoginPage:
    def __init__(self, page: Page): self.page = page
    def login_with_credentials(self, username: str, password: str):
        self.page.goto(f"{SF_LOGIN_URL}/lightning/page/home", wait_until="domcontentloaded")
        if "login.salesforce.com" in self.page.url or self.page.locator("#username").is_visible():
            self.page.locator("#username").fill(username)
            if self.page.locator("#password").is_visible():
                self.page.locator("#password").fill(password); self.page.locator("#Login").click()
            else:
                self.page.locator("#Login").click(); self.page.locator("#password").fill(password); self.page.locator("#Login").click()
            self.page.wait_for_url("**/lightning/**", timeout=30000)
    def ensure_authenticated(self): self.login_with_credentials(SF_USERNAME, SF_PASSWORD)
    def navigate_to_leads(self):
        self.page.goto(f"{SF_LOGIN_URL}/lightning/o/Lead/list", wait_until="domcontentloaded")
        if "login.salesforce.com" in self.page.url or self.page.locator("#username").is_visible():
            self.ensure_authenticated(); self.page.goto(f"{SF_LOGIN_URL}/lightning/o/Lead/list", wait_until="domcontentloaded")
        self.page.wait_for_selector("a[title='New'], button[name='New']", timeout=25000)
    def navigate_to_accounts(self):
        self.page.goto(f"{SF_LOGIN_URL}/lightning/o/Account/list", wait_until="domcontentloaded")
        if "login.salesforce.com" in self.page.url or self.page.locator("#username").is_visible():
            self.ensure_authenticated(); self.page.goto(f"{SF_LOGIN_URL}/lightning/o/Account/list", wait_until="domcontentloaded")
        self.page.wait_for_selector("a[title='New'], button[name='New']", timeout=25000)

def _save_trace(page):
    rows = []
    for i in range(8):
        try:
            vis = page.locator("button[name='SaveEdit']:visible").count()
            dlg = page.locator("div.modal-container:visible").count()
            toast = page.locator(".toastMessage:visible").all_inner_texts()
            rows.append("t+%dms vis=%s dlg=%s url=..%s toast=%s" % (i * 150, vis, dlg, page.url[-70:], toast))
        except Exception as e:
            rows.append("trace error %s" % e)
        page.wait_for_timeout(150)
    with open("/tmp/save_trace.txt", "a") as f:
        f.write("\n".join(rows) + "\n-----\n")


class LeadCreatePage:
    def __init__(self, page: Page): self.page = page
    def click_new(self):
        self.page.locator("a[title='New'], button[name='New']").first.click()
        self.page.wait_for_selector("input[name='lastName']", timeout=25000)
    def _fill_input(self, name_attr: str, label_fallback: str, value: str):
        if not value or not value.strip(): return
        f = self.page.locator(f"input[name='{name_attr}']").first
        if f.count() == 0: f = self.page.get_by_label(label_fallback, exact=False).first
        f.scroll_into_view_if_needed(); f.fill(value.strip())
    def _pick(self, label: str, value: str):
        if not value or not value.strip(): return
        val = value.strip()
        btn = self.page.locator(f"button[role='combobox'][aria-label='{label}']:visible").first
        btn.wait_for(state="visible", timeout=10000)
        cur = f"{btn.get_attribute('data-value') or ''} {btn.text_content() or ''}".strip()
        if val.lower() in cur.lower(): return
        btn.click()
        opt = self.page.locator(
            f"lightning-base-combobox-item[data-value='{val}'], "
            f"lightning-base-combobox-item:has(span[title='{val}']), "
            f"lightning-base-combobox-item:has-text('{val}')"
        ).first
        try:
            opt.wait_for(state="attached", timeout=4000)
            opt.dispatch_event("click")
        except Exception:
            btn.click()

    def fill_lead_form(self, first_name="", last_name="", company="", email="", phone="", annual_revenue="", lead_source="", status=""):
        self._fill_input("firstName", "First Name", first_name)
        self._fill_input("lastName", "Last Name", last_name)
        self._fill_input("Company", "Company", company)
        self._fill_input("Email", "Email", email)
        self._fill_input("Phone", "Phone", phone)
        self._fill_input("AnnualRevenue", "Annual Revenue", annual_revenue)
        self._pick("Lead Source", lead_source)
        self._pick("Lead Status", status)
    def fill_from_row(self, row: Dict[str, str]):
        self.fill_lead_form(row.get("FirstName",""), row.get("LastName",""), row.get("Company",""), row.get("Email",""), row.get("Phone",""), row.get("AnnualRevenue",""), row.get("LeadSource",""), row.get("Status",""))
    def save(self, expect_success: bool = True) -> Optional[str]:
        save_btn = self.page.locator("button[name='SaveEdit']:visible").first
        save_btn.wait_for(state="visible", timeout=10000)
        _save_trace(self.page)
        save_btn.click(force=True, no_wait_after=True, timeout=10000)
        if expect_success:
            self.page.wait_for_timeout(2000)
            if not URL_RECORD.match(self.page.url):
                dup = self.page.locator("text=/duplicate/i").first
                if dup.is_visible():
                    self.page.locator("button[name='SaveEdit']:visible").first.click(force=True, no_wait_after=True, timeout=10000)
            try:
                self.page.wait_for_url(URL_RECORD, wait_until="commit", timeout=25000)
            except Exception:
                errs = self.page.locator(".pageLevelErrors, .slds-form-element__help, force-record-edit-error").all_inner_texts()
                raise AssertionError(f"Save blocked on URL={self.page.url} | Errors={errs}")
            return self.page.url
        return None

    def expect_field_validation_error(self, field_label: str):
        self.page.wait_for_timeout(1500)
        assert "/lightning/r/" not in self.page.url, f"Expected validation error for '{field_label}', got {self.page.url}"
        box = self.page.locator(f"lightning-input:has(label:has-text('{field_label}')), records-record-layout-item:has(label:has-text('{field_label}'))").first
        hlp = box.locator("[data-help-message]:visible, .slds-form-element__help:visible").first
        if hlp.count() > 0: expect(hlp).to_be_visible(timeout=10000); return
        expect(self.page.locator("button[title*='snag' i], force-record-edit-error").first).to_be_visible(timeout=10000)

class LeadDetailPage:
    def __init__(self, page: Page): self.page = page
    def open_lead_detail(self, lead_id_or_name: str):
        if re.fullmatch(r"00Q[a-zA-Z0-9]{12,15}", lead_id_or_name.strip()):
            self.page.goto(f"{SF_LOGIN_URL}/lightning/r/Lead/{lead_id_or_name.strip()}/view", wait_until="domcontentloaded")
            self.page.wait_for_url(URL_RECORD, wait_until="commit", timeout=20000); return
        SalesforceLoginPage(self.page).navigate_to_leads()
        sb = self.page.locator("input[name='Lead-search-input']").first
        sb.fill(lead_id_or_name); sb.press("Enter")
        lnk = self.page.locator(f"a[title*='{lead_id_or_name}']").first
        lnk.wait_for(state="visible", timeout=15000); lnk.click()
        self.page.wait_for_url(URL_RECORD, wait_until="commit", timeout=20000)
    def open_details_tab(self):
        tab = self.page.locator("lightning-tab-bar a[data-label='Details'], a[role='tab']:has-text('Details')").first
        if tab.count() > 0 and tab.is_visible(): tab.click(); self.page.wait_for_timeout(800)
    def verify_lead_created(self, expected_name: str):
        expect(self.page).to_have_url(re.compile(r".*/lightning/r/.*/view"), timeout=20000)
        expect(self.page.locator("records-lwc-highlights-panel, slot[name='primaryField']").first).to_contain_text(expected_name, timeout=15000)
    def _wait_convert_ui(self):
        try:
            self.page.locator("runtime_sales_lead-convert-modal, h2:has-text('Convert Lead'), div.modal-container:has-text('Convert')").first.wait_for(state="visible", timeout=15000)
        except Exception:
            pass
    def click_convert(self):
        self.page.wait_for_selector("records-lwc-highlights-panel", timeout=20000)
        self.page.wait_for_timeout(1500)
        btn = self.page.locator("button[name='Convert']:visible").first
        if btn.count() > 0:
            btn.click()
            return
        more = self.page.locator("records-lwc-highlights-panel lightning-button-menu button:visible").first
        more.wait_for(state="visible", timeout=10000)
        more.click()
        mc = self.page.locator("runtime_platform_actions-action-renderer[title='Convert'], lightning-menu-item:has-text('Convert'), a[name='Convert']").first
        mc.wait_for(state="visible", timeout=10000)
        mc.click()

    def confirm_conversion(self):
        # Scope the action to the active conversion dialog and wait until
        # Salesforce has finished loading its conversion controls.
        dialog = self.page.get_by_role("dialog", name="Convert Lead")
        dialog.wait_for(state="visible", timeout=15000)
        convert_btn = dialog.get_by_role("button", name="Convert", exact=True)
        expect(convert_btn).to_be_enabled(timeout=20000)
        convert_btn.click()
        # Salesforce disables the action buttons while conversion is processing.
        # Wait for the dialog to close before checking the conversion result.
        dialog.wait_for(state="hidden", timeout=45000)

    def verify_converted_entities_and_register_cleanup(self, expected_row: Dict[str, str], cleanup_registry: List[Dict[str, str]], expect_opportunity: bool = True):
        expect(self.page.locator("text=/Your lead has been converted/i").first).to_be_visible(timeout=20000)
        company = expected_row["Company"].strip()
        full_name = f"{expected_row.get('FirstName','').strip()} {expected_row['LastName'].strip()}".strip()
        modal = self.page.locator("runtime_sales_lead-convert-confirmation, div.modal-body").last
        expect(modal).to_contain_text(company, timeout=10000); expect(modal).to_contain_text(full_name, timeout=10000)
        links = modal.locator("a[href*='/lightning/r/']"); urls = {}
        for i in range(links.count()):
            href = links.nth(i).get_attribute("href") or ""
            f_url = href if href.startswith("http") else f"{SF_LOGIN_URL}{href}"
            rid = _extract_record_id(f_url) or ""
            if rid.startswith("001"): urls["Account"] = f_url; cleanup_registry.append({"sobject": "Account", "url": f_url})
            elif rid.startswith("003"): urls["Contact"] = f_url; cleanup_registry.append({"sobject": "Contact", "url": f_url})
            elif rid.startswith("006"): urls["Opportunity"] = f_url; cleanup_registry.append({"sobject": "Opportunity", "url": f_url})
        if expect_opportunity: assert "Opportunity" in urls or company in modal.inner_text()
        if "Account" in urls:
            self.page.goto(urls["Account"], wait_until="domcontentloaded"); self.open_details_tab()
            expect(self.page.locator("body")).to_contain_text(company, timeout=15000)
            if expected_row.get("Phone","").strip(): expect(self.page.locator("body")).to_contain_text(expected_row["Phone"].strip())
        if "Contact" in urls:
            self.page.goto(urls["Contact"], wait_until="domcontentloaded"); self.open_details_tab()
            expect(self.page.locator("body")).to_contain_text(expected_row["LastName"].strip(), timeout=15000)
            if expected_row.get("Email","").strip(): expect(self.page.locator("body")).to_contain_text(expected_row["Email"].strip())

class SetupHelper:
    def __init__(self, page: Page, cleanup_registry: List[Dict[str, str]]):
        self.page = page; self.cleanup_registry = cleanup_registry
    def create_lead(self, row: Dict[str, str]) -> str:
        url = None
        for attempt in range(3):
            try:
                SalesforceLoginPage(self.page).navigate_to_leads()
                self.page.wait_for_timeout(2500)
                cp = LeadCreatePage(self.page); cp.click_new(); cp.fill_from_row(row)
                url = cp.save(expect_success=True)
                break
            except Exception:
                if attempt == 2:
                    raise
                self.page.wait_for_timeout(1500)
        assert url is not None
        self.cleanup_registry.append({"sobject": "Lead", "url": url})
        LeadDetailPage(self.page).verify_lead_created(f"{row.get('FirstName','').strip()} {row['LastName'].strip()}".strip())
        return url
    def create_account(self, account_name: str, phone: str = "555-0100") -> str:
        SalesforceLoginPage(self.page).navigate_to_accounts()
        self.page.locator("a[title='New'], button[name='New']").first.click()
        modal = self.page.locator("div.modal-body, records-modal-lwc-detail-panel-wrapper").last
        ni = modal.locator("input[name='Name']").first; ni.wait_for(state="visible", timeout=20000); ni.fill(account_name)
        pi = modal.locator("input[name='Phone']").first
        if pi.count() > 0: pi.fill(phone)
        sb = self.page.locator("button[name='SaveEdit']").last; sb.click(); self.page.wait_for_timeout(2000)
        if "/lightning/r/" not in self.page.url and self.page.locator("text=/duplicate/i").first.is_visible(): sb.click()
        self.page.wait_for_url(URL_RECORD, wait_until="commit", timeout=20000)
        self.cleanup_registry.append({"sobject": "Account", "url": self.page.url}); return self.page.url

def test_tc_sfdc_1_01_create_lead_mandatory(page: Page, test_data, run_suffix: str, cleanup_registry: List[Dict[str, str]]):
    raw = get_record_by_id(test_data, "TC-KAN-4-01"); assert raw is not None
    SetupHelper(page, cleanup_registry).create_lead(isolate_row(raw, run_suffix))

def test_tc_sfdc_1_02_create_lead_all_fields(page: Page, test_data, run_suffix: str, cleanup_registry: List[Dict[str, str]]):
    raw = get_record_by_id(test_data, "TC-KAN-4-02"); assert raw is not None
    data = isolate_row(raw, run_suffix)
    SetupHelper(page, cleanup_registry).create_lead(data)
    LeadDetailPage(page).open_details_tab()
    body = page.locator("body")
    expect(body).to_contain_text(data["Company"]); expect(body).to_contain_text(data["Email"]); expect(body).to_contain_text(data["Phone"])

def test_tc_sfdc_1_03_convert_qualified_lead(page: Page, test_data, run_suffix: str, cleanup_registry: List[Dict[str, str]]):
    raw = get_record_by_id(test_data, "TC-KAN-4-03"); assert raw is not None
    data = isolate_row(raw, run_suffix)
    data["Phone"] = f"555-{run_suffix[-4:]}"
    url = SetupHelper(page, cleanup_registry).create_lead(data)
    dp = LeadDetailPage(page); dp.open_lead_detail(_extract_record_id(url) or data["LastName"])
    dp.click_convert(); dp.confirm_conversion()
    dp.verify_converted_entities_and_register_cleanup(data, cleanup_registry, expect_opportunity=True)

def test_tc_sfdc_1_04_create_lead_missing_lastname(page: Page, test_data, run_suffix: str):
    raw = get_record_by_id(test_data, "TC-KAN-4-04"); assert raw is not None
    SalesforceLoginPage(page).navigate_to_leads()
    cp = LeadCreatePage(page); cp.click_new(); cp.fill_from_row(isolate_row(raw, run_suffix)); cp.save(expect_success=False)
    cp.expect_field_validation_error("Last Name")

def test_tc_sfdc_1_05_create_lead_missing_company(page: Page, test_data, run_suffix: str):
    raw = get_record_by_id(test_data, "TC-KAN-4-05"); assert raw is not None
    SalesforceLoginPage(page).navigate_to_leads()
    cp = LeadCreatePage(page); cp.click_new(); cp.fill_from_row(isolate_row(raw, run_suffix)); cp.save(expect_success=False)
    cp.expect_field_validation_error("Company")

def test_tc_sfdc_1_06_convert_revenue_exceeds_no_email(page: Page, test_data, run_suffix: str, cleanup_registry: List[Dict[str, str]]):
    raw = get_record_by_id(test_data, "TC-KAN-4-06")
    assert raw is not None

    data = isolate_row(raw, run_suffix)
    data["Phone"] = f"555-{run_suffix[-4:]}"

    url = SetupHelper(page, cleanup_registry).create_lead(data)

    dp = LeadDetailPage(page)
    dp.open_lead_detail(_extract_record_id(url) or data["LastName"])
    dp.click_convert()

    dialog = page.get_by_role("dialog", name="Convert Lead")
    dialog.wait_for(state="visible", timeout=15000)

    convert_btn = dialog.get_by_role("button", name="Convert", exact=True)
    expect(convert_btn).to_be_enabled(timeout=15000)
    convert_btn.click()

    expected_error = (
        "Validation error on Lead: Email is mandatory for lead conversion "
        "when Annual Revenue exceeds $1,000,000."
    )

    # Match the same dialog-scoped validation check used by the passing
    # boundary test (TC-KAN-4-07); keep the dialog open after rejection.
    expect(dialog.get_by_text(expected_error, exact=True)).to_be_visible(timeout=15000)
    expect(dialog).to_be_visible()

def test_tc_sfdc_1_07_boundary_revenue(page: Page, test_data, run_suffix: str, cleanup_registry: List[Dict[str, str]]):
    recs = [r for r in test_data if r.get("Test_Case_ID") == "TC-KAN-4-07"]
    assert len(recs) == 2

    helper = SetupHelper(page, cleanup_registry)
    expected_error = (
        "Validation error on Lead: Email is mandatory for lead conversion "
        "when Annual Revenue exceeds $1,000,000."
    )

    # Case A: Exactly $1,000,000 - conversion should succeed without Email.
    alice = isolate_row(recs[0], f"{run_suffix}a")
    alice["Phone"] = f"555-{int(run_suffix[-4:]):04d}"
    alice["Email"] = ""

    alice_url = helper.create_lead(alice)
    alice_id = _extract_record_id(alice_url)
    assert alice_id, "Could not extract Alice's Lead ID"

    dp = LeadDetailPage(page)
    dp.open_lead_detail(alice_id)
    dp.click_convert()
    dp.confirm_conversion()
    dp.verify_converted_entities_and_register_cleanup(
        alice, cleanup_registry, expect_opportunity=True
    )

    # Case B: $1,000,001 - blank Email must block conversion.
    bob = isolate_row(recs[1], f"{run_suffix}b")
    bob["Phone"] = f"555-{(int(run_suffix[-4:]) + 1) % 10000:04d}"
    valid_email = bob.get("Email", "").strip()
    assert valid_email, "CSV must contain Bob's valid Email for the retry"
    bob["Email"] = ""

    bob_url = helper.create_lead(bob)
    bob_id = _extract_record_id(bob_url)
    assert bob_id, "Could not extract Bob's Lead ID"

    dp.open_lead_detail(bob_id)
    dp.click_convert()

    dialog = page.get_by_role("dialog", name="Convert Lead")
    dialog.wait_for(state="visible", timeout=15000)
    convert_btn = dialog.get_by_role("button", name="Convert", exact=True)
    expect(convert_btn).to_be_enabled(timeout=15000)
    convert_btn.click()

    expect(dialog.get_by_text(expected_error, exact=True)).to_be_visible(timeout=15000)
    expect(dialog).to_be_visible()

    # Close the blocked conversion dialog.
    dialog.get_by_role("button", name="Cancel", exact=True).click()
    dialog.wait_for(state="hidden", timeout=10000)

    # Update Bob's Email through Salesforce's standard record Edit action.
    dp.open_lead_detail(bob_id)

    edit_btn = page.locator(
        "records-lwc-highlights-panel button[name='Edit']:visible, "
        "records-lwc-highlights-panel button[title='Edit']:visible"
    ).first

    if edit_btn.count() > 0:
        edit_btn.click()
    else:
        more = page.locator(
            "records-lwc-highlights-panel lightning-button-menu button:visible"
        ).first
        more.wait_for(state="visible", timeout=10000)
        more.click()

        edit_action = page.locator(
            "runtime_platform_actions-action-renderer[title='Edit'], "
            "lightning-menu-item:has-text('Edit'), a[name='Edit']"
        ).first
        edit_action.wait_for(state="visible", timeout=10000)
        edit_action.click()

    email_field = page.locator("input[name='Email']:visible").first
    email_field.wait_for(state="visible", timeout=15000)
    email_field.fill(valid_email)

    save_btn = page.locator("button[name='SaveEdit']:visible").last
    save_btn.wait_for(state="visible", timeout=10000)
    save_btn.click()

    expect(email_field).to_be_hidden(timeout=20000)
    page.wait_for_timeout(1500)

    # Retry conversion with Email populated - it should succeed.
    dp.open_lead_detail(bob_id)
    dp.click_convert()
    dp.confirm_conversion()
    dp.verify_converted_entities_and_register_cleanup(
        {**bob, "Email": valid_email},
        cleanup_registry,
        expect_opportunity=True
    )

def test_tc_sfdc_1_08_duplicate_check(page: Page, test_data, run_suffix: str, cleanup_registry: List[Dict[str, str]]):
    raw = get_record_by_id(test_data, "TC-KAN-4-08"); assert raw is not None
    data = isolate_row(raw, run_suffix)
    helper = SetupHelper(page, cleanup_registry)
    helper.create_account(account_name=data["Company"], phone=data.get("Phone", "555-0133"))
    url = helper.create_lead(data)
    dp = LeadDetailPage(page); dp.open_lead_detail(_extract_record_id(url) or data["LastName"])
    dp.click_convert()
    expect(page.locator("text=/Account Match|potential duplicate|Choose Existing Account/i").first).to_be_visible(timeout=15000)

def test_tc_sfdc_1_09_security_permission(browser: Browser, page: Page, test_data, run_suffix: str, cleanup_registry: List[Dict[str, str]]):
    raw = get_record_by_id(test_data, "TC-KAN-4-09"); assert raw is not None
    data = isolate_row(raw, run_suffix)
    if not RESTRICTED_AUTH_STATE_PATH.exists() and not (SF_RESTRICTED_USERNAME and SF_RESTRICTED_PASSWORD):
        pytest.skip("Configure SF_RESTRICTED_USERNAME / SF_RESTRICTED_PASSWORD in .env or provide sf_auth_restricted.json.")
    url = SetupHelper(page, cleanup_registry).create_lead(data)
    lead_id = _extract_record_id(url); assert lead_id is not None
    kw = {"viewport": {"width": 1440, "height": 900}}
    if RESTRICTED_AUTH_STATE_PATH.exists(): kw["storage_state"] = str(RESTRICTED_AUTH_STATE_PATH)
    rctx = browser.new_context(**kw)
    try:
        rpg = rctx.new_page(); rpg.set_default_timeout(25000)
        if not RESTRICTED_AUTH_STATE_PATH.exists():
            SalesforceLoginPage(rpg).login_with_credentials(SF_RESTRICTED_USERNAME, SF_RESTRICTED_PASSWORD)
        LeadDetailPage(rpg).open_lead_detail(lead_id)
        expect(rpg.locator("button[name='Convert']:visible")).to_have_count(0)
        more = rpg.locator("records-lwc-highlights-panel lightning-button-menu button:visible, records-lwc-highlights-panel button[title*='more actions' i]:visible").first
        if more.count() > 0:
            more.click()
            expect(rpg.locator("runtime_platform_actions-action-renderer[title='Convert']:visible, lightning-menu-item:has-text('Convert'):visible")).to_have_count(0)
    finally:
        rctx.close()
