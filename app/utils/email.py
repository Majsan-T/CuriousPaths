"""Email-funktionalitet."""
from flask import current_app, render_template
from flask_mail import Message
from app.extensions import mail


def send_verification_email(user_email, verification_url):
    """Skicka verifieringsemail till ny användare."""
    try:
        msg = Message(
            subject='Verifiera din email - CuriousPaths',
            recipients=[user_email],
            sender=current_app.config.get('MAIL_DEFAULT_SENDER', 'noreply@curiouspaths.se')
        )
        
        # HTML-body från template
        msg.html = render_template('email/verify_email.html', 
                                   verification_url=verification_url)
        
        # Text-fallback för email-klienter som inte stöder HTML
        msg.body = f"""
Välkommen till CuriousPaths!

Verifiera din email genom att klicka på länken nedan:

{verification_url}

Länken är giltig i 24 timmar.

Om du inte registrerade dig på CuriousPaths, ignorera detta email.

---
CuriousPaths
https://curiouspaths.se
"""
        
        mail.send(msg)
        return True
        
    except Exception as e:
        current_app.logger.error(f"Failed to send verification email to {user_email}: {e}")
        return False
    
def send_password_reset_email(user_email, reset_url):
    """Skicka email för återställning av lösenord."""
    try:
        msg = Message(
            subject='Återställ ditt lösenord - CuriousPaths',
            recipients=[user_email],
            sender=current_app.config.get('MAIL_DEFAULT_SENDER', 'noreply@curiouspaths.se')
        )
        
        # HTML-body från template
        msg.html = render_template('email/reset_password.html', 
                                   reset_url=reset_url)
        
        # Text-fallback
        msg.body = f"""
Hej!

Du har begärt att återställa ditt lösenord på CuriousPaths.

Klicka på länken nedan för att skapa ett nytt lösenord:

{reset_url}

Länken är giltig i 1 timme.

Om du inte begärde detta, kan du ignorera detta email.

---
CuriousPaths
https://curiouspaths.se
"""
        
        mail.send(msg)
        return True
        
    except Exception as e:
        current_app.logger.error(f"Failed to send password reset email to {user_email}: {e}")
        return False