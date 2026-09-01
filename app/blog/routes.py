# app/blog/routes.py
# ===================================================
# 📝 CuriousPaths - Blog Routes
# ===================================================
from datetime import datetime, timezone
from flask import jsonify, render_template, redirect, session, url_for, flash, request, abort, current_app
from flask_login import login_required, current_user
from flask_wtf import form
from sqlalchemy import or_

from app.blog import blog_bp
from app.blog.forms import BlogPostForm, CategoryForm, TagForm, CommentForm
from app.blog.feed import generate_rss_feed
from app.extensions import db
from app.models import BlogPost, Category, Tag, Comment
from app.utils.decorators import admin_required
from app.utils.helpers import generate_slug, make_unique_slug, sanitize_html, excerpt
from app.utils.image_utils import save_image, delete_image
from app.utils.timezone import from_swedish_time, to_swedish_time
from app.utils.seo import get_post_meta_tags, get_category_meta_tags, get_tag_meta_tags, generate_meta_tags
from app.utils.sitemap import generate_sitemap

# ===================================================
# HELPERS
# ===================================================

def _visible_posts_query():
    """Bas-query för inlägg som faktiskt ska synas publikt just nu."""
    now = datetime.now(timezone.utc)
    return BlogPost.query.filter(
        BlogPost.is_published == True,
        db.or_(BlogPost.published_at == None, BlogPost.published_at <= now)
    )

# ===================================================
# VISA INLÄGG
# ===================================================

@blog_bp.route('//blogg')
@blog_bp.route('/blogg/page/<int:page>')
def index(page=1):
    """Visa alla publicerade blogginlägg."""
    per_page = current_app.config.get('POSTS_PER_PAGE', 12)
    
    # Bas-query: endast publicerade
    query = _visible_posts_query()
    
    # Sortering
    sort = request.args.get('sort', 'created_desc')
    if sort == 'created_asc':
        query = query.order_by(BlogPost.created_at.asc())
    elif sort == 'updated_desc':
        query = query.order_by(BlogPost.updated_at.desc(), BlogPost.created_at.desc())
    else:  # created_desc - standard
        query = query.order_by(BlogPost.created_at.desc())
    
    # Sökning
    search = request.args.get('search', '').strip()
    if search:
        query = query.filter(
            or_(
                BlogPost.title.ilike(f'%{search}%'),
                BlogPost.subtitle.ilike(f'%{search}%'),
                BlogPost.body.ilike(f'%{search}%')
            )
        )
    
    # Kategorifilter
    category_id = request.args.get('category', type=int)
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    # Pagination
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    posts = pagination.items
    
    # Hämta alla kategorier för filter
    categories = Category.query.order_by(Category.title).all()
    
    # Hämta populära taggar (NYTT)
    from sqlalchemy import func
    popular_tags = db.session.query(
        Tag,
        func.count(BlogPost.id).label('post_count')
    ).join(Tag.posts).filter(BlogPost.is_published == True)\
     .group_by(Tag.id)\
     .order_by(func.count(BlogPost.id).desc())\
     .limit(15)\
     .all()
    
    # Formatera för template
    popular_tags_list = []
    max_count = 0
    for tag, count in popular_tags:
        popular_tags_list.append({
            'id': tag.id,
            'name': tag.name,
            'slug': tag.slug,
            'post_count': count
        })
        if count > max_count:
            max_count = count
    
    # SEO meta tags
    meta = generate_meta_tags(
        title="CuriousPaths - Webbutveckling & Programmering",
        description="En blogg om webbutveckling, programmering och livslångt lärande. Tutorials, guider och insikter."
    )
    
    return render_template('blog/blog_list.html',
                         posts=posts,
                         pagination=pagination,
                         categories=categories,
                         popular_tags=popular_tags_list,
                         max_tag_count=max_count if max_count > 0 else 1,
                         search=search,
                         sort=sort,
                         selected_category=category_id,
                         meta=meta)


