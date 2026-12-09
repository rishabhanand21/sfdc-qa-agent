# Story ID: KAN-4
**Jira Link:** https://rishabhanand21.atlassian.net/browse/KAN-4
## Title: Lead Creation and Conversion to Account, Contact, and Opportunity

### User Story
As a Sales Representative, I want to create a new Lead in Salesforce Sales Cloud and convert it into an Account, Contact, and Opportunity once qualified.

### Acceptance Criteria
1. Mandatory fields on New Lead: Last Name, Company, Lead Status (Default: Open - Not Contacted).
2. Optional fields: First Name, Email, Phone, Annual Revenue, Lead Source.
3. Clicking Save creates the Lead and shows a success toast message.
4. On Lead Conversion, system maps Company -> Account, Name -> Contact, Company -> Opportunity.
5. If Annual Revenue > $1,000,000, Email must be mandatory before conversion.
6. Duplicate check should trigger if an Account with the same name already exists.
