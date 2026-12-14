# Test Cases: KAN-4 - Lead Creation and Conversion to Account, Contact, and Opportunity

## Overview
This document contains comprehensive test cases for user story **KAN-4**, covering Lead creation, data mapping during conversion, validation rules based on Annual Revenue, and duplicate checks in Salesforce Lightning Experience (Sales Cloud).

---

## 1. Positive / Happy Path Flows

### TC-KAN-4-01: Create Lead with Minimum Mandatory Fields
- **Test Case ID:** TC-KAN-4-01
- **Title:** Verify successful creation of a Lead with mandatory fields only
- **Category:** Positive / Happy Path
- **Profile / Role Required:** Standard User / Sales Representative
- **Object Name:** Lead
- **Preconditions:** 
  1. User is logged into Salesforce Lightning Experience with Sales Cloud license.
  2. User has Read/Create permissions on the Lead object.
- **Field API / Label Names:** 
  - Last Name (`LastName`)
  - Company (`Company`)
  - Lead Status (`Status`)
- **Test Steps:**
  1. Navigate to the **Leads** tab from the global navigation bar.
  2. Click on the **New** button in the upper right corner.
  3. Enter valid data into the mandatory fields: **Last Name** (`LastName`), **Company** (`Company`).
  4. Verify **Lead Status** (`Status`) defaults to `Open - Not Contacted`.
  5. Click the **Save** button.
- **Test Data:**
  - Last Name: `Smith`
  - Company: `Acme Corp`
  - Lead Status: `Open - Not Contacted` (Default)
- **Expected Result:**
  - Lead is successfully created and the user is redirected to the Lead detail page.
  - **Expected Toast Message:** `Lead "Smith" was created.`

---

### TC-KAN-4-02: Create Lead with All Fields Populated
- **Test Case ID:** TC-KAN-4-02
- **Title:** Verify successful creation of a Lead with all optional and mandatory fields populated
- **Category:** Positive / Happy Path
- **Profile / Role Required:** Standard User / Sales Representative
- **Object Name:** Lead
- **Preconditions:** 
  1. User is logged into Salesforce Lightning Experience.
- **Field API / Label Names:** 
  - First Name (`FirstName`)
  - Last Name (`LastName`)
  - Company (`Company`)
  - Email (`Email`)
  - Phone (`Phone`)
  - Annual Revenue (`AnnualRevenue`)
  - Lead Source (`LeadSource`)
  - Lead Status (`Status`)
- **Test Steps:**
  1. Navigate to the **Leads** tab and click **New**.
  2. Fill in all standard fields: First Name, Last Name, Company, Email, Phone, Annual Revenue, Lead Source, and Lead Status.
  3. Click **Save**.
- **Test Data:**
  - First Name: `John`
  - Last Name: `Doe`
  - Company: `Global Tech`
  - Email: `john.doe@globaltech.com`
  - Phone: `555-0199`
  - Annual Revenue: `750000`
  - Lead Source: `Web`
  - Lead Status: `Working - Contacted`
- **Expected Result:**
  - Lead record is created with all data correctly stored.
  - **Expected Toast Message:** `Lead "Doe, John" was created.`

---

### TC-KAN-4-03: Convert Qualified Lead (Revenue <= $1,000,000, No Email Required)
- **Test Case ID:** TC-KAN-4-03
- **Title:** Verify successful conversion of Lead to Account, Contact, and Opportunity when Annual Revenue is $1,000,000 or less
- **Category:** Positive / Happy Path
- **Profile / Role Required:** Standard User / Sales Representative
- **Object Name:** Lead, Account, Contact, Opportunity
- **Preconditions:** 
  1. An existing Lead exists with Annual Revenue <= $1,000,000 and **Email** field left blank.
  2. Lead Status is set to `Qualified`.
- **Field API / Label Names:** 
  - Lead Conversion Dialog (`ConvertedStatus`, `AccountName`, `ContactName`, `OpportunityName`)
  - Annual Revenue (`AnnualRevenue`)
  - Email (`Email`)
