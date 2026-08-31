# app/pages/forms.py
# ===================================================
# 📧 CuriousPaths - Contact Forms
# ===================================================
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Email, Length


class ContactForm(FlaskForm):
    """Kontaktformulär."""
    
    name = StringField('Namn', validators=[
        DataRequired(message='Namn krävs'),
        Length(min=2, max=100, message='Namn måste vara 2-100 tecken')
    ])
    
    email = StringField('Email', validators=[
        DataRequired(message='Email krävs'),
        Email(message='Ogiltig email-adress')
    ])
    
    subject = StringField('Ämne', validators=[
        DataRequired(message='Ämne krävs'),
        Length(min=3, max=200, message='Ämne måste vara 3-200 tecken')
    ])
    
    message = TextAreaField('Meddelande', validators=[
        DataRequired(message='Meddelande krävs'),
        Length(min=10, max=2000, message='Meddelande måste vara 10-2000 tecken')
    ])
    
    submit = SubmitField('Skicka meddelande')