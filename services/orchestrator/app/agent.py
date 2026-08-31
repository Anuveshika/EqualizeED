"""Conventional Google ADK discovery module for `agents-cli` and `adk` commands."""
from .agents import adk_app as app
from .agents import root_agent

__all__ = ["app", "root_agent"]
