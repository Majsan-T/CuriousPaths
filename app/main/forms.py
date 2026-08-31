# app/main/forms.py
# ===================================================
# 📝 CuriousPaths - Main Forms
# ===================================================
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Email


class ContactForm(FlaskForm):
    """Kontaktformulär."""
    name = StringField('Namn', validators=[DataRequired(message='Namn krävs')])
    email = StringField('Email', validators=[DataRequired(message='Email krävs'), Email(message='Ogiltig email')])
    subject = StringField('Ämne', validators=[DataRequired(message='Ämne krävs')])
    message = TextAreaField('Meddelande', validators=[DataRequired(message='Meddelande krävs')])
    submit = SubmitField('Skicka')