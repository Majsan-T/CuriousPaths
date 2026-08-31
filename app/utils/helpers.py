# app/utils/helpers.py
# ===================================================
# 🛠️ CuriousPaths - Helper Functions
# ===================================================
import re
from datetime import datetime
import bleach
from bs4 import BeautifulSoup


def generate_slug(text, max_length=100):
    """
    Generera URL-slug från text.
    
    Exempel:
        "Mitt Blogginlägg 2024!" -> "mitt-blogginlagg-2024"
    
    Args:
        text: Text att konvertera
        max_length: Max längd på slug
    
    Returns:
        URL-vänlig slug
    """
    if not text:
        return ''
    
    # Konvertera till lowercase
    slug = text.lower()
    
    # Svenska tecken
    replacements = {
        'å': 'a', 'ä': 'a', 'ö': 'o',
        'é': 'e', 'è': 'e', 'ü': 'u'
    }
    for old, new in replacements.items():
        slug = slug.replace(old, new)
    
    # Ta bort allt utom a-z, 0-9, mellanslag och bindestreck
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)
    
    # Ersätt mellanslag med bindestreck
    slug = re.sub(r'[\s_]+', '-', slug)
    
    # Ta bort upprepade bindestreck
    slug = re.sub(r'-+', '-', slug)
    
    # Ta bort bindestreck i början/slutet
    slug = slug.strip('-')
    
    # Begränsa längd
    if len(slug) > max_length:
        slug = slug[:max_length].rsplit('-', 1)[0]
    
    return slug


def make_unique_slug(model, slug, field='slug', id=None):
    """
    Skapa en unik slug genom att lägga till nummer om den redan finns.
    
    Args:
        model: SQLAlchemy-modell (t.ex. BlogPost, Category, Tag)
        slug: Den föreslagna slugen
        field: Namnet på fältet att kontrollera (default: 'slug')
        id: ID för objekt som ska uppdateras (ignorera detta vid kontroll)
    
    Returns:
        En unik slug
    """
    original_slug = slug
    counter = 1
    
    while True:
        # Bygg query baserat på field-namnet
        query = model.query.filter(getattr(model, field) == slug)
        
        # Om vi uppdaterar ett befintligt objekt, exkludera det från sökningen
        if id:
            query = query.filter(model.id != id)
        
        # Om slugen inte finns, använd den
        if not query.first():
            return slug
        
        # Annars, lägg till nummer
        slug = f"{original_slug}-{counter}"
        counter += 1


def sanitize_html(html, allowed_tags=None, allowed_attrs=None):
    """
    Rensa HTML från farliga taggar/attribut.
    
    Args:
        html: HTML-sträng att rensa
        allowed_tags: Lista med tillåtna taggar
        allowed_attrs: Dict med tillåtna attribut per tagg
    
    Returns:
        Rensat HTML
    """
    if not html:
        return ''
    
    if allowed_tags is None:
        allowed_tags = [
            'p', 'br', 'strong', 'em', 'u', 's',
            'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
            'ul', 'ol', 'li',
            'a', 'img',
            'blockquote', 'code', 'pre',
            'table', 'thead', 'tbody', 'tr', 'th', 'td'
        ]
    
    if allowed_attrs is None:
        allowed_attrs = {
            '*': ['class'],
            'a': ['href', 'title', 'target', 'rel'],
            'img': ['src', 'alt', 'title', 'width', 'height']
        }
    
    return bleach.clean(
        html,
        tags=allowed_tags,
        attributes=allowed_attrs,
        strip=True
    )


def strip_html(html):
    """
    Ta bort alla HTML-taggar och returnera ren text.
    
    Args:
        html: HTML-sträng
    
    Returns:
        Ren text
    """
    if not html:
        return ''
    
    soup = BeautifulSoup(html, 'html.parser')
    return soup.get_text(strip=True)


def excerpt(html, length=200):
    """
    Skapa excerpt från HTML (för förhandsvisning).
    
    Args:
        html: HTML-sträng
        length: Max längd i tecken
    
    Returns:
        Trunkerad text
    """
    text = strip_html(html)
    
    if len(text) <= length:
        return text
    
    # Trunkera vid senaste mellanslag
    truncated = text[:length].rsplit(' ', 1)[0]
    return f"{truncated}..."


def time_ago(dt):
    """
    Konvertera datetime till "X timmar sedan" format.
    
    Args:
        dt: datetime objekt
    
    Returns:
        Sträng som "2 timmar sedan"
    """
    if not dt:
        return ''
    
    now = datetime.utcnow()
    diff = now - dt.replace(tzinfo=None)
    
    seconds = diff.total_seconds()
    
    if seconds < 60:
        return 'just nu'
    elif seconds < 3600:
        minutes = int(seconds / 60)
        return f"{minutes} minut{'er' if minutes != 1 else ''} sedan"
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f"{hours} timm{'ar' if hours != 1 else 'e'} sedan"
    elif seconds < 604800:
        days = int(seconds / 86400)
        return f"{days} dag{'ar' if days != 1 else ''} sedan"
    elif seconds < 2592000:
        weeks = int(seconds / 604800)
        return f"{weeks} veck{'or' if weeks != 1 else 'a'} sedan"
    elif seconds < 31536000:
        months = int(seconds / 2592000)
        return f"{months} månad{'er' if months != 1 else ''} sedan"
    else:
        years = int(seconds / 31536000)
        return f"{years} år sedan"
    
def estimate_reading_time(text, words_per_minute=200):
    """
    Uppskatta lästid för text.
    
    Args:
        text: HTML eller plain text
        words_per_minute: Genomsnittlig lästakt (default 200 ord/min)
    
    Returns:
        Antal minuter (minst 1)
    """
    import re
    from html import unescape
    
    # Ta bort HTML-taggar
    clean_text = re.sub(r'<[^>]+>', '', text)
    # Konvertera HTML-entities
    clean_text = unescape(clean_text)
    # Räkna ord
    words = len(clean_text.split())
    # Beräkna minuter (minst 1)
    minutes = max(1, round(words / words_per_minute))
    
    return minutes