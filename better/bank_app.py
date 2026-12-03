#!/usr/bin/env python3
"""
================================================================================
Python Programming: Example of Chap 1 - 11
Interactive Core Banking & Compliance Terminal
================================================================================
"""

# ==============================================================================
# CHAPTER 5: MODULES & STANDARD LIBRARY (DECIMAL INTEGRATION)
# ==============================================================================
import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
import os
import re
import sys

# Standard 2-decimal place currency quantifier for banking
# IMPORTANT!!! Always instantiate Decimal using STRING and NOT FLOAT.
#     FLOAT in Python is inaccurate Decimal("0.1") vs Decimal(0.1)
CENT = Decimal("0.01")


def to_cents(amount: Decimal) -> Decimal:
    """Helper: Quantizes any Decimal to exactly 2 decimal places using half-up rounding."""
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


# ==============================================================================
# CHAPTER 7: EXCEPTIONS & OPERATIONAL RISK HANDLING
# ==============================================================================
class BankingError(Exception):
    """Base exception for domain banking errors."""
    pass


class InsufficientFundsError(BankingError):
    """Raised when a withdrawal exceeds available balance."""
    def __init__(self, balance: Decimal, amount: Decimal):
        super().__init__(
            f"Transaction declined: Attempted to withdraw ${amount:,.2f}, "
            f"but balance is only ${balance:,.2f}."
        )
        self.balance = balance
        self.amount = amount


# ==============================================================================
# CHAPTER 6: CLASSES & OBJECT-ORIENTED DOMAIN MODELING (DECIMAL-AWARE)
# ==============================================================================
class BankAccount:
    """Base account encapsulating account ID, customer, and Decimal transaction history."""
    bank_institution = "Red Hat Federal Reserve Bank"  # Class attribute

    def __init__(self, account_id: str, owner: str, initial_deposit: Decimal = Decimal("0.00")):
        # Chapter 10: Regular expression pattern enforcement (ACC-XXXX)
        if not re.match(r"^ACC-\d{4}$", account_id):
            raise ValueError(f"Invalid format '{account_id}'. Must match 'ACC-XXXX' (e.g., ACC-1001).")

        self._account_id = account_id
        self._owner = owner
        # Always quantize to cents on initialization
        self._balance = to_cents(Decimal(initial_deposit))
        self.transactions = []  # Chapter 3: List collection

        if self._balance > Decimal("0.00"):
            self.transactions.append(("DEPOSIT", self._balance, datetime.date.today().isoformat()))

    # Chapter 6: Managed attributes via @property
    @property
    def account_id(self) -> str:
        return self._account_id

    @property
    def owner(self) -> str:
        return self._owner

    @property
    def balance(self) -> Decimal:
        return self._balance

    def deposit(self, amount: Decimal) -> Decimal:
        # Chapter 2: Conditional validation
        amount = to_cents(amount)
        if amount <= Decimal("0.00"):
            raise ValueError("Deposit amount must be strictly greater than $0.00.")
        
        self._balance += amount
        self.transactions.append(("DEPOSIT", amount, datetime.date.today().isoformat()))
        return self._balance

    def withdraw(self, amount: Decimal) -> Decimal:
        amount = to_cents(amount)
        if amount <= Decimal("0.00"):
            raise ValueError("Withdrawal amount must be strictly greater than $0.00.")
        if amount > self._balance:
            raise InsufficientFundsError(self._balance, amount)

        self._balance -= amount
        self.transactions.append(("WITHDRAWAL", amount, datetime.date.today().isoformat()))
        return self._balance

    def __str__(self):
        # Chapter 1: Monospace-aligned string formatting with Decimal support
        return f"[{self._account_id}] {self._owner:<16} | Balance: ${self._balance:>12,.2f} | Type: {type(self).__name__}"


class SavingsAccount(BankAccount):
    """Subclass inheriting from BankAccount adding compound/monthly interest."""
    def __init__(self, account_id: str, owner: str, initial_deposit: Decimal, interest_rate: Decimal = Decimal("0.035")):
        super().__init__(account_id, owner, initial_deposit)
        self.interest_rate = Decimal(str(interest_rate))

    def apply_monthly_interest(self) -> Decimal:
        # Monthly interest calculation with exact half-up rounding
        raw_interest = self._balance * (self.interest_rate / Decimal("12"))
        interest = to_cents(raw_interest)
        self._balance += interest
        self.transactions.append(("INTEREST", interest, datetime.date.today().isoformat()))
        return interest


