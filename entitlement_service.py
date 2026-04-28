import datetime
from typing import Dict, List, Any


class EntitlementService:
    """Service handling leave entitlement management and audit logging.

    This implementation provides in‑memory storage for demonstration purposes.
    In a real system, persistence would be delegated to a database layer.
    """

    def __init__(self) -> None:
        # Default entitlement applied to all active full‑time employees
        self._default_entitlement: int = 20
        # Per‑employee overrides: employee_id -> entitlement days
        self._employee_entitlements: Dict[str, int] = {}
        # Simple audit log storage
        self._audit_log: List[Dict[str, Any]] = []

    # ---------------------------------------------------------------------
    # Entitlement operations
    # ---------------------------------------------------------------------
    def set_default_entitlement(self, days: int, performed_by: str) -> None:
        """Update the global default entitlement.

        TODO: - On Jan 1, the system automatically sets a default entitlement of 20 days for every active full‑time employee.
        TODO: - HR admins can modify the default entitlement globally; changes take effect immediately in all balance calculations.
        TODO: - Each entitlement change creates an audit‑log entry capturing the user, timestamp, employee (global), old value, and new value.
        """
        old_value = self._default_entitlement
        self._default_entitlement = days
        self._record_audit(
            action="set_default_entitlement",
            performed_by=performed_by,
            employee_id="GLOBAL",
            old_value=old_value,
            new_value=days,
        )

    def set_employee_entitlement(self, employee_id: str, days: int, performed_by: str) -> None:
        """Override entitlement for a specific employee.

        TODO: - HR can override the default entitlement for any employee (e.g., part‑time or senior staff) and changes take effect immediately.
        TODO: - Each entitlement change creates an audit‑log entry capturing who made the change, the previous value, the new value, and timestamp.
        """
        old_value = self._employee_entitlements.get(employee_id, self._default_entitlement)
        self._employee_entitlements[employee_id] = days
        self._record_audit(
            action="set_employee_entitlement",
            performed_by=performed_by,
            employee_id=employee_id,
            old_value=old_value,
            new_value=days,
        )

    def get_entitlement(self, employee_id: str) -> int:
        """Return the current entitlement for the given employee.

        If an employee‑specific override exists, it is used; otherwise the global default applies.
        """
        return self._employee_entitlements.get(employee_id, self._default_entitlement)

    # ---------------------------------------------------------------------
    # Yearly reset / rollover handling
    # ---------------------------------------------------------------------
    def reset_yearly_balances(self, rollover_map: Dict[str, int] = None) -> None:
        """Reset all entitlements at the start of a new calendar year.

        Args:
            rollover_map: Optional mapping of employee_id -> unused days to roll over.

        TODO: - At the start of each new calendar year, balances are reset to each employee’s configured entitlement, and a configurable number of unused days (rollover) is added to the new entitlement when applicable.
        TODO: - Previous year balances are archived automatically and are available for reporting purposes.
        """
        # In this simplified version we only clear per‑employee overrides that were
        # used for the past year if a rollover is not specified.
        if rollover_map:
            for emp_id, rollover_days in rollover_map.items():
                current_entitlement = self.get_entitlement(emp_id)
                new_entitlement = current_entitlement + rollover_days
                self.set_employee_entitlement(emp_id, new_entitlement, performed_by="system")
        else:
            # No rollover – simply ensure default applies for all employees.
            self._employee_entitlements.clear()
            self._record_audit(
                action="yearly_reset",
                performed_by="system",
                employee_id="GLOBAL",
                old_value=self._default_entitlement,
                new_value=self._default_entitlement,
            )

    # ---------------------------------------------------------------------
    # Audit logging
    # ---------------------------------------------------------------------
    def _record_audit(
        self,
        action: str,
        performed_by: str,
        employee_id: str,
        old_value: Any,
        new_value: Any,
    ) -> None:
        """Append an audit record to the internal log.

        The record includes the action, actor, target employee (or GLOBAL), old and new values, and a timestamp.
        """
        entry = {
            "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
            "action": action,
            "performed_by": performed_by,
            "employee_id": employee_id,
            "old_value": old_value,
            "new_value": new_value,
        }
        self._audit_log.append(entry)

    def get_audit_log(self) -> List[Dict[str, Any]]:
        """Return a copy of the audit log entries.
        """
        return list(self._audit_log)

    # ---------------------------------------------------------------------
    # Helper utilities (could be expanded for real persistence)
    # ---------------------------------------------------------------------
    def list_employee_overrides(self) -> Dict[str, int]:
        """Return current per‑employee entitlement overrides.
        """
        return dict(self._employee_entitlements)
