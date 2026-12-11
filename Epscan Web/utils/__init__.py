"""Shared utility package.

Keep package import lightweight; upload helpers depend on Werkzeug and are imported
from ``utils.file_handler`` only by the HTTP layer.
"""
