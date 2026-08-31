# app/extensions.py
# ===================================================
# 🔌 CuriousPaths - Flask Extensions
# ===================================================
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_mail import Mail
from flask_migrate import Migrate
# from flask_babel import Babel  # Tillfälligt inaktiverad - kompatibilitetsproblem
from flask_wtf.csrf import CSRFProtect
from flask_caching import Cache
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# --- Database ---
db = SQLAlchemy()

# --- Authentication ---
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Vänligen logga in för att komma åt denna sida.'
login_manager.login_message_category = 'info'

# --- Mail ---
mail = Mail()

# --- Migrations ---
migrate = Migrate()

# --- Internationalization ---
# babel = Babel()  # Tillfälligt inaktiverad

# --- CSRF Protection ---
csrf = CSRFProtect()

# --- Caching ---
cache = Cache()

# Rate limiter
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://"
)