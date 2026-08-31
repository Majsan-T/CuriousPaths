class ProductionConfig(Config):
    """Production-konfiguration."""
    DEBUG = False
    TESTING = False
    
    # Databas – EN tydlig variabel
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')
    if not SQLALCHEMY_DATABASE_URI:
        raise ValueError("DATABASE_URL saknas i miljövariabler!")
    
    # Säkerhet
    SESSION_COOKIE_SECURE = True  # Kräver HTTPS
    
    # Säkerställ att SECRET_KEY finns
    if not os.environ.get("SECRET_KEY"):
        raise ValueError("SECRET_KEY saknas i miljövariabler!")
    
    # Performance
    SQLALCHEMY_POOL_RECYCLE = 280
    SQLALCHEMY_POOL_SIZE = 10
    SQLALCHEMY_MAX_OVERFLOW = 20