# ==============================================================================
# CHAPTER 4 & 9: GENERATORS & FIRST-CLASS STREAMING
# ==============================================================================
def transaction_stream(accounts_dict):
    """Chapter 9: Generator yielding all transactions across accounts on demand."""
    for acc in accounts_dict.values():
        for txn in acc.transactions:
            # Yields: (account_id, owner, txn_type, amount: Decimal, date)
            yield (acc.account_id, acc.owner, txn[0], txn[1], txn[2])


# ==============================================================================
# MENU ACTIONS (ENCAPSULATED HANDLERS WITH DECIMAL PARSING)
# ==============================================================================
def view_accounts_handler(accounts):
    """Option 1: Display accounts using Chapter 9 comprehensions and Chapter 3 views."""
    print("\n--- ACTIVE ACCOUNT LEDGER ---")
    if not accounts:
        print("No accounts on record.")
        return

    for acc in accounts.values():
        print(f"  {acc}")

    # Chapter 9: List comprehension for high-net-worth accounts
    threshold = Decimal("10000.00")
    high_net_worth = [acc.owner for acc in accounts.values() if acc.balance >= threshold]
    unique_owners = {acc.owner for acc in accounts.values()}
    total_deposits = sum((acc.balance for acc in accounts.values()), Decimal("0.00"))

    print(f"\nTotal Accounts: {len(accounts)} | Unique Clients: {len(unique_owners)}")
    print(f"Total Bank Vault Deposits: ${total_deposits:,.2f}")
    print(f"High-Net-Worth Accounts (>= $10,000): {high_net_worth}")


def open_account_handler(accounts):
    """Option 2: Open account using Chapter 10 Regex & Decimal instantiation."""
    print("\n--- OPEN NEW CLIENT ACCOUNT ---")
    acc_id = input("Enter Account Number (format: ACC-XXXX): ").strip().upper()

    if acc_id in accounts:
        print(f"Error: Account '{acc_id}' already exists!")
        return

    owner = input("Enter Primary Account Holder Name: ").strip()
    if not owner:
        print("Error: Account holder name cannot be blank.")
        return

    acc_type = input("Account Type (1 for Checking, 2 for High-Yield Savings): ").strip()
    raw_deposit = input("Initial Deposit Amount ($): ").strip()

    try:
        # Crucial Teaching Point: Always construct Decimal from str, never from float!
        deposit_val = Decimal(raw_deposit) if raw_deposit else Decimal("0.00")
        if deposit_val < Decimal("0.00"):
            print("Error: Initial deposit cannot be negative.")
            return

        if acc_type == "2":
            new_acc = SavingsAccount(acc_id, owner, deposit_val, interest_rate=Decimal("0.040"))
        else:
            new_acc = BankAccount(acc_id, owner, deposit_val)

        accounts[acc_id] = new_acc
        print(f"Success! Account {acc_id} created for {owner} with ${new_acc.balance:,.2f}.")
    except (InvalidOperation, ValueError) as err:
        print(f"Failed to create account: Invalid numeric format '{raw_deposit}'.")


def deposit_funds_handler(accounts):
    """Option 3: Deposit funds with safe Decimal parsing."""
    print("\n--- PROCESS CASH / WIRE DEPOSIT ---")
    acc_id = input("Enter Account Number: ").strip().upper()

    account = accounts.get(acc_id)
    if not account:
        print(f"Error: Account '{acc_id}' not found.")
        return

    raw_amount = input(f"Enter deposit amount for {account.owner}: $").strip()
    try:
        amount = Decimal(raw_amount)
        new_balance = account.deposit(amount)
        print(f"Success! Deposited ${to_cents(amount):,.2f}. Updated balance: ${new_balance:,.2f}")
    except InvalidOperation:
        print(f"Deposit failed: '{raw_amount}' is not a valid monetary amount.")
    except ValueError as err:
        print(f"Deposit failed: {err}")


def withdraw_funds_handler(accounts):
    """Option 4: Process withdrawal catching InsufficientFundsError."""
    print("\n--- PROCESS WITHDRAWAL / DISBURSEMENT ---")
    acc_id = input("Enter Account Number: ").strip().upper()

    account = accounts.get(acc_id)
    if not account:
        print(f"Error: Account '{acc_id}' not found.")
        return

    raw_amount = input(f"Current Balance: ${account.balance:,.2f}\nEnter withdrawal amount: $").strip()
    try:
        amount = Decimal(raw_amount)
        new_balance = account.withdraw(amount)
        print(f"Success! Withdrew ${to_cents(amount):,.2f}. Remaining balance: ${new_balance:,.2f}")
    except InsufficientFundsError as err:
        print(f"[TRANSACTION REJECTED] {err}")
    except InvalidOperation:
        print(f"Withdrawal failed: '{raw_amount}' is not a valid monetary amount.")
    except ValueError as err:
        print(f"Input Error: {err}")


