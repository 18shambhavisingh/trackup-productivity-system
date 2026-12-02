"""TaskPulse - an integrated productivity management system.

The package is organised in layers so that each concern can be tested in
isolation:

    config      -> paths, enums and business rules
    validators  -> reusable input validation
    models      -> the Task domain object
    storage     -> JSON persistence and CSV interchange
    manager     -> task workflows (add/update/delete/search/complete)
    analytics   -> pandas metrics and insight generation
    charts      -> matplotlib visualisations
    reports     -> Markdown / CSV reports and console captures
    cli         -> the interactive application shell
"""

from .config import APP_NAME, APP_SUBTITLE, VERSION

__all__ = ["APP_NAME", "APP_SUBTITLE", "VERSION"]
