import os

from .core import Settings
from .http import create_app

app = create_app(Settings.load(os.getenv("ROLE", "api")))
