"""Fallback setup script for environments without PEP 517 build tooling.

The canonical configuration lives in ``pyproject.toml``; this file exists so
``python3 setup.py sdist`` still works as a portable last resort.
"""

from setuptools import setup

setup()
