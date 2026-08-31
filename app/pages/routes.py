# app/pages/routes.py
# ===================================================
# 📄 CuriousPaths - Static Pages Routes
# ===================================================
from flask import render_template, redirect, url_for, flash, request
from flask_login import current_user

from app.pages import pages_bp
from app.pages.forms import ContactForm
from app.extensions import mail
from flask_mail import Message
from app.utils.seo import generate_meta_tags


# ===================================================
# OM-SIDA
# ===================================================

@pages_bp.route('/om')
def about():
    """Om-sida."""
    meta = generate_meta_tags(
        title="Om CuriousPaths - Min utvecklarresa",
        description="Lär känna personen bakom CuriousPaths. En blogg om webbutveckling, programmering och livslångt lärande."
    )
    return render_template('pages/about.html', meta=meta)


# ===================================================
# KONTAKT
# ===================================================

@pages_bp.route('/kontakt', methods=['GET', 'POST'])
def contact():
    """Kontaktformulär."""
    form = ContactForm()
    
    # Pre-fill om användare är inloggad
    if current_user.is_authenticated and request.method == 'GET':
        form.name.data = current_user.name
        form.email.data = current_user.email
    
    if form.validate_on_submit():
        # Skicka email (kräver att Flask-Mail är konfigurerad)
        try:
            msg = Message(
                subject=f"Kontaktformulär: {form.subject.data}",
                sender=form.email.data,
                recipients=['your-email@example.com'],  # ← Ändra till din email
                body=f"""
Namn: {form.name.data}
Email: {form.email.data}
Ämne: {form.subject.data}

Meddelande:
{form.message.data}
                """.strip()
            )
            
            mail.send(msg)
            flash('Tack för ditt meddelande! Jag återkommer så snart som möjligt.', 'success')
            return redirect(url_for('pages.contact'))
            
        except Exception as e:
            flash('Ett fel uppstod vid skickning av meddelandet. Försök igen senare.', 'danger')
    
    meta = generate_meta_tags(
        title="Kontakta CuriousPaths",
        description="Har du frågor eller vill komma i kontakt? Skicka ett meddelande via kontaktformuläret."
    )
    
    return render_template('pages/contact.html', form=form, meta=meta)


# ===================================================
# PRIVACY POLICY
# ===================================================

@pages_bp.route('/integritetspolicy')
def privacy():
    """Integritetspolicy / Privacy policy."""
    return render_template('pages/privacy.html')


# ===================================================
# COOKIES
# ===================================================

@pages_bp.route('/cookies')
def cookies():
    """Cookie-policy."""
    return render_template('pages/cookies.html')