@blog_bp.route('/post/<int:post_id>')
@blog_bp.route('/post/<slug>')
def show_post(post_id=None, slug=None):
    """Visa ett enskilt blogginlägg."""
    if post_id:
        post = BlogPost.query.get_or_404(post_id)
    else:
        post = BlogPost.query.filter_by(slug=slug).first_or_404()
    
    # Endast publicerade (om inte admin)
    is_admin_viewer = current_user.is_authenticated and current_user.has_role('admin')
    if not post.is_live and not is_admin_viewer:
        abort(404)
    
    # Räkna visning - inte för admin, och max en gång per besökare/session
    is_admin_viewer = current_user.is_authenticated and current_user.has_role('admin')
    viewed_posts = session.get('viewed_posts', [])
    
    if not is_admin_viewer and post.id not in viewed_posts:
        from sqlalchemy import text
        db.session.execute(
            text("UPDATE blog_posts SET views = views + 1 WHERE id = :id"),
            {"id": post.id}
        )
        db.session.commit()
    
        viewed_posts.append(post.id)
        session['viewed_posts'] = viewed_posts
    
    # Kommentarer
    comment_form = CommentForm()
    comments = post.comments.filter_by(approved=True).order_by(Comment.created_at.desc()).all()
    
    # Related posts (NYTT)
    now = datetime.now(timezone.utc)
    related_posts = BlogPost.query.filter(
        BlogPost.id != post.id,
        BlogPost.is_published == True,
        db.or_(BlogPost.published_at == None, BlogPost.published_at <= now)
    )
    
    # Prioritera samma kategori
    if post.category_id:
        related_posts = related_posts.filter_by(category_id=post.category_id)
    
    # Om färre än 3, lägg till från samma taggar
    related_posts_list = related_posts.limit(3).all()
    
    if len(related_posts_list) < 3 and post.tags.count() > 0:
        # Hämta inlägg med samma taggar
        tag_ids = [t.id for t in post.tags.all()]
        additional = BlogPost.query.filter(
            BlogPost.id != post.id,
            BlogPost.is_published == True,
            db.or_(BlogPost.published_at == None, BlogPost.published_at <= now),
            BlogPost.tags.any(Tag.id.in_(tag_ids))
        ).limit(3 - len(related_posts_list)).all()
        
        related_posts_list.extend(additional)
    
    # SEO meta tags
    meta = get_post_meta_tags(post)
    
    return render_template('blog/blog_post.html',
                         post=post,
                         comment_form=comment_form,
                         comments=comments,
                         related_posts=related_posts_list,
                         meta=meta)


@blog_bp.route('/category/<slug>')
def category(slug):
    """Visa inlägg från en kategori."""
    category = Category.query.filter_by(name=slug).first_or_404()
    
    page = request.args.get('page', 1, type=int)
    per_page = current_app.config.get('POSTS_PER_PAGE', 12)
    
    query = _visible_posts_query().filter(BlogPost.category_id == category.id)
    query = query.order_by(BlogPost.created_at.desc())
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    posts = pagination.items
    
    # SEO meta tags
    meta = get_category_meta_tags(category)
    
    return render_template('blog/blog_category.html',
                         category=category,
                         posts=posts,
                         pagination=pagination,
                         meta=meta)


@blog_bp.route('/tag/<slug>')
def tag(slug):
    """Visa inlägg med en viss tagg."""
    tag = Tag.query.filter_by(slug=slug).first_or_404()
    
    page = request.args.get('page', 1, type=int)
    per_page = current_app.config.get('POSTS_PER_PAGE', 12)
    
    now = datetime.now(timezone.utc)
    query = tag.posts.filter(
        BlogPost.is_published == True,
        db.or_(BlogPost.published_at == None, BlogPost.published_at <= now)
    )
    query = query.order_by(BlogPost.created_at.desc())
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    posts = pagination.items
    
    # SEO meta tags
    meta = get_tag_meta_tags(tag)
    
    return render_template('blog/blog_tag.html',
                         tag=tag,
                         posts=posts,
                         pagination=pagination,
                         meta=meta)

@blog_bp.route('/kategorier')
def all_categories():
    """Visa alla kategorier med antal synliga inlägg i varje."""
    from sqlalchemy import func

    now = datetime.now(timezone.utc)
    categories = db.session.query(
        Category,
        func.count(BlogPost.id).label('post_count')
    ).outerjoin(
        BlogPost,
        db.and_(
            BlogPost.category_id == Category.id,
            BlogPost.is_published == True,
            db.or_(BlogPost.published_at == None, BlogPost.published_at <= now)
        )
    ).group_by(Category.id).order_by(Category.title).all()

    return render_template('blog/blog_categories.html', categories=categories)