- **Test Steps:**
  1. Open the qualified Lead record detail page.
  2. Click the **Convert** button in the top right highlight panel.
  3. Review the default conversion mapping:
     - Company (`Company`) -> Account Name
     - Name (`FirstName` + `LastName`) -> Contact Name
     - Company Name + Opportunity Name -> Opportunity Name
  4. Ensure no error is triggered regarding the blank Email field.
  5. Click **Convert**.
- **Test Data:**
  - Company: `Beta LLC`
  - Annual Revenue: `500,000`
  - Email: [Blank]
- **Expected Result:**
  - Conversion completes successfully.
  - User is redirected to the converted Lead/Account/Contact/Opportunity view or conversion success screen.
  - **Expected Toast Message:** `Your lead has been converted.`
  - Verify Account, Contact, and Opportunity records are created with correct field mappings.

---

## 2. Negative / Validation Error Flows

### TC-KAN-4-04: Attempt to Create Lead Without Last Name
- **Test Case ID:** TC-KAN-4-04
- **Title:** Verify validation error when attempting to save a Lead without mandatory Last Name
- **Category:** Negative / Validation Error
- **Profile / Role Required:** Standard User / Sales Representative
- **Object Name:** Lead
- **Preconditions:** User is on the New Lead creation modal.
- **Field API / Label Names:** Last Name (`LastName`), Company (`Company`)
- **Test Steps:**
  1. Leave **Last Name** (`LastName`) field blank.
  2. Enter valid **Company** (`Company`).
  3. Click **Save**.
- **Test Data:**
  - Last Name: [Blank]
  - Company: `Incomplete Corp`
- **Expected Result:**
  - System prevents record creation.
  - Inline error message appears under the Last Name field: `Complete this field.` or `Review the errors on this page.`

---

### TC-KAN-4-05: Attempt to Create Lead Without Company
- **Test Case ID:** TC-KAN-4-05
- **Title:** Verify validation error when attempting to save a Lead without mandatory Company
- **Category:** Negative / Validation Error
- **Profile / Role Required:** Standard User / Sales Representative
- **Object Name:** Lead
- **Preconditions:** User is on the New Lead creation modal.
- **Field API / Label Names:** Last Name (`LastName`), Company (`Company`)
- **Test Steps:**
  1. Enter valid **Last Name** (`LastName`).
  2. Leave **Company** (`Company`) field blank.
  3. Click **Save**.
- **Test Data:**
  - Last Name: `Johnson`
  - Company: [Blank]
- **Expected Result:**
  - System prevents record creation.
  - Inline error message appears under the Company field: `Complete this field.`

---

### TC-KAN-4-06: Attempt to Convert Lead with Annual Revenue > $1,000,000 and Blank Email
- **Test Case ID:** TC-KAN-4-06
- **Title:** Verify conversion restriction when Annual Revenue exceeds $1,000,000 and Email is blank
- **Category:** Negative / Validation Error
- **Profile / Role Required:** Standard User / Sales Representative
- **Object Name:** Lead
- **Preconditions:** 
  1. Lead has `AnnualRevenue` > $1,000,000 (e.g., $1,500,000).
  2. **Email** (`Email`) field is empty.
- **Field API / Label Names:** Annual Revenue (`AnnualRevenue`), Email (`Email`)
- **Test Steps:**
  1. Open Lead detail page where Annual Revenue is $1,500,000 and Email is blank.
  2. Click **Convert**.
  3. Click **Convert** in the conversion modal.
- **Test Data:**
  - Annual Revenue: `1500000`
  - Email: [Blank]
- **Expected Result:**
  - Conversion is blocked by validation rule / trigger logic.
  - Error banner / message displayed: `Email is mandatory for lead conversion when Annual Revenue exceeds $1,000,000.`

---

## 3. Boundary & Duplicate Checks

### TC-KAN-4-07: Boundary Check on Annual Revenue ($1,000,000 threshold)
- **Test Case ID:** TC-KAN-4-07
- **Title:** Verify Email requirement boundary condition at exactly $1,000,000 vs $1,000,001 Annual Revenue during conversion
- **Category:** Boundary & Validation Check
- **Profile / Role Required:** Standard User / Sales Representative
- **Object Name:** Lead
- **Preconditions:** Two test leads prepared:
  - Lead A: Annual Revenue = $1,000,000, Email = Blank
  - Lead B: Annual Revenue = $1,000,001, Email = Blank
