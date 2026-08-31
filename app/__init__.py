# app/__init__.py
# ===================================================
# 🏭 CuriousPaths - Application Factory
# ===================================================
import os
from flask import Flask, render_template
from config import config
from flask_wtf.csrf import CSRFError


def create_app(config_name=None):
    """
    Application Factory Pattern.
    
    Args:
        config_name: 'development', 'production', 'testing' eller None (auto-detect)
    
    Returns:
        Flask app instance
    """
    # --- Skapa Flask-app ---
    app = Flask(__name__, instance_relative_config=True)
    
    # --- Ladda konfiguration ---
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    app.config.from_object(config[config_name])
    
    # --- Skapa instance-mapp ---
    try:
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        pass
    
    # --- Initiera extensions ---
    init_extensions(app)
    
    # --- Registrera blueprints ---
    register_blueprints(app)
    
    # --- Registrera error handlers ---
    register_error_handlers(app)
    
    # --- Registrera routes för statiska filer (robots.txt) ---
    def register_static_routes(app):
    
        @app.route('/robots.txt')
        def robots_txt():
            from flask import send_from_directory
            return send_from_directory(app.static_folder, 'robots.txt')

    # --- Registrera CLI-kommandon ---
    register_commands(app)
    
    # --- Context processors ---
    register_context_processors(app)

    # --- Custom filters ---
    from app.utils.filters import register_filters
    register_filters(app)
    
    # --- Säkerhetsheaders ---
    register_security_headers(app)
    
    # --- Statiska routes ---
    register_static_routes(app)
    
    return app


def init_extensions(app):
    """Initiera alla Flask-extensions."""
    from app.extensions import db, login_manager, mail, migrate, csrf, cache, limiter
    
    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    cache.init_app(app)
    limiter.init_app(app)
    
    # Babel tillfälligt inaktiverad (kompatibilitetsproblem med Flask 3.1)
    # from app.extensions import babel
    # babel.init_app(app)
    
    # User loader för Flask-Login
    @login_manager.user_loader
    def load_user(user_id):
        from app.models import User
        return User.query.get(int(user_id))


def register_blueprints(app):
    """Registrera alla blueprints."""
    # Main blueprint
    from app.main import main_bp
    app.register_blueprint(main_bp)

    # Auth blueprint
    from app.auth import auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')
    
    # Blog blueprint
    from app.blog import blog_bp
    app.register_blueprint(blog_bp)
    
    # Admin blueprint
    from app.admin import admin_bp
    app.register_blueprint(admin_bp, url_prefix='/admin')
    
    # Pages blueprint (statiska sidor)
    from app.pages import pages_bp
    app.register_blueprint(pages_bp)
    
    # Media blueprint kommer senare
    # from app.media import media_bp
    # app.register_blueprint(media_bp)


def register_error_handlers(app):
    """Registrera error handlers."""
    
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(403)
    def forbidden_error(error):
        return render_template('errors/403.html'), 403
    
    @app.errorhandler(413)
    def request_entity_too_large(e):
        """Hantera för stora filer."""
        return render_template('errors/413.html'), 413
    
    @app.errorhandler(500)
    def internal_error(error):
        from app.extensions import db
        db.session.rollback()
        return render_template('errors/500.html'), 500

    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        return render_template('errors/csrf_error.html', reason=e.description), 400


def register_security_headers(app):
    """Lägg till säkerhetsheaders."""
    
    @app.after_request
    def set_security_headers(response):
        # Content Security Policy
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdn.quilljs.com; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdn.quilljs.com; "
            "font-src 'self' https://cdn.jsdelivr.net; "
            "img-src 'self' data: https:; "
            "connect-src 'self' https://cdn.jsdelivr.net https://cdn.quilljs.com; "  # Tillåt source maps
        )
        
        # Prevent clickjacking
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        
        # Prevent MIME type sniffing
        response.headers['X-Content-Type-Options'] = 'nosniff'
        
        # XSS Protection
        response.headers['X-XSS-Protection'] = '1; mode=block'
        
        # Referrer Policy
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Permissions Policy
        response.headers['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
        
        return response

def register_filters(app):
    """Registrera Jinja2-filter."""
    from app.utils.filters import format_datetime, truncate_html, nl2br, slugify, time_ago
    
    app.jinja_env.filters['datetime'] = format_datetime
    app.jinja_env.filters['truncate_html'] = truncate_html
    app.jinja_env.filters['nl2br'] = nl2br
    app.jinja_env.filters['slugify'] = slugify
    app.jinja_env.filters['time_ago'] = time_ago


def register_commands(app):
    """Registrera CLI-kommandon."""
    from app.commands import init_db, create_admin, seed_categories, seed_tags
    
    app.cli.add_command(init_db)
    app.cli.add_command(create_admin)
    app.cli.add_command(seed_categories)
    app.cli.add_command(seed_tags)


def register_context_processors(app):
    """Registrera context processors (globala template-variabler)."""
    
    @app.context_processor
    def inject_now():
        from datetime import datetime, timezone
        return {'now': datetime.now(timezone.utc)}
    
    @app.context_processor
    def inject_config():
        return {'config': app.config}