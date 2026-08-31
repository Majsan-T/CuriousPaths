# app/commands.py
import click
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

from app.extensions import db
from app.models import Role, User, Category, Tag
from app.utils.helpers import generate_slug


@click.command('init-db')
@with_appcontext
def init_db():
    """Skapa grundläggande roller."""
    roles = ['admin', 'user']
    
    for role_name in roles:
        if not Role.query.filter_by(name=role_name).first():
            role = Role(name=role_name)
            db.session.add(role)
            click.echo(f'✅ Roll skapad: {role_name}')
    
    db.session.commit()
    click.echo('✅ Databas initierad!')


@click.command('create-admin')
@with_appcontext
def create_admin():
    """Skapa admin-användare."""
    email = click.prompt('E-post', type=str)
    name = click.prompt('Namn', type=str)
    password = click.prompt('Lösenord', type=str, hide_input=True, confirmation_prompt=True)
    
    # Kontrollera om användare redan finns
    if User.query.filter_by(email=email).first():
        click.echo('❌ Användare finns redan!')
        return
    
    # Skapa användare
    user = User(
        email=email,
        name=name,
        password=generate_password_hash(password)
    )
    
    # Lägg till admin-roll
    admin_role = Role.query.filter_by(name='admin').first()
    if admin_role:
        user.roles.append(admin_role)
    
    db.session.add(user)
    db.session.commit()
    
    click.echo(f'✅ Admin skapad: {email}')


@click.command('seed-categories')
@with_appcontext
def seed_categories():
    """Skapa testkategorier för bloggen."""
    categories_data = [
        {
            'name': 'webbutveckling',
            'title': 'Webbutveckling',
            'description': 'HTML, CSS, JavaScript, Flask och moderna webbtekniker'
        },
        {
            'name': 'python',
            'title': 'Python',
            'description': 'Allt om Python-programmering'
        },
        {
            'name': 'personligt',
            'title': 'Personligt',
            'description': 'Tankar och reflektioner från min resa som utvecklare'
        },
        {
            'name': 'tutorials',
            'title': 'Tutorials',
            'description': 'Steg-för-steg guider och genomgångar'
        }
    ]
    
    for cat_data in categories_data:
        # Kolla om kategorin redan finns
        if not Category.query.filter_by(name=cat_data['name']).first():
            category = Category(**cat_data)
            db.session.add(category)
            click.echo(f'✅ Kategori skapad: {cat_data["title"]}')
        else:
            click.echo(f'⏭️  Kategori finns redan: {cat_data["title"]}')
    
    db.session.commit()
    click.echo('✅ Kategorier skapade!')


@click.command('seed-tags')
@with_appcontext
def seed_tags():
    """Skapa testtaggar för bloggen."""
    tags_data = [
        'flask', 'python', 'html', 'css', 'javascript',
        'bootstrap', 'sql', 'git', 'vscode', 'tutorial',
        'nybörjare', 'avancerat', 'tips', 'guide', 'projekt'
    ]
    
    for tag_name in tags_data:
        # Kolla om taggen redan finns
        if not Tag.query.filter_by(name=tag_name).first():
            tag = Tag(
                name=tag_name,
                slug=generate_slug(tag_name)
            )
            db.session.add(tag)
            click.echo(f'✅ Tagg skapad: {tag_name}')
        else:
            click.echo(f'⏭️  Tagg finns redan: {tag_name}')
    
    db.session.commit()
    click.echo('✅ Taggar skapade!')

@click.command('reset-updated-at')
def reset_updated_at():
    """Nollställ updated_at till created_at för alla inlägg."""
    from app.models import BlogPost
    
    posts = BlogPost.query.all()
    count = 0
    
    for post in posts:
        post.updated_at = post.created_at
        count += 1
    
    db.session.commit()
    click.echo(f'✅ Nollställde updated_at för {count} inlägg.')

@click.command('publish-all')
def publish_all():
    """Publicera alla utkast."""
    from app.models import BlogPost
    from datetime import datetime, timezone
    
    drafts = BlogPost.query.filter_by(is_published=False).all()
    count = 0
    
    for post in drafts:
        post.is_published = True
        if not post.published_at:
            post.published_at = datetime.now(timezone.utc)
        count += 1
    
    db.session.commit()
    click.echo(f'✅ Publicerade {count} utkast.')

@click.command('verify-all-users')
def verify_all_users():
    """Verifiera alla befintliga användare (migration helper)."""
    from app.models import User
    
    users = User.query.filter_by(email_verified=False).all()
    count = 0
    
    for user in users:
        user.email_verified = True
        count += 1
    
    db.session.commit()
    click.echo(f'✅ Verifierade {count} användare.')

def register_commands(app):
    """Registrera alla CLI-kommandon."""
    app.cli.add_command(init_db)
    app.cli.add_command(create_admin)
    app.cli.add_command(seed_categories)
    app.cli.add_command(seed_tags)
    app.cli.add_command(publish_all)
    app.cli.add_command(reset_updated_at)
    app.cli.add_command(verify_all_users)