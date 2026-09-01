# app/admin/routes.py
# ===================================================
# 🛠️ CuriousPaths - Admin Routes
# ===================================================
from datetime import datetime, timezone, timedelta
from flask import render_template, redirect, url_for, flash, request, abort, current_app
from flask_login import login_required, current_user
from sqlalchemy import func, desc

from app.admin import admin_bp
from app.extensions import db
from app.models import BlogPost, Category, Tag, Comment, User, Role
from app.utils.decorators import admin_required


# ===================================================
# 📊 DASHBOARD
# ===================================================

@admin_bp.route('/')
@login_required
@admin_required
def dashboard():
    """Admin dashboard med statistik."""
    from pathlib import Path
    
    # Räkna totalt
    total_posts = BlogPost.query.count()
    published_posts = BlogPost.query.filter_by(is_published=True).count()
    draft_posts = total_posts - published_posts
    total_comments = Comment.query.count()
    pending_comments = Comment.query.filter_by(approved=False).count()
    total_users = User.query.count()
    total_categories = Category.query.count()
    total_tags = Tag.query.count()
    
    # Total visningar
    total_views = db.session.query(func.sum(BlogPost.views)).scalar() or 0
    
    # Senaste inläggen
    recent_posts = BlogPost.query.order_by(desc(BlogPost.created_at)).limit(5).all()
    
    # Senaste kommentarerna
    recent_comments = Comment.query.order_by(desc(Comment.created_at)).limit(5).all()
    
    # Mest visade inlägg
    popular_posts = BlogPost.query.order_by(desc(BlogPost.views)).limit(5).all()
    
    # Räkna media-filer
    uploads_path = Path(current_app.static_folder) / 'uploads' / 'blog'
    media_count = 0
    if uploads_path.exists():
        media_count = len([f for f in uploads_path.glob('*') if f.suffix.lower() in ['.jpg', '.jpeg', '.png', '.gif', '.webp']])
        
    # Statistik senaste 30 dagarna
    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    posts_last_month = BlogPost.query.filter(BlogPost.created_at >= thirty_days_ago).count()
    comments_last_month = Comment.query.filter(Comment.created_at >= thirty_days_ago).count()
    
    return render_template('admin/dashboard.html',
                         total_posts=total_posts,
                         published_posts=published_posts,
                         draft_posts=draft_posts,
                         total_comments=total_comments,
                         pending_comments=pending_comments,
                         total_users=total_users,
                         total_categories=total_categories,
                         total_tags=total_tags,
                         total_views=total_views,
                         recent_posts=recent_posts,
                         recent_comments=recent_comments,
                         media_count=media_count,
                         popular_posts=popular_posts,
                         posts_last_month=posts_last_month,
                         comments_last_month=comments_last_month)


# ===================================================
# 📝 HANTERA INLÄGG
# ===================================================

@admin_bp.route('/posts')
@login_required
@admin_required
def manage_posts():
    """Hantera alla blogginlägg."""
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    category_id = request.args.get('category', type=int)
    search = request.args.get('search', '')
    
    # Bygg query
    query = BlogPost.query
    
    # Filtrera på status
    if status == 'published':
        query = query.filter_by(is_published=True)
    elif status == 'draft':
        query = query.filter_by(is_published=False)
    
    # Filtrera på kategori
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    # Sök i titel
    if search:
        query = query.filter(BlogPost.title.ilike(f'%{search}%'))
    
    # Sortera och paginera
    posts = query.order_by(BlogPost.created_at.desc()).paginate(
        page=page, 
        per_page=20, 
        error_out=False
    )
    
    # Hämta kategorier för filtret
    categories = Category.query.order_by(Category.title).all()
    
    return render_template('admin/manage_posts.html',
                         posts=posts,
                         categories=categories,
                         selected_status=status,
                         selected_category=category_id,
                         search=search)


# ===================================================
# 📁 HANTERA KATEGORIER
# ===================================================

