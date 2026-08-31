# run.py
# ===================================================
# 🚀 CuriousPaths - Application Entry Point
# ===================================================
import os
from app import create_app

# Hämta environment (development/production)
env = os.environ.get('FLASK_ENV', 'development')

# Skapa app
app = create_app(env)

if __name__ == '__main__':
    # Development server
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=(env == 'development')
    )