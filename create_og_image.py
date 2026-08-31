# create_og_image.py
# Skapa default Open Graph-bild
from PIL import Image, ImageDraw, ImageFont
import os

# Skapa 1200x630 bild (OG standard)
img = Image.new('RGB', (1200, 630), color='#d4915c')

# Lägg till gradient-effekt
draw = ImageDraw.Draw(img)
for i in range(630):
    alpha = i / 630
    r = int(212 + (90 - 212) * alpha)  # #d4915c -> #5a9370
    g = int(145 + (147 - 145) * alpha)
    b = int(92 + (112 - 92) * alpha)
    draw.line([(0, i), (1200, i)], fill=(r, g, b))

# Lägg till text
try:
    font_large = ImageFont.truetype("arial.ttf", 80)
    font_small = ImageFont.truetype("arial.ttf", 40)
except:
    font_large = ImageFont.load_default()
    font_small = ImageFont.load_default()

# Rita text
text1 = "CuriousPaths"
text2 = "Webbutveckling & Programmering"

# Centrera text
bbox1 = draw.textbbox((0, 0), text1, font=font_large)
bbox2 = draw.textbbox((0, 0), text2, font=font_small)

x1 = (1200 - (bbox1[2] - bbox1[0])) // 2
y1 = 200
x2 = (1200 - (bbox2[2] - bbox2[0])) // 2
y2 = 350

draw.text((x1, y1), text1, font=font_large, fill='white')
draw.text((x2, y2), text2, font=font_small, fill='white')

# Spara
os.makedirs('app/static/images', exist_ok=True)
img.save('app/static/images/og-default.png')

print("✅ OG-bild skapad: app/static/images/og-default.png")