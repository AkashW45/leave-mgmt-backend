from datetime import date, datetime
from typing import List

# Placeholder repository interfaces – implementations are provided elsewhere in the codebase.
class EmployeeRepository:
    def get_active_employees(self) -> List[dict]:
        """Return a list of active employee records.
        Each record is expected to contain at least: 'id', 'status'.
        """
        raise NotImplementedError

class EntitlementRepository:
    def create_entitlement(self, employee_id: int, entitlement_days: int, effective_date: date) -> None:
        """Create an entitlement record for the given employee.
        """
        raise NotImplementedError

    def get_current_entitlement(self, employee_id: int) -> dict:
        """Retrieve the current entitlement record for the employee.
        """
        raise NotImplementedError

    def update_entitlement(self, employee_id: int, new_total: int, effective_date: date) -> None:
        """Update the entitlement total for the employee.
        """
        raise NotImplementedError

class AuditLogRepository:
    def create_entry(self, employee_id: int, actor: str, action: str, timestamp: datetime, reason: str) -> None:
        """Persist an immutable audit log entry.
        """
        raise NotImplementedError

class AnnualResetService:
    DEFAULT_ENTITLEMENT_DAYS = 20

    def __init__(
        self,
        employee_repo: EmployeeRepository,
        entitlement_repo: EntitlementRepository,
        audit_log_repo: AuditLogRepository,
    ):
        self.employee_repo = employee_repo
        self.entitlement_repo = entitlement_repo
        self.audit_log_repo = audit_log_repo

    def assign_initial_entitlements(self, as_of: date = date.today()) -> None:
        """Assign the default annual entitlement to every active employee.

        - Runs on Jan 1 each year.
        - Skips employees whose status is 'terminated'.
        - Creates a new entitlement record with the default number of days.
        """
        employees = self.employee_repo.get_active_employees()
        for emp in employees:
            if emp.get('status') != 'active':
                continue
            self.entitlement_repo.create_entitlement(
                employee_id=emp['id'],
                entitlement_days=self.DEFAULT_ENTITLEMENT_DAYS,
                effective_date=as_of,
            )
            self.audit_log_repo.create_entry(
                employee_id=emp['id'],
                actor='system',
                action='entitlement_assignment',
                timestamp=datetime.utcnow(),
                reason='Initial annual entitlement assignment',
            )

    def reset_entitlements(self, as_of: date = date.today(), carry_forward_enabled: bool = False) -> None:
        """Reset annual leave entitlements for all active employees.

        - Executes on Jan 1 each year.
        - If `carry_forward_enabled` is True, unused days from the previous entitlement are added to the new total.
        - An audit log entry is created for each employee.
        """
        employees = self.employee_repo.get_active_employees()
        for emp in employees:
            if emp.get('status') != 'active':
                continue
            current = self.entitlement_repo.get_current_entitlement(emp['id'])
            unused = max(0, current.get('total_days', self.DEFAULT_ENTITLEMENT_DAYS) - current.get('used_days', 0))
            new_total = self.DEFAULT_ENTITLEMENT_DAYS + (unused if carry_forward_enabled else 0)
            self.entitlement_repo.update_entitlement(
                employee_id=emp['id'],
                new_total=new_total,
                effective_date=as_of,
            )
            reason = (
                f"Annual reset – carry‑forward {'enabled' if carry_forward_enabled else 'disabled'}"
            )
            self.audit_log_repo.create_entry(
                employee_id=emp['id'],
                actor='system',
                action='annual_reset',
                timestamp=datetime.utcnow(),
                reason=reason,
            )

    # The following method can be invoked by a scheduler (e.g., cron) on Jan 1.
    def run_annual_process(self, carry_forward_enabled: bool = False) -> None:
        """Execute the full annual entitlement workflow.

        1. Assign initial entitlements for the new year.
        2. Reset entitlements, applying carry‑forward policy if configured.
        """
        today = date.today()
        # Ensure the process only runs on Jan 1.
        if today.month != 1 or today.day != 1:
            # TODO: Raise or log a warning if this method is called on a non‑Jan 1 date.
            return
        self.assign_initial_entitlements(as_of=today)
        self.reset_entitlements(as_of=today, carry_forward_enabled=carry_forward_enabled)

# TODO: Wire this service into the application's dependency injection container.
# TODO: Schedule `AnnualResetService.run_annual_process` to run automatically on Jan 1 each year.
# TODO: Add unit tests covering:
#   - Entitlement creation for active employees only.
#   - Correct handling of the carry‑forward flag.
#   - Creation of immutable audit log entries.
#   - No operation when called outside of Jan 1.
