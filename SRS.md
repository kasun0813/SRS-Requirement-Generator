# Software Requirements Specification (SRS)
## Multi-Branch Gym Management System

---

## 1. Introduction

### 1.1 Purpose
This document provides the detailed software requirements for the digital Multi-Branch Gym Management System. It is intended for development teams, QA engineers, and project stakeholders to understand the functional and non-functional specifications required to replace manual cash and book-based payment tracking across the organization.

### 1.2 Scope
The system will provide a unified, web-responsive platform supporting all 3 gym locations in Colombo, enabling shared memberships, online membership plans, secure online payments, QR-code-based check-ins, trainer schedule viewing, business reporting for owners, branch operations management for Branch Managers, and legacy data migration [ASSUMPTION]. Mobile applications are out of scope for the initial launch and are deferred to a later phase. 

### 1.3 Definitions and Acronyms
* **SRS:** Software Requirements Specification
* **PCI-DSS:** Payment Card Industry Data Security Standard
* **QR:** Quick Response code
* **Global Gateway:** Third-party payment processors such as Stripe or PayPal

---

## 2. Overall Description

### 2.1 Product Perspective
The product is a new web-responsive digital platform designed to replace legacy manual cash and book-based tracking methods. It integrates with global payment gateways and operates across 3 gym branches in Colombo.

### 2.2 User Roles
* **Member:** Gym members who can view their plans, pay online, and check in via QR code across any of the 3 gym locations.
* **Trainer:** Gym trainers who need to view their schedules.
* **Owner:** Gym business owner who requires business reports such as monthly income.
* **Branch Manager:** Staff role responsible for managing branch-specific operations.

### 2.3 Constraints
* **Launch Deadline:** Must launch before April.
* **Platform:** Web-responsive only for launch (mobile apps are deferred).
* **Capacity:** Must support under 1,000 total active members.

### 2.4 Assumptions
* [ASSUMPTION] Global payment gateways (Stripe, PayPal) will handle sensitive credit card data directly via tokenization to maintain PCI-DSS compliance.
* [ASSUMPTION] Legacy book-based records can be exported to CSV or a structured format for the initial data migration.

---

## 3. Functional Requirements

### User Authentication & Administration

* **FR-001**
  * **Description:** The system shall allow users to log in using their credentials (email and password).
  * **User Role:** All Roles (Member, Trainer, Owner, Branch Manager)
  * **Priority:** Must
  * **Acceptance Criteria:** 
    * Given a registered user is on the login page, 
    * When they enter valid credentials and submit, 
    * Then they are authenticated and redirected to their respective role-based dashboard.

* **FR-002**
  * **Description:** The system shall allow users to request a password reset via their registered email address.
  * **User Role:** All Roles
  * **Priority:** Must
  * **Acceptance Criteria:** 
    * Given a user has forgotten their password, 
    * When they enter their registered email on the password recovery screen, 
    * Then a secure, time-limited reset link is sent to their email.

* **FR-003**
  * **Description:** The system shall allow Branch Managers and Owners to register new members in the system.
  * **User Role:** Branch Manager, Owner
  * **Priority:** Must
  * **Acceptance Criteria:** 
    * Given an administrator is logged into the management portal, 
    * When they input member profile details and save, 
    * Then a new member account is created in the database.

* **FR-004**
  * **Description:** The system shall allow Branch Managers and Owners to configure and manage gym branch locations.
  * **User Role:** Branch Manager, Owner
  * **Priority:** Must
    * **Acceptance Criteria:** 
    * Given an administrator is on the branch configuration screen, 
    * When they add or update branch details for the 3 Colombo gyms, 
    * Then the branch locations are updated and available for shared memberships.

* **FR-005**
  * **Description:** The system shall allow Branch Managers and Owners to configure and define membership plans.
  * **User Role:** Branch Manager, Owner
  * **Priority:** Must
  * **Acceptance Criteria:** 
    * Given an administrator is on the plan setup screen, 
    * When they define pricing, duration, and access rules for a plan, 
    * Then the membership plan becomes available for purchase.

### Data Migration

* **FR-006**
  * **Description:** The system shall provide an administrative interface to import legacy member and payment data.
  * **User Role:** Owner, Branch Manager
  * **Priority:** Should
  * **Acceptance Criteria:** 
    * Given an administrator has a structured legacy data file, 
    * When they upload the file through the data migration utility, 
    * Then legacy member profiles and historical records are imported into the database.

### Membership & Online Payment (Split Requirements)

* **FR-007**
  * **Description:** The system shall allow members to view their membership plan details.
  * **User Role:** Member
  * **Priority:** Must
  * **Acceptance Criteria:** 
    * Given a member is logged into their dashboard, 
    * When they navigate to their membership page, 
    * Then their current plan details are displayed.

