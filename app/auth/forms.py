# app/auth/forms.py
# ===================================================
# 🔐 CuriousPaths - Authentication Forms
# ===================================================
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError
import re


# ===================================================
# CUSTOM VALIDATORS
# ===================================================

def strong_password(form, field):
    """Validera att lösenordet är starkt nog."""
    password = field.data
    
    if len(password) < 8:
        raise ValidationError('Lösenordet måste vara minst 8 tecken långt.')
    
    if not re.search(r'[A-Z]', password):
        raise ValidationError('Lösenordet måste innehålla minst en stor bokstav.')
    
    if not re.search(r'[a-z]', password):
        raise ValidationError('Lösenordet måste innehålla minst en liten bokstav.')
    
    if not re.search(r'[0-9]', password):
        raise ValidationError('Lösenordet måste innehålla minst en siffra.')


# ===================================================
# FORMS
# ===================================================

class LoginForm(FlaskForm):
    """Login-formulär."""
    
    email = StringField('Email', validators=[
        DataRequired(message='Email krävs'),
        Email(message='Ogiltig email-adress')
    ])
    
    password = PasswordField('Lösenord', validators=[
        DataRequired(message='Lösenord krävs')
    ])
    
    remember_me = BooleanField('Kom ihåg mig')
    
    submit = SubmitField('Logga in')


class RegisterForm(FlaskForm):
    """Registreringsformulär."""
    
    name = StringField('Namn', validators=[
        DataRequired(message='Namn krävs'),
        Length(min=2, max=100, message='Namn måste vara 2-100 tecken')
    ])
    
    email = StringField('Email', validators=[
        DataRequired(message='Email krävs'),
        Email(message='Ogiltig email-adress')
    ])
    
    password = PasswordField('Lösenord', validators=[
        DataRequired(message='Lösenord krävs'),
        strong_password
    ])
    
    confirm_password = PasswordField('Bekräfta lösenord', validators=[
        DataRequired(message='Bekräfta lösenord'),
        EqualTo('password', message='Lösenorden måste matcha')
    ])
    
    submit = SubmitField('Registrera')


class ProfileForm(FlaskForm):
    """Formulär för att redigera profil."""
    
    name = StringField('Namn', validators=[
        DataRequired(message='Namn krävs'),
        Length(min=2, max=100, message='Namn måste vara 2-100 tecken')
    ])
    
    email = StringField('Email', validators=[
        DataRequired(message='Email krävs'),
        Email(message='Ogiltig email-adress')
    ])
    
    submit = SubmitField('Spara ändringar')


class ChangePasswordForm(FlaskForm):
    """Formulär för att byta lösenord."""
    
    current_password = PasswordField('Nuvarande lösenord', validators=[
        DataRequired(message='Nuvarande lösenord krävs')
    ])
    
    new_password = PasswordField('Nytt lösenord', validators=[
        DataRequired(message='Nytt lösenord krävs'),
        strong_password
    ])
    
    confirm_password = PasswordField('Bekräfta nytt lösenord', validators=[
        DataRequired(message='Bekräfta nytt lösenord'),
        EqualTo('new_password', message='Lösenorden måste matcha')
    ])
    
    submit = SubmitField('Byt lösenord')


class RequestResetForm(FlaskForm):
    """Formulär för att begära lösenordsåterställning."""
    
    email = StringField('Email', validators=[
        DataRequired(message='Email krävs'),
        Email(message='Ogiltig email-adress')
    ])
    
    submit = SubmitField('Begär återställning')


class ResetPasswordForm(FlaskForm):
    """Formulär för att återställa lösenord."""
    
    password = PasswordField('Nytt lösenord', validators=[
        DataRequired(message='Lösenord krävs'),
        strong_password
    ])
    
    confirm_password = PasswordField('Bekräfta lösenord', validators=[
        DataRequired(message='Bekräfta lösenord'),
        EqualTo('password', message='Lösenorden måste matcha')
    ])
    
    submit = SubmitField('Återställ lösenord')

class TwoFactorSetupForm(FlaskForm):
    """Formulär för att aktivera 2FA."""
    code = StringField('Verifieringskod från Authenticator-app', 
                      validators=[DataRequired(), Length(min=6, max=6)])
    submit = SubmitField('Aktivera 2FA')


class TwoFactorLoginForm(FlaskForm):
    """Formulär för 2FA vid inloggning."""
    code = StringField('6-siffrig kod eller backup-kod', 
                      validators=[DataRequired(), Length(min=6, max=8)])
    submit = SubmitField('Verifiera')