@blog_bp.route('/taggar')
def all_tags():
    """Visa alla taggar med antal synliga inlägg i varje."""
    from sqlalchemy import func

    now = datetime.now(timezone.utc)
    tags = db.session.query(
        Tag,
        func.count(BlogPost.id).label('post_count')
    ).outerjoin(
        Tag.posts
    ).filter(
        db.or_(BlogPost.id == None, db.and_(
            BlogPost.is_published == True,
            db.or_(BlogPost.published_at == None, BlogPost.published_at <= now)
        ))
    ).group_by(Tag.id).order_by(Tag.name).all()

    return render_template('blog/blog_tags.html', tags=tags)


# ===================================================
# ✍️ SKAPA & REDIGERA INLÄGG
# ===================================================

@blog_bp.route('/new', methods=['GET', 'POST'])
@login_required
@admin_required
def new_post():
    """Skapa nytt blogginlägg."""
    form = BlogPostForm()
    
    # Sätt choices för kategori och taggar
    form.category.choices = [(0, '-- Välj kategori --')] + \
        [(c.id, c.title) for c in Category.query.order_by(Category.title).all()]
    form.tags.choices = [(t.id, t.name) for t in Tag.query.order_by(Tag.name).all()]
    
    if form.validate_on_submit():
        
        # Generera slug från titel
        slug = generate_slug(form.title.data)
        slug = make_unique_slug(BlogPost, slug)
        
        # Hantera bild - VIKTIGT: Kolla selected_image_path FÖRST
        image_path = None
        selected_image = request.form.get('selected_image_path')

        if selected_image:
            # Bild vald från bibliotek
            image_path = selected_image
        elif form.image.data:
            # Ny bild uppladdad
            image_path = save_image(form.image.data, folder='uploads/blog')
        else:
            pass  # Ingen bild - image_path förblir None
        
        # Skapa inlägg
        post = BlogPost(
            title=form.title.data,
            subtitle=form.subtitle.data,
            slug=slug,
            body=sanitize_html(form.body.data),
            category_id=form.category.data,
            author_id=current_user.id,
            image=image_path,  # ← Detta ska nu innehålla rätt sökväg
            is_published=form.is_published.data,
            created_at=datetime.now(timezone.utc)
        )
        
        if form.is_published.data:
            post.published_at = datetime.now(timezone.utc)
            post.is_published = True
        elif form.published_at.data:
            post.published_at = from_swedish_time(form.published_at.data)
            post.is_published = True  # "tänkt att publiceras" - synlighet avgörs av datumet
        else:
            post.is_published = False
            post.published_at = None
        
        db.session.add(post)
        db.session.flush()  # För att få ID
        
        # Lägg till taggar
        for tag_id in form.tags.data:
            tag = Tag.query.get(tag_id)
            if tag:
                post.tags.append(tag)
        
        db.session.commit()
        
        flash('Blogginlägg skapat!', 'success')
        return redirect(url_for('blog.show_post', post_id=post.id))
    
    return render_template('blog/blog_form.html', form=form, title='Nytt inlägg')


