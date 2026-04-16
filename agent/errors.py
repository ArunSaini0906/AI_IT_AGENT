class AgentExecutionError(Exception):
    """Base error for agent execution failures."""


class UserNotFoundError(AgentExecutionError):
    """Raised when a user is required but missing from the UI."""
