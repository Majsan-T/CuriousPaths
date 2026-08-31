# app/models.py
# ===================================================
# 🗄️ CuriousPaths - Datamodeller
# ===================================================
from datetime import datetime, timezone
import token
from flask_login import UserMixin
from sqlalchemy import Table, Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db

# ===================================================
# 🔗 KOPPLINGSTABELLER (Many-to-Many)
# ===================================================

# Användare ↔ Roller
user_roles = Table(
    'user_roles',
    db.metadata,
    Column('user_id', Integer, ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
    Column('role_id', Integer, ForeignKey('roles.id', ondelete='CASCADE'), primary_key=True)
)

# Blogginlägg ↔ Taggar
post_tags = Table(
    'post_tags',
    db.metadata,
    Column('post_id', Integer, ForeignKey('blog_posts.id', ondelete='CASCADE'), primary_key=True),
    Column('tag_id', Integer, ForeignKey('tags.id', ondelete='CASCADE'), primary_key=True)
)


# ===================================================
# 👤 ANVÄNDARE & ROLLER
# ===================================================

class Role(db.Model):
    """
    Roller för användare (admin, user).
    
    Relationer:
    - users: Alla användare med denna roll
    """
    __tablename__ = 'roles'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(200))
    
    def __repr__(self):
        return f'<Role {self.name}>'


class User(UserMixin, db.Model):
    """
    Användare med inloggning och roller.
    
    Relationer:
    - roles: Roller användaren har (many-to-many)
    - posts: Blogginlägg av användaren
    - comments: Kommentarer av användaren
    """
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    email = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(100), nullable=False)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    last_login = Column(DateTime(timezone=True))
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Password property (alias för password_hash)
    @property
    def password(self):
        """Getter för password - returnerar password_hash."""
        return self.password_hash
    
    @password.setter
    def password(self, value):
        """Setter för password - sparar till password_hash."""
        self.password_hash = value
    
    # Email verification
    email_verified = Column(Boolean, default=False)
    email_verification_token = Column(String(100), nullable=True)
    email_verification_sent_at = Column(DateTime(timezone=True), nullable=True)

    # 2FA (Two-Factor Authentication)
    two_factor_enabled = Column(Boolean, default=False, nullable=True)
    two_factor_secret = Column(String(32), nullable=True)
    two_factor_backup_codes = Column(Text, nullable=True)
    
    # Relationer
    roles = relationship('Role', secondary=user_roles, backref='users', lazy='dynamic')
    posts = relationship('BlogPost', back_populates='author', cascade='all, delete-orphan', lazy='dynamic')
    comments = relationship('Comment', back_populates='author', cascade='all, delete-orphan', lazy='dynamic')
    
    def set_password(self, password):
        """Hashar och sparar lösenord."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verifierar lösenord mot hash."""
        return check_password_hash(self.password_hash, password)
    
    def has_role(self, role_name):
        """Kontrollera om användaren har en specifik roll."""
        return self.roles.filter_by(name=role_name).first() is not None
    
    def add_role(self, role_name):
        """Lägg till roll om den inte redan finns."""
        if not self.has_role(role_name):
            role = Role.query.filter_by(name=role_name).first()
            if role:
                self.roles.append(role)
    
    def remove_role(self, role_name):
        """Ta bort roll om den finns."""
        role = self.roles.filter_by(name=role_name).first()
        if role:
            self.roles.remove(role)

    def generate_verification_token(self):
        """Generera email-verifieringstoken."""
        import secrets
        self.email_verification_token = secrets.token_urlsafe(32)
        self.email_verification_sent_at = datetime.now(timezone.utc)
        return self.email_verification_token
    
    def verify_email(self):
        """Markera email som verifierad."""
        self.email_verified = True
        self.email_verification_token = None
        self.email_verification_sent_at = None

    def generate_verification_token(self):
        """Generera email-verifieringstoken."""
        import secrets
        self.email_verification_token = secrets.token_urlsafe(32)
        self.email_verification_sent_at = datetime.now(timezone.utc)
        return self.email_verification_token

    def verify_email(self):
        """Markera email som verifierad."""
        self.email_verified = True
        self.email_verification_token = None
        self.email_verification_sent_at = None

    # 2FA Methods - LÄGG TILL DESSA
    def enable_two_factor(self):
        """Aktivera 2FA och generera secret."""
        import pyotp
        import secrets
        import json

        # Generera TOTP secret
        self.two_factor_secret = pyotp.random_base32()

        # Generera 10 backup-koder
        backup_codes = [secrets.token_hex(4).upper() for _ in range(10)]
        self.two_factor_backup_codes = json.dumps(backup_codes)
        self.two_factor_enabled = True

        return backup_codes

    def disable_two_factor(self):
        """Stäng av 2FA."""
        self.two_factor_enabled = False
        self.two_factor_secret = None
        self.two_factor_backup_codes = None

    def verify_totp(self, token):
        """Verifiera TOTP-kod."""
        import pyotp

        if not self.two_factor_secret:
            return False

        totp = pyotp.TOTP(self.two_factor_secret)

        return totp.verify(token, valid_window=2)  # 60s window istället för 30s

    def verify_backup_code(self, code):
        """Verifiera och använd backup-kod."""
        import json
        
        if not self.two_factor_backup_codes:
            print("❌ Inga backup-koder sparade")
            return False
        
        backup_codes = json.loads(self.two_factor_backup_codes)
        code_upper = code.upper().replace('-', '').replace(' ', '')
        
        if code_upper in backup_codes:
            backup_codes.remove(code_upper)
            self.two_factor_backup_codes = json.dumps(backup_codes)
            return True
        
        return False

    def get_totp_uri(self):
        """Generera TOTP URI för QR-kod."""
        import pyotp

        if not self.two_factor_secret:
            return None

        totp = pyotp.TOTP(self.two_factor_secret)
        return totp.provisioning_uri(
            name=self.email,
            issuer_name='CuriousPaths'
        )
    
    def __repr__(self):
        return f'<User {self.email}>'