@blog_bp.route('/edit/<int:post_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_post(post_id):
    """Redigera blogginlägg."""
    post = BlogPost.query.get_or_404(post_id)
    form = BlogPostForm(obj=post)

    # Sätt choices
    form.category.choices = [(c.id, c.title) for c in Category.query.order_by(Category.title).all()]
    form.tags.choices = [(t.id, t.name) for t in Tag.query.order_by(Tag.name).all()]

    if form.validate_on_submit():
        # Uppdatera slug om titel ändrats
        if form.title.data != post.title:
            slug = generate_slug(form.title.data)
            slug = make_unique_slug(BlogPost, slug, id=post.id)
            post.slug = slug

        # Kolla om innehåll faktiskt ändrats
        content_changed = (
            post.title != form.title.data or
            post.subtitle != form.subtitle.data or
            sanitize_html(form.body.data) != post.body or
            post.category_id != form.category.data
        )

        # Hantera bild - spara NYA bilden innan gamla raderas
        selected_image = request.form.get('selected_image_path')

        if selected_image:
            # Bild vald från bibliotek (sträng-path)
            old_image = post.image
            post.image = selected_image
            if old_image and old_image != selected_image:
                delete_image(old_image)  # raderas bara om ingen annan post använder den
        elif form.image.data and hasattr(form.image.data, 'filename') and form.image.data.filename:
            old_image = post.image
            new_image_path = save_image(form.image.data, folder='uploads/blog')
            post.image = new_image_path
            if old_image:
                current_app.logger.warning(f"RADERAR bild via NY UPPLADDNING: {old_image} (post {post.id})")
                delete_image(old_image)

        if selected_image:
            old_image = post.image
            post.image = selected_image
            if old_image and old_image != selected_image:
                current_app.logger.warning(f"RADERAR bild via BIBLIOTEKSVAL: {old_image} -> {selected_image} (post {post.id})")
                delete_image(old_image)
        # Om varken selected_image eller form.image.data: behåll befintlig bild

        # Uppdatera fält
        post.title = form.title.data
        post.subtitle = form.subtitle.data
        post.body = sanitize_html(form.body.data)
        post.category_id = form.category.data
        post.is_published = form.is_published.data

        # Sätt updated_at ENDAST om innehåll faktiskt ändrats
        if content_changed:
            post.updated_at = datetime.now(timezone.utc)

        # Publiceringsdatum
        if form.is_published.data:
            if not post.published_at:
                post.published_at = datetime.now(timezone.utc)
            post.is_published = True
        elif form.published_at.data:
            post.published_at = from_swedish_time(form.published_at.data)
            post.is_published = True  # "tänkt att publiceras" - synlighet avgörs av datumet
        else:
            post.is_published = False
            post.published_at = None

        # Uppdatera taggar
        post.tags = []
        for tag_id in form.tags.data:
            tag = Tag.query.get(tag_id)
            if tag:
                post.tags.append(tag)

        db.session.commit()

        flash('Blogginlägg uppdaterat!', 'success')
        return redirect(url_for('blog.show_post', post_id=post.id))

    elif request.method == 'GET':
        form.category.data = post.category_id
        form.tags.data = [t.id for t in post.tags.all()]
        if post.published_at:
            form.is_published.data = False
            form.published_at.data = to_swedish_time(post.published_at).replace(tzinfo=None)
        else:
            form.is_published.data = post.is_published

    return render_template('blog/blog_form.html', form=form, post=post, title='Redigera inlägg')


@blog_bp.route('/delete/<int:post_id>', methods=['POST'])
@login_required
@admin_required
def delete_post(post_id):
    """Ta bort blogginlägg."""
    post = BlogPost.query.get_or_404(post_id)
    
    # Ta bort bild
    if post.image:
        delete_image(post.image)
    
    db.session.delete(post)
    db.session.commit()
    
    flash('Blogginlägg borttaget.', 'info')
    return redirect(url_for('blog.index'))


# ===================================================
# 💬 KOMMENTARER
# ===================================================

@blog_bp.route('/post/<int:post_id>/comment', methods=['POST'])
@login_required
def add_comment(post_id):
    """Lägg till kommentar på inlägg."""
    post = BlogPost.query.get_or_404(post_id)
    form = CommentForm()
    
    if form.validate_on_submit():
        comment = Comment(
            text=form.text.data,
            post_id=post.id,
            author_id=current_user.id,
            approved=False,  # Väntar på godkännande
            created_at=datetime.now(timezone.utc)
        )
        
        db.session.add(comment)
        db.session.commit()
        
        flash('Kommentar tillagd! Den visas publikt så snart den granskats.', 'success')
    
    return redirect(url_for('blog.show_post', post_id=post.id))


@blog_bp.route('/comment/<int:comment_id>/delete', methods=['POST'])
@login_required
def delete_comment(comment_id):
    """Ta bort kommentar."""
    comment = Comment.query.get_or_404(comment_id)
    
    # Endast författare eller admin
    if comment.author_id != current_user.id and not current_user.has_role('admin'):
        abort(403)
    
    post_id = comment.post_id
    db.session.delete(comment)
    db.session.commit()
    
    flash('Kommentar borttagen.', 'info')
    return redirect(url_for('blog.show_post', post_id=post_id))

# ===================================================
# 📰 RSS FEED
# ===================================================

@blog_bp.route('/rss')
@blog_bp.route('/feed')
def rss_feed():
    """RSS feed för bloggen."""
    from flask import make_response
    
    # Hämta de 20 senaste publicerade inläggen
    posts = BlogPost.query.filter(
        BlogPost.is_published == True,
        or_(BlogPost.published_at == None, BlogPost.published_at <= datetime.now(timezone.utc))
    ).order_by(BlogPost.published_at.desc()).limit(20).all()
    
    # RSS header
    rss = ['<?xml version="1.0" encoding="UTF-8"?>']
    rss.append('<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">')
    rss.append('<channel>')
    
    # Channel info
    rss.append('<title>CuriousPaths Blog</title>')
    rss.append(f'<link>{url_for("blog.index", _external=True)}</link>')
    rss.append('<description>En blogg om webbutveckling, programmering och livslångt lärande</description>')
    rss.append('<language>sv</language>')
    rss.append(f'<lastBuildDate>{datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")}</lastBuildDate>')
    
    # Atom self-reference
    rss.append(f'<atom:link href="{url_for("blog.rss_feed", _external=True)}" rel="self" type="application/rss+xml" />')
    
    # Items (posts)
    for post in posts:
        rss.append('<item>')
        rss.append(f'<title><![CDATA[{post.title}]]></title>')
        rss.append(f'<link>{url_for("blog.show_post", slug=post.slug, _external=True)}</link>')
        rss.append(f'<guid isPermaLink="true">{url_for("blog.show_post", slug=post.slug, _external=True)}</guid>')
        
        if post.subtitle:
            rss.append(f'<description><![CDATA[{post.subtitle}]]></description>')
        
        if post.published_at:
            pub_date = post.published_at.strftime("%a, %d %b %Y %H:%M:%S +0000")
        else:
            pub_date = post.created_at.strftime("%a, %d %b %Y %H:%M:%S +0000")
        rss.append(f'<pubDate>{pub_date}</pubDate>')
        
        if post.author:
            rss.append(f'<author>noreply@curiouspaths.com ({post.author.name})</author>')
        
        if post.category:
            rss.append(f'<category>{post.category.title}</category>')
        
        rss.append('</item>')
    
    # Close
    rss.append('</channel>')
    rss.append('</rss>')
    
    # Returnera som XML
    response = make_response('\n'.join(rss))
    response.headers['Content-Type'] = 'application/rss+xml; charset=utf-8'
    
    return response

# ===================================================
# 🗺️ SITEMAP
# ===================================================

@blog_bp.route('/sitemap.xml')
def sitemap():
    """Sitemap för SEO."""
    from flask import make_response
    
    xml = generate_sitemap()
    response = make_response(xml)
    response.headers['Content-Type'] = 'application/xml; charset=utf-8'
    
    return response

# ===================================================
# ⚡ SNABBSKAPA KATEGORI & TAGG (AJAX)
# ===================================================

@blog_bp.route('/quick-create-category', methods=['POST'])
@login_required
@admin_required
def quick_create_category():
    """AJAX: Skapa ny kategori snabbt från blogginläggsformuläret."""
    title = request.form.get('title', '').strip()

    if not title or len(title) < 2:
        return jsonify({'success': False, 'error': 'Namnet måste vara minst 2 tecken'}), 400

    existing = Category.query.filter_by(title=title).first()
    if existing:
        return jsonify({'success': False, 'error': 'En kategori med detta namn finns redan'}), 400

    name = generate_slug(title)
    name = make_unique_slug(Category, name, field='name')

    category = Category(name=name, title=title)
    db.session.add(category)
    db.session.commit()

    return jsonify({'success': True, 'id': category.id, 'title': category.title})


@blog_bp.route('/quick-create-tag', methods=['POST'])
@login_required
@admin_required
def quick_create_tag():
    """AJAX: Skapa ny tagg snabbt från blogginläggsformuläret."""
    name = request.form.get('name', '').strip()

    if not name or len(name) < 2:
        return jsonify({'success': False, 'error': 'Namnet måste vara minst 2 tecken'}), 400

    existing = Tag.query.filter_by(name=name).first()
    if existing:
        return jsonify({'success': False, 'error': 'Denna tagg finns redan'}), 400

    slug = generate_slug(name)
    slug = make_unique_slug(Tag, slug, field='slug')

    tag = Tag(name=name, slug=slug)
    db.session.add(tag)
    db.session.commit()

    return jsonify({'success': True, 'id': tag.id, 'name': tag.name})