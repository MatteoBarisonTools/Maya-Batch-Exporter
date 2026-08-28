"""Qt binding shim + Maya main-window parenting.

Targets PySide6 (Maya 2025+), falling back to PySide2 so the same code also
loads in Maya 2022-2024.
"""

try:
    from PySide6 import QtCore, QtGui, QtWidgets
    from shiboken6 import wrapInstance
except ImportError:
    from PySide2 import QtCore, QtGui, QtWidgets
    from shiboken2 import wrapInstance

__all__ = ["QtCore", "QtGui", "QtWidgets", "maya_main_window"]


def maya_main_window():
    """Maya's main window as a QWidget, for parenting our dialog to it."""
    import maya.OpenMayaUI as omui
    ptr = omui.MQtUtil.mainWindow()
    return wrapInstance(int(ptr), QtWidgets.QWidget) if ptr else None