def aml_surveillance_handler(accounts):
    """Option 5: AML audit with Decimal threshold filtering via lambda."""
    print("\n--- REGULATORY AML TRANSACTION SURVEILLANCE ---")
    raw_threshold = input("Enter AML reporting threshold [$1,000.00]: ").strip()

    try:
        threshold = Decimal(raw_threshold) if raw_threshold else Decimal("1000.00")
    except InvalidOperation:
        print("Invalid threshold entered. Defaulting to $1,000.00.")
        threshold = Decimal("1000.00")

    # Stream transactions through generator and filter using lambda on Decimal
    all_txns = list(transaction_stream(accounts))
    flagged = list(filter(lambda t: t[3] >= threshold, all_txns))

    if not flagged:
        print(f"No transactions found exceeding the ${threshold:,.2f} threshold.")
    else:
        print(f"Found {len(flagged)} transactions requiring CTR (Currency Transaction Report):")
        for acc_id, owner, txn_type, amount, date in flagged:
            print(f"  [ALERT] {date} | {acc_id} ({owner:<12}) | {txn_type:<10} | ${amount:>10,.2f}")


def export_audit_json_handler(accounts):
    """Option 6: Export compliance report using Chapter 8 Streams & Chapter 11 JSON."""
    filename = "banking_audit_report.json"
    print(f"\n--- EXPORT COMPLIANCE LEDGER TO JSON ({filename}) ---")

    # Financial JSON Best Practice:
    # Standard JSON has no native Decimal type. Passing raw float incurs rounding errors in JS/web clients.
    # Therefore, banking APIs format currency as fixed-point 2-decimal strings (e.g. "150000.00").
    report = {
        "institution": BankAccount.bank_institution,
        "export_time": datetime.datetime.now().isoformat(),
        "total_active_accounts": len(accounts),
        "accounts": [
            {
                "id": acc.account_id,
                "owner": acc.owner,
                "balance": f"{acc.balance:.2f}",  # String-encoded currency for API safety
                "account_class": type(acc).__name__,
                "transaction_count": len(acc.transactions)
            }
            for acc in accounts.values()
        ]
    }

    try:
        with open(filename, "w") as f:
            json.dump(report, f, indent=4)
        print(f"Report exported to '{filename}'.")

        # Read back to verify integrity
        with open(filename, "r") as f:
            verified = json.load(f)
        print(f"Integrity check verified: {len(verified['accounts'])} accounts recorded.")
    except (OSError, IOError) as err:
        print(f"File writing error: {err}")


# ==============================================================================
# MAIN EVENT LOOP (CHAPTER 2 SENTINEL WHILE LOOP & CHAPTER 4 DISPATCH)
# ==============================================================================
def main():
    # Initial accounts seeded with exact Decimal objects
    accounts = {
        "ACC-1001": BankAccount("ACC-1001", "Alice Corp", Decimal("150000.00")),
        "ACC-1002": SavingsAccount("ACC-1002", "Bob Smith", Decimal("5200.00"), interest_rate=Decimal("0.040")),
        "ACC-1003": BankAccount("ACC-1003", "Charlie Ltd", Decimal("850.00"))
    }

    menu_actions = {
        "1": view_accounts_handler,
        "2": open_account_handler,
        "3": deposit_funds_handler,
        "4": withdraw_funds_handler,
        "5": aml_surveillance_handler,
        "6": export_audit_json_handler
    }

    while True:
        print("\n" + "=" * 55)
        print(f"   {BankAccount.bank_institution.upper()}")
        print("   CORE BANKING & COMPLIANCE TERMINAL (DECIMAL)")
        print("=" * 55)
        print("  1. View All Accounts & Ledger Metrics")
        print("  2. Open New Account (Regex Validation)")
        print("  3. Deposit Funds (Exact Cent Precision)")
        print("  4. Withdraw Funds (Overdraft Protection)")
        print("  5. Run AML Transaction Surveillance (Filter/Lambda)")
        print("  6. Export Audit Log to JSON (Financial String Encoding)")
        print("  7. Exit Terminal")
        print("=" * 55)

        choice = input("Select an option (1-7): ").strip()

        if choice == "7":
            print("\nShutting down banking terminal. Have a secure day!")
            break

        action = menu_actions.get(choice)
        if action:
            action(accounts)
        else:
            print("Invalid selection. Please choose a number between 1 and 7.")


if __name__ == "__main__":
    main()
