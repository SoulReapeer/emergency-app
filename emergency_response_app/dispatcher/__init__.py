# dispatcher/__init__.py
"""
Dispatcher role module for Emergency Response System.
Contains department-based dashboard, incident queue, responder dispatch, and department history.
"""
from dispatcher.dispatcher_dashboard import DispatcherDashboard
from dispatcher.dispatcher_incidents import DispatcherIncidents
from dispatcher.dispatcher_responders import DispatcherResponders
from dispatcher.dispatcher_history import DispatcherHistory
from dispatcher.dispatcher_dialogs import DispatchResponderDialog

__all__ = [
    "DispatcherDashboard",
    "DispatcherIncidents",
    "DispatcherResponders",
    "DispatcherHistory",
    "DispatchResponderDialog",
]
