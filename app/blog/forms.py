# app/blog/forms.py
# ===================================================
# 📝 CuriousPaths - Blog Forms
# ===================================================
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, TextAreaField, SelectField, SelectMultipleField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Optional
from wtforms.widgets import CheckboxInput, ListWidget
from wtforms import StringField, TextAreaField, SelectField, SelectMultipleField, BooleanField, SubmitField, DateTimeLocalField
from wtforms.validators import DataRequired, Length, Optional


class BlogPostForm(FlaskForm):
    """Formulär för att skapa/redigera blogginlägg."""
    
    title = StringField('Titel', validators=[
        DataRequired(message='Titel krävs'),
        Length(min=3, max=200, message='Titel måste vara 3-200 tecken')
    ])
    
    subtitle = StringField('Underrubrik', validators=[
        Optional(),
        Length(max=300, message='Underrubrik får max vara 300 tecken')
    ])
    
    body = TextAreaField('Innehåll', validators=[
        DataRequired(message='Innehåll krävs')
    ])
    
    from wtforms.validators import NumberRange

    category = SelectField('Kategori', coerce=int, validators=[
        DataRequired(message='Välj en kategori'),
        NumberRange(min=1, message='Välj en kategori')
    ])
    
    tags = SelectMultipleField('Taggar', coerce=int, validators=[Optional()])
    
    image = FileField('Huvudbild', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'webp', 'gif'], 'Endast bildfiler tillåtna.')
    ])
    
    is_published = BooleanField('Publicera direkt', default=True)
    
    published_at = DateTimeLocalField('Publiceringsdatum (om ej direkt)', 
                                      format='%Y-%m-%dT%H:%M',
                                      validators=[Optional()])
    
    submit = SubmitField('Spara')


class CategoryForm(FlaskForm):
    """Formulär för att skapa/redigera kategorier."""
    
    name = StringField('URL-namn (slug)', validators=[
        DataRequired(message='URL-namn krävs'),
        Length(min=2, max=50, message='URL-namn måste vara 2-50 tecken')
    ])
    
    title = StringField('Visningsnamn', validators=[
        DataRequired(message='Visningsnamn krävs'),
        Length(min=2, max=100, message='Visningsnamn måste vara 2-100 tecken')
    ])
    
    description = TextAreaField('Beskrivning', validators=[Optional()])
    
    image = FileField('Kategoribild', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'webp', 'gif'], 'Endast bildfiler tillåtna.')
    ])
    
    submit = SubmitField('Spara')


class TagForm(FlaskForm):
    """Formulär för att skapa/redigera taggar."""
    
    name = StringField('Taggnamn', validators=[
        DataRequired(message='Taggnamn krävs'),
        Length(min=2, max=50, message='Taggnamn måste vara 2-50 tecken')
    ])
    
    submit = SubmitField('Spara')


class CommentForm(FlaskForm):
    """Formulär för att skriva kommentarer."""
    
    text = TextAreaField('Din kommentar', validators=[
        DataRequired(message='Kommentar krävs'),
        Length(min=3, max=1000, message='Kommentar måste vara 3-1000 tecken')
    ])
    
    submit = SubmitField('Skicka kommentar')


class SearchForm(FlaskForm):
    """Formulär för sökning."""
    
    query = StringField('Sök', validators=[Optional()])
    category = SelectField('Kategori', coerce=int, validators=[Optional()])
    tags = SelectMultipleField('Taggar', coerce=int, validators=[Optional()])
    
    submit = SubmitField('Sök')