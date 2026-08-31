# app/utils/decorators.py
# ===================================================
# 🛡️ CuriousPaths - Decorators
# ===================================================
from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user


def admin_required(f):
    """
    Dekorator för att kräva admin-roll.
    
    Användning:
        @app.route('/admin')
        @login_required
        @admin_required
        def admin_panel():
            pass
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Du måste logga in för att se denna sida.', 'warning')
            return redirect(url_for('auth.login'))
        
        if not current_user.has_role('admin'):
            flash('Du har inte behörighet att se denna sida.', 'danger')
            abort(403)
        
        return f(*args, **kwargs)
    return decorated_function


def role_required(role_name):
    """
    Dekorator för att kräva specifik roll.
    
    Användning:
        @app.route('/moderator')
        @login_required
        @role_required('moderator')
        def moderator_panel():
            pass
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Du måste logga in för att se denna sida.', 'warning')
                return redirect(url_for('auth.login'))
            
            if not current_user.has_role(role_name):
                flash(f'Du måste ha rollen "{role_name}" för att se denna sida.', 'danger')
                abort(403)
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator