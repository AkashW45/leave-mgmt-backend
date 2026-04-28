import datetime
from typing import Dict, Optional

# TODO: Replace the in‑memory store with the actual Leave Balance DB implementation
_balance_store: Dict[int, int] = {}

# Configuration constants (could be moved to a settings module)
DEFAULT_ANNUAL_DAYS = 20
MIN_BALANCE = 0
MAX_BALANCE = 20

class LeaveBalanceError(Exception):
    """Base exception for leave balance operations."""
    pass

class InsufficientBalanceError(LeaveBalanceError):
    """Raised when a deduction would result in a negative balance."""
    pass

class BalanceLimitError(LeaveBalanceError):
    """Raised when a manual adjustment would exceed limits without override."""
    pass

class LeaveBalanceService:
    """Business logic for managing employee leave balances.

    The service supports:
    - Annual allocation (with optional carry‑over)
    - Deduction on approved leave requests
    - Manual adjustments by HR administrators (with audit logging)
    - Real‑time retrieval of current balances
    """

    def __init__(self):
        # TODO: Inject repository / DB access layer, audit logger, and policy service
        pass

    # ---------------------------------------------------------------------
    # Allocation
    # ---------------------------------------------------------------------
    def allocate_annual_balances(self, employee_ids: list[int], carry_over_amount: int = 0, enable_carry_over: bool = False) -> None:
        """Set each employee's balance to the default annual days.

        Args:
            employee_ids: List of employee identifiers to allocate balance for.
            carry_over_amount: Number of days to carry over from previous year.
            enable_carry_over: Flag indicating whether carry‑over is allowed by policy.
        """
        for emp_id in employee_ids:
            new_balance = DEFAULT_ANNUAL_DAYS
            if enable_carry_over:
                # Apply carry‑over before resetting to the annual maximum
                previous = _balance_store.get(emp_id, 0)
                new_balance = min(previous + carry_over_amount, DEFAULT_ANNUAL_DAYS)
            _balance_store[emp_id] = new_balance
            # TODO: Persist allocation in DB and record audit log entry

    # ---------------------------------------------------------------------
    # Retrieval
    # ---------------------------------------------------------------------
    def get_balance(self, employee_id: int) -> Optional[int]:
        """Return the current leave balance for the given employee, or None if not found."""
        return _balance_store.get(employee_id)

    # ---------------------------------------------------------------------
    # Deduction
    # ---------------------------------------------------------------------
    def deduct_balance(self, employee_id: int, days: int) -> None:
        """Deduct the specified number of days from an employee's balance.

        Raises:
            InsufficientBalanceError: If the deduction would make the balance negative.
        """
        current = self.get_balance(employee_id)
        if current is None:
            raise LeaveBalanceError(f"Employee {employee_id} does not have a leave balance record.")
        if current - days < MIN_BALANCE:
            raise InsufficientBalanceError("Deduction would result in negative balance.")
        _balance_store[employee_id] = current - days
        # TODO: Persist deduction and write audit log entry

    # ---------------------------------------------------------------------
    # Manual Adjustment
    # ---------------------------------------------------------------------
    def adjust_balance(self, employee_id: int, adjustment: int, admin_id: int, reason: str, override: bool = False) -> None:
        """Manually adjust an employee's leave balance.

        Args:
            employee_id: The target employee.
            adjustment: Positive to increase, negative to decrease.
            admin_id: Identifier of the HR administrator performing the change.
            reason: Explanation for the adjustment (required for audit).
            override: If True, allow the balance to exceed configured limits.

        Raises:
            BalanceLimitError: If the resulting balance violates limits and override is False.
        """
        current = self.get_balance(employee_id) or 0
        new_balance = current + adjustment
        if not override:
            if new_balance < MIN_BALANCE or new_balance > MAX_BALANCE:
                raise BalanceLimitError("Adjustment would violate balance limits.")
        # Apply the adjustment
        _balance_store[employee_id] = new_balance
        # TODO: Persist manual adjustment and create immutable audit log entry with admin_id, timestamp, reason, and override flag

    # ---------------------------------------------------------------------
    # Helper / Utility
    # ---------------------------------------------------------------------
    @staticmethod
    def _current_year() -> int:
        return datetime.date.today().year

    # ---------------------------------------------------------------------
    # Scheduler Hook (to be called by Allocation Scheduler Service)
    # ---------------------------------------------------------------------
    def run_annual_allocation(self, enable_carry_over: bool = False, carry_over_amount: int = 0) -> None:
        """Entry point for the yearly allocation process.

        This method would typically be invoked by a scheduled job on January 1st.
        """
        # TODO: Retrieve list of active employee IDs from the Employee Service
        active_employee_ids = []  # Placeholder – replace with actual call
        self.allocate_annual_balances(active_employee_ids, carry_over_amount, enable_carry_over)
        # TODO: Log the completion of the annual allocation process
