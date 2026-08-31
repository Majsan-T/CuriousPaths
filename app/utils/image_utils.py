# app/utils/image_utils.py
# ===================================================
# 🖼️ CuriousPaths - Image Utilities
# ===================================================
import os
from pathlib import Path
from PIL import Image
from werkzeug.utils import secure_filename
from datetime import datetime


def save_image(image_file, folder='uploads/blog', max_width=1200, quality=85, convert_to_webp=True):
    """
    Spara uppladdad bild med komprimering och WebP-konvertering.
    
    Args:
        image_file: FileStorage-objekt från formulär
        folder: Mapp att spara i (relativ till static/)
        max_width: Maximal bredd (behåller aspect ratio)
        quality: Bildkvalitet (1-100)
        convert_to_webp: Konvertera till WebP-format
    
    Returns:
        Sökväg till sparad bild (relativ till static/, med forward slashes)
    """
    from flask import current_app
    
    # Skapa mapp om den inte finns
    upload_folder = Path(current_app.static_folder) / folder
    upload_folder.mkdir(parents=True, exist_ok=True)
    
    # Säker filnamn
    original_filename = secure_filename(image_file.filename)
    name, ext = os.path.splitext(original_filename)
    
    # Generera unikt filnamn med timestamp
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    random_suffix = os.urandom(4).hex()
    
    if convert_to_webp:
        new_filename = f"{timestamp}_{random_suffix}.webp"
    else:
        new_filename = f"{timestamp}_{random_suffix}{ext}"
    
    # Full sökväg
    filepath = upload_folder / new_filename
    
    # Öppna och bearbeta bild
    img = Image.open(image_file)
    
    # Konvertera till RGB om nödvändigt (för WebP)
    if img.mode in ('RGBA', 'LA', 'P'):
        # Skapa vit bakgrund
        background = Image.new('RGB', img.size, (255, 255, 255))
        if img.mode == 'P':
            img = img.convert('RGBA')
        background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
        img = background
    elif img.mode != 'RGB':
        img = img.convert('RGB')
    
    # Ändra storlek om bilden är för bred
    if img.width > max_width:
        ratio = max_width / img.width
        new_size = (max_width, int(img.height * ratio))
        img = img.resize(new_size, Image.Resampling.LANCZOS)
    
    # Spara bild
    if convert_to_webp:
        img.save(filepath, 'WEBP', quality=quality, method=6)
    else:
        img.save(filepath, quality=quality, optimize=True)
    
    # Returnera sökväg med FORWARD SLASHES (viktigt för webben)
    relative_path = f"{folder}/{new_filename}"
    
    return relative_path


def delete_image(image_path, check_usage=True):
    from flask import current_app
    if not image_path:
        return False
    image_path = image_path.replace('\\', '/')

    if check_usage:
        from app.models import BlogPost, Category
        in_use = (
            BlogPost.query.filter_by(image=image_path).count()
            + Category.query.filter_by(image=image_path).count()
        )
        if in_use > 0:
            # Bilden används fortfarande av andra inlägg/kategorier - radera inte
            return False

    filepath = Path(current_app.static_folder) / image_path
    if filepath.exists():
        filepath.unlink()
        return True
    return False


def get_image_info(image_path):
    """
    Hämta information om en bild.
    
    Args:
        image_path: Sökväg till bild (relativ till static/)
    
    Returns:
        Dict med bildinfo eller None om bilden inte finns
    """
    from flask import current_app
    
    if not image_path:
        return None
    
    # Normalisera sökväg
    image_path = image_path.replace('\\', '/')
    
    # Full sökväg
    filepath = Path(current_app.static_folder) / image_path
    
    if not filepath.exists():
        return None
    
    # Hämta filinformation
    stats = filepath.stat()
    
    try:
        img = Image.open(filepath)
        width, height = img.size
        format_name = img.format
    except:
        width, height, format_name = None, None, None
    
    return {
        'filename': filepath.name,
        'path': image_path,
        'size': stats.st_size,
        'width': width,
        'height': height,
        'format': format_name,
        'created': datetime.fromtimestamp(stats.st_ctime),
        'modified': datetime.fromtimestamp(stats.st_mtime)
    }