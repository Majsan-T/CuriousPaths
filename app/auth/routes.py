# app/auth/routes.py
# ===================================================
# 🔐 CuriousPaths - Authentication Routes
# ===================================================
from datetime import datetime, timezone
from flask import render_template, redirect, url_for, flash, request, current_app, session
from flask_login import login_user, logout_user, current_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer

from app.auth import auth_bp
from app.auth.forms import (
    LoginForm, RegisterForm, ProfileForm, ChangePasswordForm,
    RequestResetForm, ResetPasswordForm
)
from app.extensions import db, limiter
from app.models import User, Role
from app.utils.email import send_verification_email
import os


# ===================================================
# HELPER FUNCTIONS
# ===================================================

def generate_reset_token(email):
    """Generera token för lösenordsåterställning."""
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    return serializer.dumps(email, salt='password-reset-salt')


def verify_reset_token(token, expiration=3600):
    """Verifiera token för lösenordsåterställning."""
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        email = serializer.loads(token, salt='password-reset-salt', max_age=expiration)
        return email
    except:
        return None


# ===================================================
# AUTHENTICATION ROUTES
# ===================================================

@auth_bp.route('/login', methods=['GET', 'POST'])
@limiter.limit("30 per 15 minutes")
def login():
    """Login-sida."""
    if current_user.is_authenticated:
        return redirect(url_for('blog.index'))
    
    form = LoginForm()
    
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        
        if user and check_password_hash(user.password, form.password.data):
            # KRITISKT: Kolla email-verifiering
            if not user.email_verified:
                flash('Du måste verifiera din email innan du kan logga in.', 'warning')
                return render_template('auth/login.html', form=form, unverified_email=user.email)
            
            # Kolla 2FA
            if user.two_factor_enabled:
                # Spara user_id i session för 2FA-verifiering
                session['2fa_user_id'] = user.id
                session['2fa_remember'] = form.remember_me.data
                return redirect(url_for('auth.verify_2fa'))
            
            login_user(user, remember=form.remember_me.data)
            next_page = request.args.get('next')
            flash('Inloggning lyckades!', 'success')
            return redirect(next_page) if next_page else redirect(url_for('blog.index'))
        else:
            flash('Felaktig email eller lösenord.', 'danger')
    
    return render_template('auth/login.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    """Logga ut användare."""
    logout_user()
    flash('Du har loggats ut.', 'info')
    return redirect(url_for('blog.index'))


@auth_bp.route('/register', methods=['GET', 'POST'])
@limiter.limit("10 per hour")
def register():
    """Registreringssida."""
    if current_user.is_authenticated:
        return redirect(url_for('blog.index'))
    
    form = RegisterForm()
    
    if form.validate_on_submit():
        # Kontrollera om användare redan finns
        existing_user = User.query.filter_by(email=form.email.data.lower()).first()
        if existing_user:
            flash('E-postadressen är redan registrerad.', 'danger')
            return render_template('auth/register.html', form=form)
        
        # Skapa ny användare
        user = User(
            name=form.name.data,
            email=form.email.data.lower(),
            password=generate_password_hash(form.password.data),
            email_verified=False  # VIKTIGT: Inte verifierad
        )
        
        # Generera verifieringstoken
        token = user.generate_verification_token()
        
        # Lägg till user-roll
        user_role = Role.query.filter_by(name='user').first()
        if user_role:
            user.roles.append(user_role)
        
        db.session.add(user)
        db.session.commit()
        
        # Generera verifieringslänk
        verification_url = url_for('auth.verify_email', token=token, _external=True)
        
        # Försök skicka email
        email_sent = send_verification_email(user.email, verification_url)

        if email_sent:
            flash('Registrering lyckades! Kolla din email för verifieringslänk.', 'success')
        else:
            # Fallback om email failar - skriv ut i konsolen (endast development)
            import os
            if os.environ.get('FLASK_ENV') == 'development':
                print(f"\n{'='*60}")
                print(f"EMAIL KUNDE INTE SKICKAS - VERIFIERINGSLÄNK FÖR: {user.email}")
                print(f"{verification_url}")
                print(f"{'='*60}\n")

            flash('Konto skapat men verifieringsemail kunde inte skickas. Kontakta support.', 'warning')
        
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html', form=form)


# ===================================================
# PROFILE ROUTES
# ===================================================

@auth_bp.route('/profile')
@login_required
def profile():
    """Visa användarprofil."""
    # Hämta användarstatistik
    from app.models import BlogPost, Comment
    
    post_count = BlogPost.query.filter_by(author_id=current_user.id).count()
    comment_count = Comment.query.filter_by(author_id=current_user.id).count()
    
    return render_template('auth/profile.html',
                         post_count=post_count,
                         comment_count=comment_count)


@auth_bp.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    """Redigera profil."""
    form = ProfileForm(obj=current_user)
    
    if form.validate_on_submit():
        # Kontrollera om email redan används av annan användare
        if form.email.data.lower() != current_user.email:
            existing_user = User.query.filter_by(email=form.email.data.lower()).first()
            if existing_user:
                flash('E-postadressen används redan.', 'danger')
                return render_template('auth/edit_profile.html', form=form)
        
        current_user.name = form.name.data
        current_user.email = form.email.data.lower()
        
        db.session.commit()
        flash('Profil uppdaterad!', 'success')
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/edit_profile.html', form=form)


@auth_bp.route('/profile/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    """Byt lösenord."""
    form = ChangePasswordForm()
    
    if form.validate_on_submit():
        # Verifiera nuvarande lösenord
        if not check_password_hash(current_user.password, form.current_password.data):
            flash('Fel nuvarande lösenord.', 'danger')
            return render_template('auth/change_password.html', form=form)
        
        # Uppdatera lösenord
        current_user.password = generate_password_hash(form.new_password.data)
        db.session.commit()
        
        flash('Lösenord uppdaterat!', 'success')
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/change_password.html', form=form)


# ===================================================
# PASSWORD RESET
# ===================================================

@auth_bp.route('/reset-request', methods=['GET', 'POST'])
@limiter.limit("3 per hour")
def request_reset():
    """Begär lösenordsåterställning."""
    if current_user.is_authenticated:
        return redirect(url_for('blog.index'))
    
    form = RequestResetForm()
    
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        
        if user:
            token = generate_reset_token(user.email)
            reset_url = url_for('auth.reset_password', token=token, _external=True)
            
            # Försök skicka email
            from app.utils.email import send_password_reset_email
            email_sent = send_password_reset_email(user.email, reset_url)
            
            if not email_sent:
                # Fallback om email failar - visa i konsol (endast development)
                import os
                if os.environ.get('FLASK_ENV') == 'development':
                    print(f"\n{'='*60}")
                    print(f"🔑 PASSWORD RESET LÄNK FÖR: {user.email}")
                    print(f"{reset_url}")
                    print(f"{'='*60}\n")
        
        # Visa alltid samma meddelande (säkerhet - avslöja inte om email finns)
        flash('Om e-postadressen finns kommer du att få instruktioner via email.', 'info')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/request_reset.html', form=form)


@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """Återställ lösenord med token."""
    if current_user.is_authenticated:
        return redirect(url_for('blog.index'))
    
    email = verify_reset_token(token)
    if not email:
        flash('Länken är ogiltig eller har gått ut.', 'danger')
        return redirect(url_for('auth.request_reset'))
    
    form = ResetPasswordForm()
    
    if form.validate_on_submit():
        user = User.query.filter_by(email=email).first()
        if user:
            user.password = generate_password_hash(form.password.data)
            db.session.commit()
            flash('Lösenord återställt! Du kan nu logga in.', 'success')
            return redirect(url_for('auth.login'))
    
    return render_template('auth/reset_password.html', form=form)

# ===================================================
# EMAIL VERIFICATION
# ===================================================

@auth_bp.route('/verify-email/<token>')
def verify_email(token):
    """Verifiera email med token."""
    user = User.query.filter_by(email_verification_token=token).first()
    
    if not user:
        flash('Ogiltig verifieringslänk.', 'danger')
        return redirect(url_for('auth.login'))
    
    # Kolla om token utgått (24 timmar)
    if user.email_verification_sent_at:
        from datetime import timedelta
        
        # Säkerställ att båda är timezone-aware
        sent_at = user.email_verification_sent_at
        if sent_at.tzinfo is None:
            sent_at = sent_at.replace(tzinfo=timezone.utc)
        
        expiry = sent_at + timedelta(hours=24)
        now = datetime.now(timezone.utc)
        
        if now > expiry:
            flash('Verifieringslänken har utgått. Begär en ny.', 'warning')
            return redirect(url_for('auth.resend_verification'))
    
    # Verifiera email
    user.verify_email()
    db.session.commit()
    
    flash('Din email har verifierats! Du kan nu logga in.', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/resend-verification', methods=['GET', 'POST'])
def resend_verification():
    """Skicka om verifieringsemail."""
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email.lower()).first()
        
        if user and not user.email_verified:
            # Generera nytt token
            token = user.generate_verification_token()
            db.session.commit()
            
            # Visa länken i konsolen
            verification_url = url_for('auth.verify_email', token=token, _external=True)
            
            flash('Nytt verifieringsemail skickat! Kolla konsolen.', 'success')
        else:
            flash('Email-adress inte hittad eller redan verifierad.', 'info')
        
        return redirect(url_for('auth.login'))
    
    return render_template('auth/resend_verification.html')

# ===================================================
# TWO-FACTOR AUTHENTICATION (2FA)
# ===================================================

@auth_bp.route('/profile/2fa/setup', methods=['GET', 'POST'])
@login_required
def setup_2fa():
    """Setup 2FA."""
    from app.auth.forms import TwoFactorSetupForm
    import qrcode
    import io
    import base64
    
    if current_user.two_factor_enabled:
        flash('2FA är redan aktiverat.', 'info')
        return redirect(url_for('auth.profile'))
    
    form = TwoFactorSetupForm()
    
    # Generera secret om det inte finns OCH spara
    if not current_user.two_factor_secret:
        import pyotp
        current_user.two_factor_secret = pyotp.random_base32()
        db.session.commit()
    else:
        # Använd befintlig secret - generera INTE ny
        pass
    
    # Generera QR-kod
    totp_uri = current_user.get_totp_uri()
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(totp_uri)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    qr_code_data = base64.b64encode(buffer.getvalue()).decode()
    
    if form.validate_on_submit():

        if current_user.verify_totp(form.code.data):
            # Aktivera 2FA och generera backup-koder
            backup_codes = current_user.enable_two_factor()
            db.session.commit()

            flash('2FA aktiverat!', 'success')
            return render_template('auth/2fa_backup_codes.html', 
                                 backup_codes=backup_codes)
        else:
            flash('Ogiltig kod. Försök igen.', 'danger')
    
    return render_template('auth/2fa_setup.html', 
                         form=form, 
                         qr_code=qr_code_data,
                         secret=current_user.two_factor_secret)


@auth_bp.route('/profile/2fa/disable', methods=['POST'])
@login_required
def disable_2fa():
    """Stäng av 2FA."""
    current_user.disable_two_factor()
    db.session.commit()
    
    flash('2FA har stängts av.', 'info')
    return redirect(url_for('auth.profile'))


@auth_bp.route('/2fa-verify', methods=['GET', 'POST'])
def verify_2fa():
    """Verifiera 2FA-kod vid inloggning."""
    from app.auth.forms import TwoFactorLoginForm
    
    # Kolla att användaren finns i session
    user_id = session.get('2fa_user_id')
    if not user_id:
        flash('Session har gått ut. Logga in igen.', 'warning')
        return redirect(url_for('auth.login'))
    
    user = User.query.get(user_id)
    if not user:
        flash('Användare hittades inte.', 'danger')
        return redirect(url_for('auth.login'))
    
    form = TwoFactorLoginForm()
    
    if form.validate_on_submit():
        code = form.code.data.replace('-', '').replace(' ', '')
        
        # Försök med TOTP först
        if user.verify_totp(code):
            login_user(user, remember=session.get('2fa_remember', False))
            session.pop('2fa_user_id', None)
            session.pop('2fa_remember', None)
            
            flash('Inloggning lyckades!', 'success')
            return redirect(url_for('blog.index'))
        
        # Försök med backup-kod
        elif user.verify_backup_code(code):
            db.session.commit()
            
            login_user(user, remember=session.get('2fa_remember', False))
            session.pop('2fa_user_id', None)
            session.pop('2fa_remember', None)
            
            flash('Inloggning lyckades med backup-kod!', 'success')
            return redirect(url_for('blog.index'))
        
        else:
            # Bättre felmeddelande
            if len(code) == 8:
                flash('Ogiltig backup-kod. Kontrollera att du skrivit rätt.', 'danger')
            else:
                flash('Ogiltig verifieringskod från appen. Försök igen.', 'danger')
    
    return render_template('auth/2fa_verify.html', form=form)