# ===================================================
# 📝 BLOGG
# ===================================================

class Category(db.Model):
    """
    Kategorier för blogginlägg.
    
    Relationer:
    - posts: Alla inlägg i denna kategori
    """
    __tablename__ = 'categories'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False, index=True)  # URL-slug
    title = Column(String(100), nullable=False)  # Visningsnamn
    description = Column(Text)
    image = Column(String(255))  # Kategoribild
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Relationer
    posts = relationship('BlogPost', back_populates='category', lazy='dynamic')
    
    def __repr__(self):
        return f'<Category {self.name}>'


class Tag(db.Model):
    """
    Taggar för blogginlägg (många-till-många).
    
    Relationer:
    - posts: Alla inlägg med denna tagg
    """
    __tablename__ = 'tags'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    slug = Column(String(50), unique=True, nullable=False, index=True)  # URL-slug
    
    # Metadata
    updated_at = Column(DateTime(timezone=True))
    
    # Relationer
    posts = relationship('BlogPost', secondary=post_tags, back_populates='tags', lazy='dynamic')
    
    @property
    def post_count(self):
        """Antal inlägg med denna tagg."""
        return self.posts.count()
    
    def __repr__(self):
        return f'<Tag {self.name}>'


class BlogPost(db.Model):
    """
    Blogginlägg med titel, innehåll, kategorier och taggar.
    
    Relationer:
    - author: Användare som skrev inlägget
    - category: Kategori för inlägget
    - tags: Taggar för inlägget (many-to-many)
    - comments: Kommentarer på inlägget
    """
    __tablename__ = 'blog_posts'
    
    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False, index=True)
    subtitle = Column(String(300))
    slug = Column(String(250), unique=True, nullable=False, index=True)
    body = Column(Text, nullable=False)
    
    # Media
    image = Column(String(255))  # Huvudbild
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), onupdate=lambda: datetime.now(timezone.utc))
    published_at = Column(DateTime(timezone=True), index=True)  # Schemaläggning
    is_published = Column(Boolean, default=False, nullable=False, index=True)
    
    # Statistik
    views = Column(Integer, default=0, nullable=False)
    
    # Foreign Keys
    author_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'))
    category_id = Column(Integer, ForeignKey('categories.id', ondelete='SET NULL'))
    
    # Relationer
    author = relationship('User', back_populates='posts')
    category = relationship('Category', back_populates='posts')
    tags = relationship('Tag', secondary=post_tags, back_populates='posts', lazy='dynamic')
    comments = relationship('Comment', back_populates='post', cascade='all, delete-orphan', lazy='dynamic')
    
    @property
    def is_live(self):
        """Kontrollera om inlägget är publicerat och synligt."""
        if not self.is_published:
            return False
        if self.published_at:
            published = self.published_at
            if published.tzinfo is None:
                # MySQL sparar ingen tidszon - anta UTC (det är alltid vad vi sparar dit)
                published = published.replace(tzinfo=timezone.utc)
            if published > datetime.now(timezone.utc):
                return False
        return True
    
    @property
    def comment_count(self):
        """Antal godkända kommentarer."""
        return self.comments.filter_by(approved=True).count()
    
    def __repr__(self):
        return f'<BlogPost {self.title}>'


