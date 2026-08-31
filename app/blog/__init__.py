# app/blog/__init__.py
# ===================================================
# 📝 CuriousPaths - Blog Blueprint (Placeholder)
# ===================================================
from flask import Blueprint

blog_bp = Blueprint('blog', __name__)

from app.blog import routes