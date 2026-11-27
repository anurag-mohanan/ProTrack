"""Import every model module so SQLAlchemy metadata is complete.

``import app.models`` only loads a short public list. PostgreSQL migrations
must see tables such as ``rp_shifts`` before ``create_all`` runs.
"""

from __future__ import annotations

import pkgutil

import app.models as models_pkg


def import_all_models() -> None:
    for module in pkgutil.walk_packages(models_pkg.__path__, models_pkg.__name__ + "."):
        __import__(module.name)