class Comment(db.Model):
    """
    Kommentarer på blogginlägg.
    
    Relationer:
    - post: Blogginlägget kommentaren tillhör
    - author: Användare som skrev kommentaren
    """
    __tablename__ = 'comments'
    
    id = Column(Integer, primary_key=True)
    text = Column(Text, nullable=False)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), onupdate=lambda: datetime.now(timezone.utc))
    
    # Moderering
    approved = Column(Boolean, default=False, nullable=False)  # Kräver godkännande
    flagged = Column(Boolean, default=False, nullable=False)
    
    # Foreign Keys
    post_id = Column(Integer, ForeignKey('blog_posts.id', ondelete='CASCADE'), nullable=False)
    author_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    
    # Relationer
    post = relationship('BlogPost', back_populates='comments')
    author = relationship('User', back_populates='comments')
    
    def __repr__(self):
        return f'<Comment by {self.author.name if self.author else "Unknown"}>'


# ===================================================
# 🖼️ MEDIA-BIBLIOTEK
# ===================================================

class Media(db.Model):
    """
    Media-bibliotek för återanvändbara bilder.
    
    Användning:
    - Ladda upp bilder en gång
    - Återanvänd i flera blogginlägg
    - Håll koll på användning
    """
    __tablename__ = 'media'
    
    id = Column(Integer, primary_key=True)
    filename = Column(String(255), unique=True, nullable=False, index=True)
    original_filename = Column(String(255), nullable=False)
    filepath = Column(String(500), nullable=False)  # Relativ sökväg
    
    # Metadata
    mimetype = Column(String(100))
    size = Column(Integer)  # Bytes
    width = Column(Integer)
    height = Column(Integer)
    
    # Beskrivning
    title = Column(String(200))
    alt_text = Column(String(300))  # För tillgänglighet
    caption = Column(Text)
    
    # Metadata
    uploaded_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    uploaded_by_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'))
    
    # Relationer
    uploaded_by = relationship('User', foreign_keys=[uploaded_by_id])
    
    @property
    def url(self):
        """Returnera URL till bilden."""
        return f'/static/{self.filepath}'
    
    @property
    def size_mb(self):
        """Storlek i MB."""
        return round(self.size / (1024 * 1024), 2) if self.size else 0
    
    def __repr__(self):
        return f'<Media {self.filename}>'


# ===================================================
# 📊 STATISTIK
# ===================================================

class PageView(db.Model):
    """
    Sidvisningar för statistik.
    
    Tracking:
    - Blogginlägg (post_id)
    - Statiska sidor (page_slug)
    """
    __tablename__ = 'page_views'
    
    id = Column(Integer, primary_key=True)
    page_slug = Column(String(100), index=True)  # t.ex. 'about', 'contact'
    post_id = Column(Integer, ForeignKey('blog_posts.id', ondelete='CASCADE'))  # Om bloggpost
    
    # Statistik
    views = Column(Integer, default=0, nullable=False)
    last_viewed = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    def __repr__(self):
        if self.post_id:
            return f'<PageView Post #{self.post_id}: {self.views} views>'
        return f'<PageView {self.page_slug}: {self.views} views>'