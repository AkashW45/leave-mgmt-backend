# Leave Balance Management Epic (DEV-1299)

**Summary:**

> Epic covering Leave Balance Management functionality.

**Description:**

This epic encapsulates the end‑to‑end leave balance management capabilities, including:

- Automatic annual entitlement assignment on January 1st.
- Default entitlement configuration with HR override and audit logging.
- New‑hire entitlement provisioning.
- Precision storage (decimal(5,1)) and one‑decimal rounding for all calculations.
- Transactional balance updates on leave request approval, rejection, or cancellation.
- Employee dashboard widget displaying current balance.
- Manager dashboard summary view.
- HR administration UI for entitlement configuration.
- Monthly CSV report generation and download.
- Comprehensive audit trail for all balance‑related operations.

---

## Acceptance Criteria (TODO)

- [ ] On **January 1st** each calendar year, set every active employee's leave balance to the default entitlement (20 days) with one‑decimal precision; HR admins can override the default for future years via a configuration screen, and the override is logged for audit.
- [ ] New hires receive the full entitlement (or the overridden value) on their hire date, stored in a `decimal(5,1)` column and displayed with one decimal place.
- [ ] All balance values are stored with one‑decimal precision; any calculation (addition, subtraction, rounding) results in a value rounded to one decimal place before persisting.
- [ ] When a leave request is approved, the approved number of days is deducted from the employee's balance within a transactional lock; concurrent approvals never produce a negative balance.
- [ ] If a leave request is rejected or cancelled, the previously deducted days are added back to the employee's balance; the restoration is recorded in an immutable audit log with timestamp, request ID, and user performing the action.
- [ ] The employee dashboard shows the current leave balance in a top‑level widget; hovering the widget displays a tooltip explaining the calculation; the displayed value matches the system‑calculated balance to one decimal place.
- [ ] The manager approval dashboard provides a tabular summary for each team member showing: employee name, total annual entitlement, used days, and remaining balance; the view can be filtered by team and by date range, and all values are accurate.
- [ ] HR administrators can modify the default annual entitlement via a configuration UI; changes affect accruals only for future years and each change is logged with user, previous value, new value, and timestamp.
- [ ] On the first day of each month, the system automatically generates a CSV report containing employee name, entitlement, used days, and remaining balance for audit purposes; the report is downloadable from a reports page and its generation is logged.
- [ ] All balance‑related operations (assignment, decrement, restoration, configuration change) are performed within database transactions to ensure data integrity and are recorded in an audit trail.

---

*Implementation of the underlying services, database schema, UI components, and scheduled jobs will be added in subsequent tickets.*
