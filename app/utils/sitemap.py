# app/utils/sitemap.py
# ===================================================
# 🗺️ CuriousPaths - Sitemap Generator
# ===================================================
from flask import url_for
from datetime import datetime
from app.models import BlogPost, Category, Tag


def generate_sitemap():
    """
    Generera sitemap.xml med alla publika URLs.
    
    Returns:
        XML-string med sitemap
    """
    
    # Sitemap header
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>']
    sitemap.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')
    
    # Hjälpfunktion för att lägga till URL
    def add_url(loc, lastmod=None, changefreq='monthly', priority='0.5'):
        sitemap.append('  <url>')
        sitemap.append(f'    <loc>{loc}</loc>')
        if lastmod:
            sitemap.append(f'    <lastmod>{lastmod}</lastmod>')
        sitemap.append(f'    <changefreq>{changefreq}</changefreq>')
        sitemap.append(f'    <priority>{priority}</priority>')
        sitemap.append('  </url>')
    
    # Startsida (högsta prioritet)
    add_url(
        loc=url_for('blog.index', _external=True),
        lastmod=datetime.utcnow().strftime('%Y-%m-%d'),
        changefreq='daily',
        priority='1.0'
    )
    
    # Statiska sidor
    static_pages = [
        ('pages.about', 'monthly', '0.8'),
        ('pages.contact', 'monthly', '0.7'),
        ('pages.privacy', 'yearly', '0.3'),
        ('pages.cookies', 'yearly', '0.3'),
    ]
    
    for endpoint, freq, prio in static_pages:
        try:
            add_url(
                loc=url_for(endpoint, _external=True),
                changefreq=freq,
                priority=prio
            )
        except:
            pass  # Skippa om routen inte finns
    
    # Blogginlägg (publicerade)
    posts = BlogPost.query.filter_by(is_published=True).order_by(BlogPost.published_at.desc()).all()
    for post in posts:
        lastmod = post.updated_at if post.updated_at else post.published_at
        if lastmod:
            lastmod = lastmod.strftime('%Y-%m-%d')
        
        add_url(
            loc=url_for('blog.show_post', slug=post.slug, _external=True),
            lastmod=lastmod,
            changefreq='weekly',
            priority='0.9'
        )
    
    # Kategorier
    categories = Category.query.all()
    for category in categories:
        add_url(
            loc=url_for('blog.category', slug=category.name, _external=True),
            changefreq='weekly',
            priority='0.7'
        )
    
    # Taggar
    tags = Tag.query.all()
    for tag in tags:
        add_url(
            loc=url_for('blog.tag', slug=tag.slug, _external=True),
            changefreq='weekly',
            priority='0.6'
        )
    
    # RSS Feed
    add_url(
        loc=url_for('blog.rss_feed', _external=True),
        changefreq='daily',
        priority='0.8'
    )
    
    # Close sitemap
    sitemap.append('</urlset>')
    
    return '\n'.join(sitemap)