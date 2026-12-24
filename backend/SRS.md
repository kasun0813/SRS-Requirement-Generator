# Software Requirements Specification (SRS)
## Gym Management System (Digital Replacement for Cash and Book-keeping)

---

## 1. Introduction

### 1.1 Purpose
This document defines the software requirements for the Gym Management System. The system replaces manual cash handling and book-keeping with a digital platform, enables online membership plan management, QR code check-ins across multiple gym locations, trainer schedule visibility, business reporting for owners, and automated member notifications.

### 1.2 Scope
The system consists of a multi-platform mobile application (iOS and Android) for Phase 1 supporting members, trainers, and gym owners across 3 gym locations. It integrates with payment gateway services for online financial transactions and SMS messaging services for reminders [ASSUMPTION]. 

### 1.3 Definitions and Acronyms
* **FR:** Functional Requirement
* **NFR:** Non-Functional Requirement
* **QR Code:** Quick Response Code used for gym location check-ins
* **Active Member:** A gym user with an unexpired membership plan
* **Phase 1:** The initial mobile application release deployment targeting launch before April

---

## 2. Overall Description

### 2.1 Product Perspective
The Gym Management System is a new digital product replacing legacy manual cash and book-keeping processes. It acts as an end-to-end management hub interacting with external payment processing infrastructure and mobile operating systems (iOS and Android).

### 2.2 User Roles
* **Member:** Gym customers who authenticate, view membership plans, pay online, check-in using QR codes, book classes, and receive SMS reminders.
* **Trainer:** Gym personnel who authenticate and view their assigned training schedules.
* **Owner:** The gym business administrator who authenticates, configures system data, and accesses business reports (such as monthly income).

### 2.3 Constraints
* **CS-001:** The initial product launch must occur before April.
* **CS-002:** The Phase 1 deployment must be delivered as a mobile application for iOS and Android.
* **CS-003:** The system must support between 1,000 and 5,000 active members across all 3 gym locations.

### 2.4 Assumptions
* **AS-001:** Internet connectivity is available at all 3 gym locations for real-time QR code check-in validation and payment processing.
* **AS-002:** The system will include an administrative data setup function managed by the Owner to initialize gym locations, membership plans, and trainer profiles.

---

## 3. Functional Requirements

### 3.1 Authentication & System Setup

#### FR-001: User Login
* **Description:** The system must authenticate users (Member, Trainer, Owner) based on registered credentials.
* **User Role:** Member, Trainer, Owner
* **Priority:** Must
* **Acceptance Criteria:**
  * **Given** the user is on the login screen, **When** valid credentials are submitted, **Then** the user is granted access to their role-specific dashboard.

#### FR-002: Admin Data Setup
* **Description:** The system must allow the Owner to input and configure gym locations, membership plans, and trainer profiles.
* **User Role:** Owner
* **Priority:** Must
* **Acceptance Criteria:**
  * **Given** the Owner is logged into the admin setup portal, **When** valid gym location and plan details are submitted, **Then** the data is saved and becomes active in the system.

---

### 3.2 Member Features: Plans & Payments

#### FR-003: View Membership Plans
* **Description:** The system must display the current membership plan details to the authenticated member.
* **User Role:** Member
* **Priority:** Must
* **Acceptance Criteria:**
  * **Given** the Member is logged in and navigates to the plan section, **When** the screen loads, **Then** the system displays the member's current plan status, expiration date, and pricing details.

#### FR-004: Online Payment Processing
* **Description:** The system must process online membership payments via the integrated payment gateway.
* **User Role:** Member
* **Priority:** Must
* **Acceptance Criteria:**
  * **Given** the Member selects a membership plan for renewal or purchase, **When** payment details are submitted through the payment gateway, **Then** the system records the transaction and updates the member's plan status to active upon receipt of payment confirmation.

---

### 3.3 Member Features: Check-In & Booking

#### FR-005: QR Code Generation
* **Description:** The system must generate a unique QR code for the authenticated member to facilitate gym access.
* **User Role:** Member
* **Priority:** Must
* **Acceptance Criteria:**
  * **Given** the Member is logged into the mobile application, **When** the check-in screen is opened, **Then** a unique scannable QR code is displayed.

