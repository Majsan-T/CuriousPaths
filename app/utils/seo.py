# app/utils/seo.py
# ===================================================
# 🔍 CuriousPaths - SEO Utilities
# ===================================================
from flask import request, url_for


def generate_meta_tags(title=None, description=None, image=None, url=None, type='website', author=None):
    """
    Generera SEO meta tags för sidan.
    
    Args:
        title: Sidans titel
        description: Beskrivning (max 160 tecken för Google)
        image: URL till bild (Open Graph)
        url: Kanonisk URL
        type: Open Graph type (website, article, etc.)
        author: Författare (för artiklar)
    
    Returns:
        Dict med meta tags
    """
    # Defaults
    default_title = "CuriousPaths - Webbutveckling & Programmering"
    default_description = "En blogg om webbutveckling, programmering och livslångt lärande. Tutorials, guider och insikter från en utvecklares resa."
    default_image = url_for('static', filename='images/og-default.png', _external=True)
    
    # Använd defaults om inget anges
    title = title or default_title
    description = description or default_description
    image = image or default_image
    url = url or request.url
    
    # Säkerställ att image är absolut URL
    if image and not image.startswith('http'):
        image = url_for('static', filename=image, _external=True)
    
    # Begränsa description till 160 tecken
    if len(description) > 160:
        description = description[:157] + '...'
    
    return {
        'title': title,
        'description': description,
        'image': image,
        'url': url,
        'type': type,
        'author': author,
        'site_name': 'CuriousPaths',
        'twitter_card': 'summary_large_image',
        'twitter_site': '@curiouspaths',  # Byt ut till ditt Twitter-handle
    }


def get_post_meta_tags(post):
    """
    Generera meta tags för ett blogginlägg.
    
    Args:
        post: BlogPost-objekt
    
    Returns:
        Dict med meta tags
    """
    return generate_meta_tags(
        title=f"{post.title} - CuriousPaths",
        description=post.subtitle or post.body[:160],
        image=post.image if post.image else None,
        url=url_for('blog.show_post', slug=post.slug, _external=True),
        type='article',
        author=post.author.name if post.author else None
    )


def get_category_meta_tags(category):
    """
    Generera meta tags för en kategori.
    
    Args:
        category: Category-objekt
    
    Returns:
        Dict med meta tags
    """
    return generate_meta_tags(
        title=f"{category.title} - CuriousPaths",
        description=category.description or f"Alla inlägg i kategorin {category.title}",
        image=category.image if category.image else None,
        url=url_for('blog.category', slug=category.name, _external=True)
    )


def get_tag_meta_tags(tag):
    """
    Generera meta tags för en tagg.
    
    Args:
        tag: Tag-objekt
    
    Returns:
        Dict med meta tags
    """
    return generate_meta_tags(
        title=f"#{tag.name} - CuriousPaths",
        description=f"Alla inlägg taggade med #{tag.name}",
        url=url_for('blog.tag', slug=tag.slug, _external=True)
    )