@admin_bp.route('/categories')
@login_required
@admin_required
def manage_categories():
    """Hantera kategorier."""
    categories = Category.query.order_by(Category.title).all()
    return render_template('admin/manage_categories.html', categories=categories)

@admin_bp.route('/categories/delete/<int:category_id>', methods=['POST'])
@login_required
@admin_required
def delete_category(category_id):
    """Radera kategori."""
    category = Category.query.get_or_404(category_id)
    
    # Kontrollera att inga inlägg använder kategorin
    if category.posts.count() > 0:
        flash(f'Kan inte radera kategorin "{category.title}" - den används av {category.posts.count()} inlägg.', 'danger')
        return redirect(url_for('admin.manage_categories'))
    
    db.session.delete(category)
    db.session.commit()
    flash(f'Kategori "{category.title}" raderad.', 'success')
    return redirect(url_for('admin.manage_categories'))

# ===================================================
# SKAPA/REDIGERA KATEGORIER
# ===================================================

@admin_bp.route('/categories/new', methods=['GET', 'POST'])
@login_required
@admin_required
def new_category():
    """Skapa ny kategori."""
    from app.blog.forms import CategoryForm
    from app.utils.helpers import generate_slug, make_unique_slug
    from app.utils.image_utils import save_image
    
    form = CategoryForm()
    
    if form.validate_on_submit():
        # Generera name (slug) från title eller använd angivet name
        if form.name.data:
            name = generate_slug(form.name.data)
        else:
            name = generate_slug(form.title.data)
        
        # Gör name unikt (Category använder 'name' som slug)
        name = make_unique_slug(Category, name, field='name')
        
        # Spara bild om uppladdad
        image_path = None
        if form.image.data:
            image_path = save_image(form.image.data, folder='uploads/categories')
        
        category = Category(
            name=name,
            title=form.title.data,
            description=form.description.data,
            image=image_path
        )
        
        db.session.add(category)
        db.session.commit()
        
        flash(f'Kategori "{category.title}" skapad!', 'success')
        return redirect(url_for('admin.manage_categories'))
    
    return render_template('admin/category_form.html', form=form, title='Ny kategori')