#### FR-006: QR Code Check-In
* **Description:** The system must validate scanned member QR codes at any of the 3 gym locations to grant access.
* **User Role:** Member
* **Priority:** Must
* **Acceptance Criteria:**
  * **Given** a member QR code is scanned at a gym location scanner, **When** the system verifies the member has an active status, **Then** access is granted and the check-in event is logged.

#### FR-007: Class Reservation
* **Description:** The system must allow members to reserve a group fitness class.
* **User Role:** Member
* **Priority:** Should
* **Acceptance Criteria:**
  * **Given** the Member is viewing the available class schedule, **When** the reserve action is selected for a class with open capacity, **Then** a booking confirmation is generated and saved to the member's profile.

#### FR-008: Class Scheduling
* **Description:** The system must allow members to schedule group fitness classes directly through the application.
* **User Role:** Member
* **Priority:** Could
* **Acceptance Criteria:**
  * **Given** the Member is in the scheduling interface, **When** a future date and available class slot are selected, **Then** the class schedule entry is added to the member's calendar view.

---

### 3.4 Trainer Features

#### FR-009: Trainer Schedule Visibility
* **Description:** The system must display the assigned training schedule to the authenticated trainer.
* **User Role:** Trainer
* **Priority:** Must
* **Acceptance Criteria:**
  * **Given** the Trainer is logged into the mobile application, **When** the schedule view is opened, **Then** the system displays all assigned classes, sessions, and booked member details for that trainer.

---

### 3.5 Owner Features & Notifications

#### FR-010: Business Reports Generation
* **Description:** The system must generate business reports displaying monthly income metrics for the gym owner.
* **User Role:** Owner
* **Priority:** Must
* **Acceptance Criteria:**
  * **Given** the Owner is logged into the reporting dashboard, **When** the monthly income report is requested for a specific operating period, **Then** the total calculated revenue is displayed on the screen.

#### FR-011: SMS Reminder Dispatch
* **Description:** The system must automatically dispatch SMS reminders for pending payments and upcoming class schedules to members.
* **User Role:** Member
* **Priority:** Should
* **Acceptance Criteria:**
  * **Given** a member has a pending payment or an upcoming class within 24 hours [ASSUMPTION], **When** the scheduled notification trigger runs, **Then** an automated SMS reminder is sent to the member's registered mobile number.

---

## 4. Non-Functional Requirements

* **NFR-001 (Performance):** The QR code check-in validation response time must not exceed 2.0 seconds under normal operating conditions.
* **NFR-002 (Performance):** The system must support concurrent access by up to 500 active users without performance degradation [ASSUMPTION].
* **NFR-003 (Security):** All user credentials and payment transactions must be encrypted in transit using TLS 1.3 or higher.
* **NFR-004 (Security):** Passwords must be hashed using a cryptographic hashing algorithm (e.g., bcrypt) with a minimum cost factor of 12 [ASSUMPTION].
* **NFR-005 (Usability):** The mobile application user interface must comply with WCAG 2.1 Level AA accessibility standards for text contrast and touch target sizing [ASSUMPTION].
* **NFR-006 (Availability):** The system availability must be at least 99.0% uptime during standard gym operating hours [ASSUMPTION].

---

## 5. External Integrations

* **INT-001 (Payment Gateway):** Integration with **PayHere** to process online membership payments and subscription renewals securely.
* **INT-002 (SMS Gateway):** Integration with an external SMS delivery service provider to transmit automated payment and class schedule reminders to members [ASSUMPTION].

---

## 6. Open Questions

* **OQ-001:** What specific hardware scanners will be used at the 3 gym locations for reading member QR codes, and do they require a dedicated API?
* **OQ-002:** Which SMS gateway provider should be contracted for sending automated member reminders?
* **OQ-003:** What are the exact data fields required for the Owner's monthly income reports beyond gross revenue (e.g., breakdown by gym location or membership tier)?