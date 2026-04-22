from sqlalchemy import or_
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from app import db
from app.models import Room, Favorite
import os, uuid

rooms = Blueprint('rooms', __name__)

# ─── Helpers ────────────────────────────────────────────────────────────────

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

def save_image(file):
    ext = file.filename.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    file.save(path)
    return filename


# ─── Search Page ────────────────────────────────────────────────────────────

@rooms.route('/search')
def search():
    query     = request.args.get('q', '').strip()
    city      = request.args.get('city', '').strip()
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    room_type = request.args.get('room_type', '').strip()

    filters = [Room.is_available == True]

    if query:
        like = f"%{query}%"
        filters.append(
            or_(
                Room.city.ilike(like),
                Room.area.ilike(like),
                Room.pincode.ilike(like),
                Room.title.ilike(like)
            )
        )

    if city:
        filters.append(Room.city.ilike(f"%{city}%"))
    if min_price is not None:
        filters.append(Room.price >= min_price)
    if max_price is not None:
        filters.append(Room.price <= max_price)
    if room_type:
        filters.append(Room.room_type == room_type)

    room_list = Room.query.filter(*filters).order_by(Room.created_at.desc()).all()

    fav_ids = set()
    if current_user.is_authenticated:
        fav_ids = {
            f.room_id for f in Favorite.query.filter_by(user_id=current_user.id).all()
        }

    return render_template(
        'search.html',
        rooms=room_list,
        fav_ids=fav_ids,
        query=query,
        city=city,
        min_price=min_price,
        max_price=max_price,
        room_type=room_type
    )


# ─── Room Detail (FIXED) ────────────────────────────────────────────────────

@rooms.route('/room/<int:room_id>')
def room_detail(room_id):
    room = Room.query.get_or_404(room_id)

    is_fav = False
    if current_user.is_authenticated:
        is_fav = Favorite.query.filter_by(
            user_id=current_user.id,
            room_id=room_id
        ).first() is not None

    return render_template('room_detail.html', room=room, is_fav=is_fav)


# ─── Dashboard ──────────────────────────────────────────────────────────────

@rooms.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'owner':
        flash('Only owners can access the dashboard.', 'warning')
        return redirect(url_for('rooms.search'))

    my_rooms = Room.query.filter_by(
        owner_id=current_user.id
    ).order_by(Room.created_at.desc()).all()

    return render_template('dashboard.html', rooms=my_rooms)


# ─── Add Room ───────────────────────────────────────────────────────────────

@rooms.route('/room/add', methods=['GET', 'POST'])
@login_required
def add_room():
    if current_user.role != 'owner':
        flash('Only owners can add rooms.', 'warning')
        return redirect(url_for('rooms.search'))

    if request.method == 'POST':
        f = request.form

        if not f.get('title') or not f.get('city'):
            flash("Please fill required fields", "danger")
            return redirect(request.url)

        image_path = 'default_room.jpg'

        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                image_path = save_image(file)

        room = Room(
            owner_id=current_user.id,
            title=f.get('title', '').strip(),
            description=f.get('description', '').strip(),
            price=float(f.get('price', 0)),
            city=f.get('city', '').strip(),
            area=f.get('area', '').strip(),
            address=f.get('address', '').strip(),
            pincode=f.get('pincode', '').strip(),
            room_type=f.get('room_type', 'single'),
            contact=f.get('contact', '').strip(),
            image_path=image_path,
            lat=float(f.get('lat')) if f.get('lat') else None,
            lng=float(f.get('lng')) if f.get('lng') else None,
        )

        db.session.add(room)
        db.session.commit()

        flash('Room listed successfully!', 'success')
        return redirect(url_for('rooms.dashboard'))

    return render_template('add_room.html')


# ─── Edit Room (FIXED) ──────────────────────────────────────────────────────

@rooms.route('/room/<int:room_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_room(room_id):
    room = Room.query.get_or_404(room_id)

    if room.owner_id != current_user.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('rooms.dashboard'))

    if request.method == 'POST':
        f = request.form

        room.title       = f.get('title', '').strip()
        room.description = f.get('description', '').strip()
        room.price       = float(f.get('price', 0))
        room.city        = f.get('city', '').strip()
        room.area        = f.get('area', '').strip()
        room.address     = f.get('address', '').strip()
        room.pincode     = f.get('pincode', '').strip()
        room.room_type   = f.get('room_type', 'single')
        room.contact     = f.get('contact', '').strip()
        room.lat         = float(f.get('lat')) if f.get('lat') else None
        room.lng         = float(f.get('lng')) if f.get('lng') else None

        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                room.image_path = save_image(file)

        db.session.commit()

        flash('Room updated successfully!', 'success')
        return redirect(url_for('rooms.dashboard'))

    return render_template('add_room.html', room=room)


# ─── Toggle Availability (FIXED) ────────────────────────────────────────────

@rooms.route('/room/<int:room_id>/toggle', methods=['POST'])
@login_required
def toggle_availability(room_id):
    room = Room.query.get_or_404(room_id)

    if room.owner_id != current_user.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('rooms.dashboard'))

    room.is_available = not room.is_available
    db.session.commit()

    flash(f"Room marked as {'Available' if room.is_available else 'Unavailable'}.", 'info')
    return redirect(url_for('rooms.dashboard'))


# ─── Delete Room (FIXED) ────────────────────────────────────────────────────

@rooms.route('/room/<int:room_id>/delete', methods=['POST'])
@login_required
def delete_room(room_id):
    room = Room.query.get_or_404(room_id)

    if room.owner_id != current_user.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('rooms.dashboard'))

    Favorite.query.filter_by(room_id=room_id).delete()
    db.session.delete(room)
    db.session.commit()

    flash('Room deleted.', 'info')
    return redirect(url_for('rooms.dashboard'))


# ─── Toggle Favorite (FIXED) ────────────────────────────────────────────────

@rooms.route('/room/<int:room_id>/favorite', methods=['POST'])
@login_required
def toggle_favorite(room_id):
    fav = Favorite.query.filter_by(
        user_id=current_user.id,
        room_id=room_id
    ).first()

    if fav:
        db.session.delete(fav)
        flash('Removed from favorites.', 'info')
    else:
        db.session.add(Favorite(user_id=current_user.id, room_id=room_id))
        flash('Added to favorites!', 'success')

    db.session.commit()
    return redirect(url_for('rooms.room_detail', room_id=room_id))


# ─── Favorites Page ─────────────────────────────────────────────────────────

@rooms.route('/favorites')
@login_required
def favorites():
    fav_rooms = db.session.query(Room).join(Favorite).filter(
        Favorite.user_id == current_user.id
    ).all()

    return render_template('favorites.html', rooms=fav_rooms)