"""Shim: router is defined in the host app at `backend/plugins/case_studies_plugin_entry.py`."""

from backend.plugins.case_studies_plugin_entry import router

__all__ = ["router"]