- **Field API / Label Names:** Annual Revenue (`AnnualRevenue`), Email (`Email`)
- **Test Steps:**
  1. Attempt to convert Lead A ($1,000,000, no email) -> Verify conversion succeeds.
  2. Attempt to convert Lead B ($1,000,001, no email) -> Verify conversion fails with validation error.
  3. Update Lead B to include a valid email address and re-attempt conversion -> Verify conversion succeeds.
- **Test Data:**
  - Lead A Revenue: `1000000` | Email: [Blank]
  - Lead B Revenue: `1000001` | Email: `test@boundary.com`
- **Expected Result:**
  - Lead A converts successfully without email (revenue is not strictly greater than $1,000,000).
  - Lead B initially fails conversion when email is blank, but succeeds once email is provided.

---

### TC-KAN-4-08: Duplicate Check on Lead Conversion (Existing Account Match)
- **Test Case ID:** TC-KAN-4-08
- **Title:** Verify duplicate check triggers when converting a Lead whose Company name matches an existing Account
- **Category:** Duplicate Check
- **Profile / Role Required:** Standard User / Sales Representative
- **Object Name:** Lead, Account
- **Preconditions:** 
  1. An Account already exists in Salesforce with Account Name = `Apex Innovations`.
  2. A Lead exists with Company = `Apex Innovations`.
- **Field API / Label Names:** Company (`Company`), Account Name (`Name`)
- **Test Steps:**
  1. Navigate to the Lead with Company `Apex Innovations`.
  2. Click **Convert**.
  3. Observe the conversion modal and matching rules / duplicate management component.
- **Test Data:**
  - Existing Account: `Apex Innovations`
  - Lead Company: `Apex Innovations`
- **Expected Result:**
  - Salesforce Duplicate Management / custom duplicate rule flags the potential duplicate Account.
  - User is presented with a warning: `A potential duplicate account was found.` with options to choose the existing account or create a new one.

---

## 4. Manual-to-Automation Traceability

Each manual test case below is mapped to its executable Pytest test by the stable `tc_id` marker. The marker is visible in Pytest collection and can be used by reporting tools to connect manual design, automated execution, and defects.

| Manual Test Case ID | Scenario | Automated Test Function | Automation Status |
|---|---|---|---|
| TC-KAN-4-01 | Create Lead with minimum mandatory fields | `test_tc_sfdc_1_01_create_lead_mandatory` | Automated |
| TC-KAN-4-02 | Create Lead with all fields populated | `test_tc_sfdc_1_02_create_lead_all_fields` | Automated |
| TC-KAN-4-03 | Convert qualified Lead (revenue <= $1M, no Email) | `test_tc_sfdc_1_03_convert_qualified_lead` | Automated |
| TC-KAN-4-04 | Create Lead without Last Name | `test_tc_sfdc_1_04_create_lead_missing_lastname` | Automated |
| TC-KAN-4-05 | Create Lead without Company | `test_tc_sfdc_1_05_create_lead_missing_company` | Automated |
| TC-KAN-4-06 | Convert Lead above $1M with blank Email | `test_tc_sfdc_1_06_convert_revenue_exceeds_no_email` | Automated |
| TC-KAN-4-07 | Revenue threshold boundary and Email retry | `test_tc_sfdc_1_07_boundary_revenue` | Automated |
| TC-KAN-4-08 | Duplicate Account detection during conversion | `test_tc_sfdc_1_08_duplicate_check` | Automated |

### Traceability convention
- The manual Test Case ID is the canonical identifier.
- Each automated test uses `@pytest.mark.tc_id("TC-KAN-4-XX")` with the matching manual ID.
- Run all tests with `pytest artifacts/test_KAN-4.py -v`.
- Run a single mapped test with, for example, `pytest -m "tc_id('TC-KAN-4-06')" -v` only if the marker expression is supported by the installed Pytest version; otherwise use the test function name with `-k`.
- The current suite automates all eight documented test cases. Manual execution evidence/status can be maintained separately by the QA team; an automated marker does not imply a manual test was independently executed.

