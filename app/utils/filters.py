# app/utils/filters.py
# ===================================================
# 🎨 CuriousPaths - Jinja Template Filters
# ===================================================
from datetime import datetime
from markupsafe import Markup, escape
from bs4 import BeautifulSoup
import re
from app.utils.timezone import to_swedish_time


def format_datetime(value, format='medium', locale='sv'):
    """
    Formatera datetime (tillfälligt utan Babel).
    
    Exempel:
        {{ post.created_at|datetime }}
        {{ post.created_at|datetime('full') }}
    """
    if value is None:
        return ''
    
    # Enkel formatering utan Babel (tillfälligt)
    if format == 'full':
        return value.strftime('%A %d %B %Y %H:%M:%S')
    elif format == 'long':
        return value.strftime('%d %B %Y %H:%M')
    elif format == 'short':
        return value.strftime('%Y-%m-%d %H:%M')
    else:  # medium
        return value.strftime('%d %b %Y %H:%M')


def truncate_html(html, length=200, end='...'):
    """
    Trunkera HTML-text men behåll text (ta bort taggar först).
    
    Exempel:
        {{ post.body|truncate_html(100) }}
    """
    if not html:
        return ''
    
    # Ta bort HTML-taggar
    soup = BeautifulSoup(html, 'html.parser')
    text = soup.get_text(strip=True)
    
    # Trunkera
    if len(text) <= length:
        return text
    
    return text[:length].rsplit(' ', 1)[0] + end


def nl2br(value):
    """
    Konvertera newlines (\n) till <br>.
    
    Exempel:
        {{ comment.text|nl2br }}
    """
    if not value:
        return ''
    
    escaped = escape(value)
    return Markup(escaped.replace('\n', '<br>\n'))


def slugify(text):
    """
    Konvertera text till URL-slug.
    
    Exempel:
        {{ post.title|slugify }}
    """
    if not text:
        return ''
    
    # Konvertera till lowercase
    text = text.lower()
    
    # Ersätt svenska tecken
    replacements = {
        'å': 'a', 'ä': 'a', 'ö': 'o',
        'é': 'e', 'è': 'e', 'ü': 'u'
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    
    # Ta bort allt utom a-z, 0-9, mellanslag och bindestreck
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    
    # Ersätt mellanslag med bindestreck
    text = re.sub(r'[\s_]+', '-', text)
    
    # Ta bort upprepade bindestreck
    text = re.sub(r'-+', '-', text)
    
    # Ta bort bindestreck i början/slutet
    return text.strip('-')


def time_ago(dt):
    """
    Konvertera datetime till "X timmar sedan".
    
    Exempel:
        {{ post.created_at|time_ago }}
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


def reading_time(text):
    """
    Uppskatta lästid för text.
    
    Exempel:
        {{ post.body|reading_time }}
    """
    import re
    from html import unescape
    
    if not text:
        return "0 min läsning"
    
    # Ta bort HTML-taggar
    clean_text = re.sub(r'<[^>]+>', '', text)
    # Konvertera HTML-entities
    clean_text = unescape(clean_text)
    # Räkna ord
    words = len(clean_text.split())
    # Beräkna minuter (minst 1, 200 ord/min)
    minutes = max(1, round(words / 200))
    
    if minutes == 1:
        return "1 min läsning"
    else:
        return f"{minutes} min läsning"
    
def swedish_time(dt):
    """Filter för svensk tid."""
    return to_swedish_time(dt)

def register_filters(app):
    """Registrera custom Jinja2-filters."""
    # Registrera alla filter med rätt namn
    app.jinja_env.filters['datetime'] = format_datetime
    app.jinja_env.filters['truncate_html'] = truncate_html
    app.jinja_env.filters['nl2br'] = nl2br
    app.jinja_env.filters['slugify'] = slugify
    app.jinja_env.filters['time_ago'] = time_ago
    app.jinja_env.filters['reading_time'] = reading_time
    app.jinja_env.filters['swedish_time'] = swedish_time