@admin_bp.route('/categories/edit/<int:category_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_category(category_id):
    """Redigera kategori."""
    from app.blog.forms import CategoryForm
    from app.utils.helpers import generate_slug, make_unique_slug
    from app.utils.image_utils import save_image, delete_image
    
    category = Category.query.get_or_404(category_id)
    form = CategoryForm(obj=category)
    
    if form.validate_on_submit():
        # Uppdatera name om ändrat
        if form.name.data and form.name.data != category.name:
            name = generate_slug(form.name.data)
            category.name = make_unique_slug(Category, name, field='name', id=category.id)
        elif form.title.data != category.title:
            # Om titel ändrats men inte name, generera nytt name från titel
            name = generate_slug(form.title.data)
            category.name = make_unique_slug(Category, name, field='name', id=category.id)
        
        # Hantera bild
        if form.image.data:
            if category.image:
                delete_image(category.image)
            category.image = save_image(form.image.data, folder='uploads/categories')
        
        category.title = form.title.data
        category.description = form.description.data
        
        db.session.commit()
        flash(f'Kategori "{category.title}" uppdaterad!', 'success')
        return redirect(url_for('admin.manage_categories'))
    
    return render_template('admin/category_form.html', form=form, category=category, title='Redigera kategori')


# ===================================================
# SKAPA/REDIGERA TAGGAR
# ===================================================

@admin_bp.route('/tags/new', methods=['GET', 'POST'])
@login_required
@admin_required
def new_tag():
    """Skapa ny tagg."""
    from app.blog.forms import TagForm
    from app.utils.helpers import generate_slug, make_unique_slug
    
    form = TagForm()
    
    if form.validate_on_submit():
        slug = generate_slug(form.name.data)
        slug = make_unique_slug(Tag, slug, field='slug')
        
        tag = Tag(
            name=form.name.data,
            slug=slug
        )
        
        db.session.add(tag)
        db.session.commit()
        
        flash(f'Tagg "#{tag.name}" skapad!', 'success')
        return redirect(url_for('admin.manage_tags'))
    
    return render_template('admin/tag_form.html', form=form, title='Ny tagg')


@admin_bp.route('/tags/edit/<int:tag_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_tag(tag_id):
    """Redigera tagg."""
    from app.blog.forms import TagForm
    from app.utils.helpers import generate_slug, make_unique_slug
    
    tag = Tag.query.get_or_404(tag_id)
    form = TagForm(obj=tag)
    
    if form.validate_on_submit():
        if form.name.data != tag.name:
            slug = generate_slug(form.name.data)
            tag.slug = make_unique_slug(Tag, slug, field='slug', id=tag.id)
        
        tag.name = form.name.data
        
        db.session.commit()
        flash(f'Tagg "#{tag.name}" uppdaterad!', 'success')
        return redirect(url_for('admin.manage_tags'))
    
    return render_template('admin/tag_form.html', form=form, tag=tag, title='Redigera tagg')


# ===================================================
# BULK-ÅTGÄRDER FÖR INLÄGG
# ===================================================

@admin_bp.route('/posts/bulk-action', methods=['POST'])
@login_required
@admin_required
def bulk_action():
    """Utför bulk-åtgärd på inlägg."""
    action = request.form.get('action')
    post_ids = request.form.getlist('post_ids')
    
    if not post_ids:
        flash('Inga inlägg valda.', 'warning')
        return redirect(url_for('admin.manage_posts'))
    
    post_ids = [int(pid) for pid in post_ids]
    posts = BlogPost.query.filter(BlogPost.id.in_(post_ids)).all()
    
    if action == 'publish':
        # Publicera NU, oavsett tidigare schemalagt datum - en medveten override
        for post in posts:
            post.is_published = True
            post.published_at = datetime.now(timezone.utc)
        db.session.commit()
        flash(f'{len(posts)} inlägg publicerade!', 'success')
        
    elif action == 'unpublish':
        for post in posts:
            post.is_published = False
        db.session.commit()
        flash(f'{len(posts)} inlägg avpublicerade!', 'success')
        
    elif action == 'delete':
        from app.utils.image_utils import delete_image
        for post in posts:
            if post.image:
                delete_image(post.image)
            db.session.delete(post)
        db.session.commit()
        flash(f'{len(posts)} inlägg raderade!', 'info')
    
    return redirect(url_for('admin.manage_posts'))


# ===================================================
# 🏷️ HANTERA TAGGAR
# ===================================================

@admin_bp.route('/tags')
@login_required
@admin_required
def manage_tags():
    """Hantera taggar."""
    tags = Tag.query.order_by(Tag.name).all()
    return render_template('admin/manage_tags.html', tags=tags)


@admin_bp.route('/tags/delete/<int:tag_id>', methods=['POST'])
@login_required
@admin_required
def delete_tag(tag_id):
    """Radera tagg."""
    tag = Tag.query.get_or_404(tag_id)
    
    db.session.delete(tag)
    db.session.commit()
    flash(f'Tagg "#{tag.name}" raderad.', 'success')
    return redirect(url_for('admin.manage_tags'))


# ===================================================
# 💬 HANTERA KOMMENTARER
# ===================================================

@admin_bp.route('/comments')
@login_required
@admin_required
def manage_comments():
    """Lista alla kommentarer."""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # Filter
    status = request.args.get('status', '')
    
    query = Comment.query
    
    if status == 'pending':
        query = query.filter_by(approved=False)
    elif status == 'approved':
        query = query.filter_by(approved=True)
    
    query = query.order_by(desc(Comment.created_at))
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    comments = pagination.items
    
    return render_template('admin/manage_comments.html',
                         comments=comments,
                         pagination=pagination,
                         status=status)


@admin_bp.route('/comments/approve/<int:comment_id>', methods=['POST'])
@login_required
@admin_required
def approve_comment(comment_id):
    """Godkänn kommentar."""
    comment = Comment.query.get_or_404(comment_id)
    comment.approved = True
    db.session.commit()
    flash('Kommentar godkänd.', 'success')
    return redirect(url_for('admin.manage_comments'))


@admin_bp.route('/comments/delete/<int:comment_id>', methods=['POST'])
@login_required
@admin_required
def delete_comment(comment_id):
    """Radera kommentar."""
    comment = Comment.query.get_or_404(comment_id)
    db.session.delete(comment)
    db.session.commit()
    flash('Kommentar raderad.', 'info')
    return redirect(url_for('admin.manage_comments'))


# ===================================================
# 👥 HANTERA ANVÄNDARE
# ===================================================

@admin_bp.route('/users')
@login_required
@admin_required
def manage_users():
    """Lista alla användare."""
    users = User.query.order_by(User.email).all()
    roles = Role.query.all()
    return render_template('admin/manage_users.html', users=users, roles=roles)


@admin_bp.route('/users/toggle-role/<int:user_id>/<role_name>', methods=['POST'])
@login_required
@admin_required
def toggle_user_role(user_id, role_name):
    """Lägg till/ta bort roll från användare."""
    user = User.query.get_or_404(user_id)
    role = Role.query.filter_by(name=role_name).first_or_404()
    
    if role in user.roles:
        user.roles.remove(role)
        flash(f'Roll "{role_name}" borttagen från {user.email}.', 'info')
    else:
        user.roles.append(role)
        flash(f'Roll "{role_name}" tillagd till {user.email}.', 'success')
    
    db.session.commit()
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/users/delete/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    """Ta bort användare."""
    user = User.query.get_or_404(user_id)
    
    # Förhindra att radera sig själv
    if user.id == current_user.id:
        flash('Du kan inte radera ditt eget konto.', 'danger')
        return redirect(url_for('admin.manage_users'))
    
    # Förhindra att radera sista admin
    if user.has_role('admin'):
        admin_count = User.query.join(User.roles).filter(Role.name == 'admin').count()
        if admin_count <= 1:
            flash('Du kan inte radera den sista admin-användaren.', 'danger')
            return redirect(url_for('admin.manage_users'))
    
    # Radera användare
    name = user.name
    db.session.delete(user)
    db.session.commit()
    
    flash(f'Användare "{name}" raderad.', 'success')
    return redirect(url_for('admin.manage_users'))

# ===================================================
# MEDIA-BIBLIOTEK
# ===================================================

@admin_bp.route('/media')
@login_required
@admin_required
def media_library():
    """Visa media-biblioteket."""
    import os
    from pathlib import Path
    from datetime import datetime
    
    # Hämta filter-parametrar
    search = request.args.get('search', '')
    date_filter = request.args.get('date', '')
    page = request.args.get('page', 1, type=int)
    
    # Sökväg till uploads
    uploads_path = Path(current_app.static_folder) / 'uploads' / 'blog'
    
    images = []
    
    if uploads_path.exists():
        for file_path in uploads_path.glob('*'):
            if file_path.suffix.lower() in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
                # Hämta filinformation
                stats = file_path.stat()
                file_url = f'uploads/blog/{file_path.name}'
                
                # Sök efter vilka inlägg som använder bilden
                posts_using = BlogPost.query.filter(BlogPost.image == file_url).all()
                
                image_info = {
                    'filename': file_path.name,
                    'url': file_url,
                    'size': stats.st_size,
                    'created': datetime.fromtimestamp(stats.st_ctime),
                    'modified': datetime.fromtimestamp(stats.st_mtime),
                    'posts_using': posts_using
                }
                
                # Filtrera på sökning
                if search and search.lower() not in file_path.name.lower():
                    continue
                
                # Filtrera på datum
                if date_filter:
                    file_date = datetime.fromtimestamp(stats.st_ctime).strftime('%Y-%m')
                    if file_date != date_filter:
                        continue
                
                images.append(image_info)
    
    # Sortera efter datum (nyast först)
    images.sort(key=lambda x: x['modified'], reverse=True)
    
    # Enkel pagination
    per_page = 24
    total = len(images)
    start = (page - 1) * per_page
    end = start + per_page
    paginated_images = images[start:end]
    
    # Skapa pagination-object
    from math import ceil
    pages = ceil(total / per_page)
    
    # Hämta unika månader för filter
    months = sorted(set(img['created'].strftime('%Y-%m') for img in images), reverse=True)
    
    return render_template('admin/media_library.html',
                         images=paginated_images,
                         months=months,
                         total=total,
                         page=page,
                         pages=pages,
                         search=search,
                         date_filter=date_filter)


@admin_bp.route('/media/delete/<path:filename>', methods=['POST'])
@login_required
@admin_required
def delete_media(filename):
    """Radera en bild från media-biblioteket."""
    from pathlib import Path
    from app.utils.image_utils import delete_image
    
    file_path = f'uploads/blog/{filename}'
    
    # Kolla om bilden används av något inlägg
    posts_using = BlogPost.query.filter(BlogPost.image == file_path).all()
    
    if posts_using:
        post_titles = ', '.join([p.title for p in posts_using])
        flash(f'Bilden kan inte raderas - den används av följande inlägg: {post_titles}', 'danger')
        return redirect(url_for('admin.media_library'))
    
    # Radera bilden
    full_path = Path(current_app.static_folder) / file_path
    if full_path.exists():
        full_path.unlink()
        flash(f'Bild "{filename}" raderad!', 'success')
    else:
        flash('Bilden hittades inte.', 'warning')
    
    return redirect(url_for('admin.media_library'))


@admin_bp.route('/media/bulk-delete', methods=['POST'])
@login_required
@admin_required
def bulk_delete_media():
    """Radera flera bilder samtidigt."""
    from pathlib import Path

    filenames = request.form.getlist('filenames')

    if not filenames:
        flash('Inga bilder valda.', 'warning')
        return redirect(url_for('admin.media_library'))

    deleted = 0
    skipped = []

    for filename in filenames:
        file_path = f'uploads/blog/{filename}'
        posts_using = BlogPost.query.filter(BlogPost.image == file_path).all()

        if posts_using:
            skipped.append(filename)
            continue

        full_path = Path(current_app.static_folder) / file_path
        if full_path.exists():
            full_path.unlink()
            deleted += 1

    if deleted:
        flash(f'{deleted} bild(er) raderade!', 'success')
    if skipped:
        flash(f'{len(skipped)} bild(er) kunde inte raderas - används av inlägg: {", ".join(skipped)}', 'warning')

    return redirect(url_for('admin.media_library'))

@admin_bp.route('/media/usage/<path:filename>')
@login_required
@admin_required
def media_usage(filename):
    """Hämta info om vilka inlägg som använder en bild (AJAX)."""
    file_path = f'uploads/blog/{filename}'
    posts = BlogPost.query.filter(BlogPost.image == file_path).all()
    
    posts_data = [{
        'id': post.id,
        'title': post.title,
        'slug': post.slug,
        'url': url_for('blog.show_post', slug=post.slug)
    } for post in posts]
    
    return {'posts': posts_data}

@admin_bp.route('/media/list')
@login_required
@admin_required
def media_list():
    """Lista alla bilder för media-picker (AJAX)."""
    from pathlib import Path
    from flask import jsonify
    
    search = request.args.get('search', '')
    uploads_path = Path(current_app.static_folder) / 'uploads' / 'blog'
    
    images = []
    
    if uploads_path.exists():
        for file_path in uploads_path.glob('*'):
            if file_path.suffix.lower() in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
                # Filtrera på sökning
                if search and search.lower() not in file_path.name.lower():
                    continue
                
                images.append({
                    'filename': file_path.name,
                    'url': f'uploads/blog/{file_path.name}'
                })
    
    # Sortera alfabetiskt
    images.sort(key=lambda x: x['filename'])
    
    return jsonify({'images': images})  # VIKTIGT: jsonify()