* **FR-008**
  * **Description:** The system shall display the active status of a member's current plan.
  * **User Role:** Member
  * **Priority:** Must
  * **Acceptance Criteria:** 
    * Given a member is viewing their membership page, 
    * When the page loads, 
    * Then the active status of their plan is clearly shown.

* **FR-009**
  * **Description:** The system shall display the exact expiration date of a member's current plan.
  * **User Role:** Member
  * **Priority:** Must
  * **Acceptance Criteria:** 
    * Given a member is viewing their membership page, 
    * When the page loads, 
    * Then the plan expiration date is displayed.

* **FR-010**
  * **Description:** The system shall process online membership payment transactions via integrated global payment gateways.
  * **User Role:** Member
  * **Priority:** Must
  * **Acceptance Criteria:** 
    * Given a member has selected a membership plan to purchase, 
    * When they submit valid payment details through the payment gateway, 
    * Then the transaction is successfully processed.

* **FR-011**
  * **Description:** The system shall automatically update a member's account status upon successful payment completion.
  * **User Role:** Member
  * **Priority:** Must
  * **Acceptance Criteria:** 
    * Given a payment transaction has been processed successfully, 
    * When the gateway confirmation is received, 
    * Then the member's account status and expiration date are updated immediately.

* **FR-012**
  * **Description:** The system shall generate and provide a payment receipt to the member upon successful transaction completion.
  * **User Role:** Member
  * **Priority:** Should
  * **Acceptance Criteria:** 
    * Given a payment transaction has been successfully processed, 
    * When the transaction is finalized, 
    * Then a digital receipt is generated and displayed/emailed to the member.

### Trainer Schedules

* **FR-013**
  * **Description:** The system shall allow trainers to view their personal work schedules.
  * **User Role:** Trainer
  * **Priority:** Must
  * **Acceptance Criteria:** 
    * Given a trainer is logged into their portal, 
    * When they navigate to the schedule section, 
    * Then their assigned training sessions and hours are displayed.

### Business Reporting

* **FR-014**
  * **Description:** The system shall provide business reports, including monthly income metrics, to the business owner.
  * **User Role:** Owner
  * **Priority:** Must
  * **Acceptance Criteria:** 
    * Given the owner is logged into the reporting dashboard, 
    * When they select the monthly income report option, 
    * Then the system aggregates and displays financial data across all 3 gym locations.

### Branch Management Operations

* **FR-015**
  * **Description:** The system shall allow Branch Managers to view branch-specific operational reports and member check-in logs.
  * **User Role:** Branch Manager
  * **Priority:** Should
  * **Acceptance Criteria:** 
    * Given a Branch Manager is logged into the branch portal, 
    * When they access the branch reports section, 
    * Then check-in logs and activity metrics for their specific branch are displayed.

### QR Check-In

* **FR-016**
  * **Description:** The system shall generate a unique digital QR code for each active member.
  * **User Role:** Member
  * **Priority:** Must
  * **Acceptance Criteria:** 
    * Given an active member is logged into their web dashboard, 
    * When they open the check-in section, 
    * Then a unique personal QR code is displayed.

* **FR-017**
  * **Description:** The system shall validate member QR codes at any of the 3 gym locations to record attendance.
  * **User Role:** Member
  * **Priority:** Must
  * **Acceptance Criteria:** 
    * Given a member presents their QR code at a branch scanner, 
    * When the system scans and verifies the active membership status, 
    * Then check-in access is granted and logged for that location.

---

## 4. Non-Functional Requirements

* **NFR-001 (Performance):** The web-responsive application shall load page elements and render dashboards in under 3 seconds under normal network conditions.
* **NFR-002 (Usability):** The user interface shall be web-responsive, adapting seamlessly to desktop, tablet, and mobile web browsers for the initial launch.
* **NFR-003 (Security - Compliance):** All online payment processing and cardholder data handling shall enforce PCI-DSS Level 1 compliance via third-party tokenization (e.g., Stripe, PayPal), ensuring no raw credit card data is stored on application servers.
* **NFR-004 (Availability):** The system shall maintain an uptime of at least 99.9% during operating hours to support uninterrupted gym check-ins across all 3 locations.

---

## 5. External Integrations

* **INT-001:** Integration with global payment gateways (e.g., Stripe, PayPal) for secure credit/debit card processing and subscription management.
* **INT-002:** Integration with branch hardware check-in scanners (or web-camera-based QR scanning interfaces) to process member QR codes [ASSUMPTION].

---

## 6. Open Questions

1. What specific data formats (e.g., CSV, Excel) will legacy book-based records be provided in for data migration?
2. Will physical check-in scanners at the 3 gym locations require dedicated API endpoints, or will check-ins be handled via staff web-dashboard camera scanning?
3. Are there specific tax calculations or currency conversion requirements needed for payments across the 3 Colombo gym locations?