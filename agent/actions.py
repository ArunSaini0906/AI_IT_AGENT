from __future__ import annotations

from .browser_controller import BrowserController
from .errors import UserNotFoundError
from .logging_utils import ExecutionLogger


class AdminPanelActions:
    USERS_TABLE = "Managed users table"
    LICENSES_TABLE = "Assigned licenses table"

    def __init__(self, controller: BrowserController, logger: ExecutionLogger):
        self.controller = controller
        self.logger = logger

    def login(self) -> dict:
        self.logger.info("Logging in")
        self.controller.goto("/login")
        self.controller.wait_for_heading("Login")
        self.controller.fill_field("Username", "admin")
        self.controller.fill_field("Password", "admin")
        self.controller.click_button("Login")
        self.controller.wait_for_heading("Dashboard")
        return {"messages": self.controller.status_messages()}

    def navigate_to_users(self) -> dict:
        self.logger.info("Navigating to Users page")
        self.controller.click_first_available_link(["Go to Users page", "Users"])
        self.controller.wait_for_heading("User Management")
        return {}

    def navigate_to_licenses(self) -> dict:
        self.logger.info("Navigating to Licenses page")
        self.controller.click_first_available_link(["Go to Licenses page", "Licenses"])
        self.controller.wait_for_heading("License Management")
        return {}

    def search_user(self, email: str) -> dict:
        self.logger.info(f"Searching for user {email}")
        self.controller.fill_field("Search Users", email)
        self.controller.click_button("Search Users")
        self.controller.wait_for_heading("User Management")
        exists = self.controller.table_has_cell(self.USERS_TABLE, email)
        return {"email": email, "exists": exists}

    def create_user(self, email: str, name: str) -> dict:
        self.logger.info(f"Creating user {email}")
        self.controller.fill_field("Email", email)
        self.controller.fill_field("Name", name)
        self.controller.click_button("Create User")
        self.controller.wait_for_heading("User Management")
        return {"messages": self.controller.status_messages()}

    def reset_password(self, email: str) -> dict:
        self.logger.info(f"Resetting password for {email}")
        if not self.controller.table_has_cell(self.USERS_TABLE, email):
            raise UserNotFoundError(f"User {email} was not found in the Users page.")
        self.controller.click_button(f"Reset Password for {email}")
        self.controller.wait_for_heading("User Management")
        return {"messages": self.controller.status_messages()}

    def assign_license(self, email: str, license_type: str) -> dict:
        self.logger.info(f"Assigning {license_type} license to {email}")
        self.controller.fill_field("User Email", email)
        self.controller.select_option("License Type", license_type)
        self.controller.click_button("Assign License")
        self.controller.wait_for_heading("License Management")
        return {"messages": self.controller.status_messages()}
