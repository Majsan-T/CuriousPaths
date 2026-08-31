# app/blog/feed.py
# ===================================================
# 📰 CuriousPaths - RSS Feed
# ===================================================
from flask import url_for, make_response, current_app
from datetime import datetime, timezone
from app.models import BlogPost
from sqlalchemy import or_


def generate_rss_feed():
    """Generera RSS 2.0 feed för bloggen."""
    
    # Hämta de 20 senaste publicerade inläggen
    posts = BlogPost.query.filter_by(is_published=True)\
                          .order_by(BlogPost.published_at.desc())\
                          .limit(20)\
                          .all()
    
    # RSS header
    rss = ['<?xml version="1.0" encoding="UTF-8"?>']
    rss.append('<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">')
    rss.append('<channel>')
    
    # Channel info
    rss.append('<title>CuriousPaths Blog</title>')
    rss.append(f'<link>{url_for("blog.index", _external=True)}</link>')
    rss.append('<description>En blogg om webbutveckling, programmering och livslångt lärande</description>')
    rss.append('<language>sv</language>')
    rss.append(f'<lastBuildDate>{datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")}</lastBuildDate>')
    
    # Atom self-reference
    rss.append(f'<atom:link href="{url_for("blog.rss_feed", _external=True)}" rel="self" type="application/rss+xml" />')
    
    # Items (posts)
    for post in posts:
        rss.append('<item>')
        rss.append(f'<title><![CDATA[{post.title}]]></title>')
        rss.append(f'<link>{url_for("blog.show_post", slug=post.slug, _external=True)}</link>')
        rss.append(f'<guid isPermaLink="true">{url_for("blog.show_post", slug=post.slug, _external=True)}</guid>')
        
        if post.subtitle:
            rss.append(f'<description><![CDATA[{post.subtitle}]]></description>')
        
        if post.published_at:
            pub_date = post.published_at.strftime("%a, %d %b %Y %H:%M:%S +0000")
        else:
            pub_date = post.created_at.strftime("%a, %d %b %Y %H:%M:%S +0000")
        rss.append(f'<pubDate>{pub_date}</pubDate>')
        
        if post.author:
            rss.append(f'<author>noreply@curiouspaths.com ({post.author.name})</author>')
        
        if post.category:
            rss.append(f'<category>{post.category.title}</category>')
        
        rss.append('</item>')
    
    # Close
    rss.append('</channel>')
    rss.append('</rss>')
    
    # Returnera som XML
    response = make_response('\n'.join(rss))
    response.headers['Content-Type'] = 'application/rss+xml; charset=utf-8'
    
    return response