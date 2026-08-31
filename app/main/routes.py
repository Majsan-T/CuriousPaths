# app/main/routes.py
# ===================================================
# 🏠 CuriousPaths - Main/Landing Page Routes
# ===================================================
from flask import render_template
from app.extensions import db
from app.main import main_bp
from app.models import BlogPost, Category, Tag
from flask import Blueprint, render_template, redirect, url_for, flash, current_app
from flask_mail import Message


@main_bp.route('/')
def index():
    """Landing page - hybrid startsida."""
    
    # Hämta senaste 6 publicerade inlägg
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    recent_posts = BlogPost.query.filter(
        BlogPost.is_published == True,
        db.or_(BlogPost.published_at == None, BlogPost.published_at <= now)
    ).order_by(BlogPost.published_at.desc()).limit(6).all()

    total_posts = BlogPost.query.filter(
        BlogPost.is_published == True,
        db.or_(BlogPost.published_at == None, BlogPost.published_at <= now)
    ).count()
    total_categories = Category.query.count()
    total_tags = Tag.query.count()
    
    # Populära kategorier (top 4)
    from sqlalchemy import func
    
    popular_categories = db.session.query(
        Category,
        func.count(BlogPost.id).label('post_count')
    ).join(Category.posts)\
     .filter(
         BlogPost.is_published == True,
         db.or_(BlogPost.published_at == None, BlogPost.published_at <= now)
     )\
     .group_by(Category.id)\
     .order_by(func.count(BlogPost.id).desc())\
     .limit(4)\
     .all()
    
    return render_template('main/landing.html',
                         recent_posts=recent_posts,
                         total_posts=total_posts,
                         total_categories=total_categories,
                         total_tags=total_tags,
                         popular_categories=popular_categories)

@main_bp.route('/kontakt', methods=['GET', 'POST'])
def contact():
    """Kontaktsida."""
    from app.main.forms import ContactForm
    from flask_mail import Message
    from app.extensions import mail
    
    form = ContactForm()
    
    if form.validate_on_submit():
        try:
            # Skapa email
            msg = Message(
                subject=f"Kontakt från curiouspaths.se: {form.subject.data}",
                sender=current_app.config['MAIL_DEFAULT_SENDER'],
                recipients=['maria@curiouspaths.se']
            )
            
            msg.body = f"""
Nytt meddelande från curiouspaths.se

Från: {form.name.data}
Email: {form.email.data}
Ämne: {form.subject.data}

Meddelande:
{form.message.data}
"""
            
            mail.send(msg)
            flash('Tack för ditt meddelande! Jag återkommer så snart som möjligt.', 'success')
            return redirect(url_for('main.contact'))
            
        except Exception as e:
            print(f"Email error: {e}", flush=True)
            flash('Ett fel uppstod vid skickning av meddelandet. Försök igen senare.', 'danger')
    
    return render_template('pages/contact.html', form=form)