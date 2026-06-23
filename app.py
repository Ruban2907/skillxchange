from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from extension import db
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
from werkzeug.utils import secure_filename
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import secrets
from flask_migrate import Migrate


from models.reviews import Review
from models.users import User
from models.courses import Course
from models.purchase import Purchase

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SECRET_KEY"] = "your_secret_key"

# Initialize Flask-Migrate
migrate = Migrate(app, db)

# Email configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'skillsxchange6@gmail.com'
app.config['MAIL_PASSWORD'] = 'hdwi rurl niwr bhry'
app.config['MAIL_DEFAULT_SENDER'] = 'skillsxchange6@gmail.com'

# Set up upload folder and allowed extensions
app.config['UPLOAD_FOLDER'] = 'static/uploads'  # Path where images will be saved
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif'}  # Only allow these extensions


ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def allowed_file(filename):
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = '/'  # This will redirect to login when needed

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()

        incorrect_credentials = False

        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash('Logged in successfully.', 'success')
            return redirect(url_for('course_listings'))
        else:
            flash('Invalid email or password.', 'error')
            return render_template('index.html', incorrect_credentials=True)

    return render_template('index.html')  # This is your login page



@app.route('/courselistings', methods=['GET'])
@login_required
def course_listings():
    search_query = request.args.get('search', '').strip()
    
    if search_query:
        # Search in title, description, and content
        courses = Course.query.filter(
            db.or_(
                Course.title.ilike(f'%{search_query}%'),
                Course.description.ilike(f'%{search_query}%'),
                Course.content.ilike(f'%{search_query}%')
            )
        ).all()
    else:
        courses = Course.query.all()
    
    return render_template('courselistings.html', courses=courses, search_query=search_query)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        file = request.files['profile_pic']

        # Check password match
        if password != confirm_password:
            flash('Passwords do not match', 'danger')
            return redirect(request.url)

        # Check for existing user
        existing_user = User.query.filter((User.email == email) | (User.username == username)).first()
        if existing_user:
            flash('Email or username already exists', 'danger')
            return redirect(request.url)

        # Save profile picture
        filename = None
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        # Save user to DB
        hashed_pw = generate_password_hash(password)
        user = User(name=name, username=username, email=email,
                    password_hash=hashed_pw, profile_picture=filename)
        db.session.add(user)
        db.session.commit()

        flash('Account created successfully!', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')



@app.route('/publish', methods=['GET', 'POST'])
@login_required
def publish_course():
    if request.method == 'POST':
        # Gather form inputs (no `thumbnail = request.form[...]` any more)
        print("== PUBLISH POST RECEIVED ==", request.form, request.files)
        title        = request.form['title']
        description  = request.form['description']
        content      = request.form['content']
        price        = int(request.form['price'])
        num_lectures = int(request.form['num_lectures'])
        availability = request.form['availability']
        meeting_platform = request.form.get('meeting_platform', 'zoom')
        meeting_link     = request.form.get('meeting_link', '')

        # Handle thumbnail file upload
        file = request.files.get('thumbnail_file')   # <-- matches your <input name="thumbnail_file">
        if not file or file.filename == '':
            flash('Thumbnail image is required.', 'danger')
            return redirect(request.url)
        if not allowed_file(file.filename):
            flash('Unsupported file type. Use JPG or PNG.', 'danger')
            return redirect(request.url)

        filename = secure_filename(file.filename)
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        # Create Course instance
        course = Course(
            title=title,
            description=description,
            content=content,
            thumbnail=filename,      # store the filename
            price=price,
            num_lectures=num_lectures,
            availability=availability,
            meeting_platform=meeting_platform,
            meeting_link=meeting_link,
            author_id=current_user.id
        )

        db.session.add(course)
        db.session.commit()
        flash('Course published successfully!', 'success')
        return redirect(url_for('course_listings'))

    return render_template('publish.html')



# @app.route('/profile')
# @login_required
# def profile():
#     return render_template('profile.html', user=current_user)

def send_reset_email(user_email, reset_token):
    try:
        print(f"Attempting to send email to {user_email}")
        
        msg = MIMEMultipart('alternative')
        msg['From'] = app.config['MAIL_USERNAME']
        msg['To'] = user_email
        msg['Subject'] = "Password Reset Request - SkillsExchange"
        
        reset_url = url_for('reset_password', token=reset_token, _external=True)
        
        # Plain text version
        text = f"""
        Hello,
        
        You have requested to reset your password. Please click the link below to reset your password:
        
        {reset_url}
        
        If you did not request this password reset, please ignore this email.
        
        Best regards,
        SkillsExchange Team
        """
        
        # HTML version
        html = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <h2 style="color: #2c3e50;">Password Reset Request</h2>
                    <p>Hello,</p>
                    <p>You have requested to reset your password. Please click the button below to reset your password:</p>
                    <div style="text-align: center; margin: 30px 0;">
                        <a href="{reset_url}" style="background-color: #3498db; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; display: inline-block;">Reset Password</a>
                    </div>
                    <p>Or copy and paste this link in your browser:</p>
                    <p style="word-break: break-all;">{reset_url}</p>
                    <p>If you did not request this password reset, please ignore this email.</p>
                    <hr style="border: 1px solid #eee; margin: 20px 0;">
                    <p style="color: #7f8c8d; font-size: 0.9em;">Best regards,<br>SkillsExchange Team</p>
                </div>
            </body>
        </html>
        """
        
        # Attach both versions
        msg.attach(MIMEText(text, 'plain'))
        msg.attach(MIMEText(html, 'html'))
        
        # Create SMTP connection with debug output
        server = smtplib.SMTP(app.config['MAIL_SERVER'], app.config['MAIL_PORT'])
        server.set_debuglevel(1)  # Enable debug output
        server.starttls()
        server.login(app.config['MAIL_USERNAME'], app.config['MAIL_PASSWORD'])
        server.send_message(msg)
        server.quit()
        
        print(f"Password reset email sent successfully to {user_email}")
        return True
        
    except smtplib.SMTPAuthenticationError as e:
        print(f"SMTP Authentication Error: {str(e)}")
        print("Please check your email and app password")
        return False
    except smtplib.SMTPException as e:
        print(f"SMTP Error: {str(e)}")
        return False
    except Exception as e:
        print(f"Unexpected error sending email to {user_email}: {str(e)}")
        return False

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email).first()
        
        if user:
            # Generate a secure token
            token = secrets.token_urlsafe(32)
            user.reset_token = token
            db.session.commit()
            
            # Send reset email
            if send_reset_email(email, token):
                flash('Password reset instructions have been sent to your email.', 'success')
            else:
                flash('Error sending reset email. Please try again later.', 'danger')
                # Clear the token if email sending failed
                user.reset_token = None
                db.session.commit()
        else:
            # Don't reveal if email exists or not for security
            flash('If your email is registered, you will receive password reset instructions.', 'info')
            
        return redirect(url_for('forgot_password'))
        
    return render_template('forgot_password.html')

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    user = User.query.filter_by(reset_token=token).first()
    
    if not user:
        flash('Invalid or expired reset token.', 'danger')
        return redirect(url_for('forgot_password'))
    
    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('reset_password', token=token))
        
        # Update password
        user.password_hash = generate_password_hash(password)
        user.reset_token = None  # Clear the reset token
        db.session.commit()
        
        flash('Your password has been reset successfully. Please login with your new password.', 'success')
        return redirect(url_for('login'))
    
    return render_template('reset_password.html')
# tayhami chnges
@app.route('/update_picture', methods=['POST'])
@login_required
def update_picture():
    if 'profile_picture' in request.files:
        file = request.files['profile_picture']
        if file and file.filename:
            # Sanitize and save the file
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.static_folder, 'uploads', filename)
            file.save(file_path)

            # Update DB with the new filename
            current_user.profile_picture = filename
            db.session.commit()
            flash('Profile picture updated!', 'success')
        else:
            flash('No file selected.', 'danger')

    return redirect(url_for('profile'))  # Redirect back to the profile page

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        # ======= Text fields ========
        name = request.form.get('name')
        email = request.form.get('email')
        username = request.form.get('username')

        current_user.name = name

        # Email uniqueness check
        if email != current_user.email:
            if User.query.filter_by(email=email).first():
                flash("Email already in use.", "danger")
                return redirect(url_for('profile'))
            current_user.email = email

        # Username uniqueness check
        if username != current_user.username:
            if User.query.filter_by(username=username).first():
                flash("Username already in use.", "danger")
                return redirect(url_for('profile'))
            current_user.username = username

        # ======= Password update ========
        current_pw = request.form.get('current_password')
        new_pw = request.form.get('new_password')
        confirm_pw = request.form.get('confirm_password')

        if current_pw or new_pw or confirm_pw:
            if not check_password_hash(current_user.password_hash, current_pw):
                flash("Current password is incorrect.", "danger")
                return redirect(url_for('profile'))
            if new_pw != confirm_pw:
                flash("New passwords do not match.", "danger")
                return redirect(url_for('profile'))
            if new_pw:
                current_user.password_hash = generate_password_hash(new_pw)
                flash("Password updated.", "success")

     

        # Commit all changes
        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for('profile'))

    return render_template('profile.html')



@app.route('/course/<int:course_id>')
def course_detail(course_id):
    course = Course.query.get_or_404(course_id)
    return render_template('course_detail.html', course=course)

@app.route('/my_courses')
@login_required
def my_courses():
    purchases = Purchase.query.filter_by(buyer_id=current_user.id).all()
    courses = [p.course for p in purchases]
    return render_template('my_courses.html', courses=courses)

@app.route('/register_course/<int:course_id>')
@login_required
def register_course(course_id):
    course = Course.query.get_or_404(course_id)
    buyer = current_user

    # Don't let author buy their own course
    if buyer.id == course.author_id:
        flash("You can't register your own course.", "warning")
        return redirect(url_for('course_detail', course_id=course_id))

    # Check if already purchased
    existing = Purchase.query.filter_by(buyer_id=buyer.id, course_id=course.id).first()
    if existing:
        flash("You've already registered for this course.", "info")
        return redirect(url_for('course_detail', course_id=course_id))

    # Check if buyer has enough points
    if buyer.points < course.price:
        flash("Insufficient points to register for this course.", "danger")
        return redirect(url_for('course_detail', course_id=course_id))

    # Deduct points from buyer
    buyer.points -= course.price

    # Add points to author
    author = User.query.get(course.author_id)
    author.points += course.price

    # Generate Google Meet link (placeholder)
    # meet_id = random.randint(100000000, 999999999)
    # meet_link = f"https://meet.google.com/{str(meet_id)[:3]}-{str(meet_id)[3:6]}-{str(meet_id)[6:]}"
    # course.meeting_link = meet_link

    # Register purchase
    purchase = Purchase(buyer_id=buyer.id, course_id=course.id)
    db.session.add(purchase)

    db.session.commit()

    flash("You have successfully registered for the course!", "success")
    return redirect(url_for('course_detail', course_id=course.id))

# @app.route('/submit_review/<int:course_id>', methods=['POST'])
# def submit_review(course_id):
#     course = Course.query.get_or_404(course_id)

#     # You'd check here if the user is logged in and has purchased the course
#     if 'user_id' not in session:
#         flash("You must be logged in to leave a review.", "warning")
#         return redirect(url_for('login'))

#     user_id = session['user_id']
#     rating = int(request.form['rating'])
#     text = request.form.get('text', '')

#     review = Review(
#         course_id=course_id,
#         user_id=user_id,
#         rating=rating,
#         text=text,
#         purchase_id=None  # set this appropriately if needed
#     )
#     db.session.add(review)
#     db.session.commit()

#     flash("Thank you for your review!", "success")
#     return redirect(url_for('course_detail', course_id=course_id))

@app.route('/submit_review', methods=['POST'])
@login_required
def submit_review():
    course_id = request.form.get('course_id')
    rating = int(request.form.get('rating'))
    text = request.form.get('review')

    # Ensure user has purchased the course
    # purchase = Purchase.query.filter_by(user_id=current_user.id, course_id=course_id).first()
    # if not purchase:
    #     flash('You must be enrolled in this course to leave a review.', 'danger')
    #     return redirect(url_for('my_courses'))
    purchase = Purchase.query.filter_by(buyer_id=current_user.id, course_id=course_id).first()
    # Check if user already submitted a review for this course
    existing_review = Review.query.filter_by(user_id=current_user.id, course_id=course_id).first()
    if existing_review:
        flash('You have already submitted a review for this course.', 'warning')
        return redirect(url_for('my_courses'))

    # Create and save review
    review = Review(
        purchase_id=purchase.id,
        user_id=current_user.id,
        course_id=course_id,
        rating=rating,
        text=text
    )
    db.session.add(review)
    db.session.commit()

    flash('Your review has been submitted successfully.', 'success')
    return redirect(url_for('my_courses'))



@app.route('/delete_course/<int:course_id>', methods=['POST'])
@login_required
def delete_course(course_id):
    course = Course.query.get_or_404(course_id)
    
    if course.author != current_user:
        flash('You do not have permission to delete this course.', 'danger')
        return redirect(url_for('profile'))

    db.session.delete(course)
    db.session.commit()
    flash('Course deleted successfully.', 'success')
    return redirect(url_for('profile'))

@app.route('/edit_course/<int:course_id>', methods=['GET', 'POST'])
@login_required
def edit_course(course_id):
    course = Course.query.get_or_404(course_id)
    
    if course.author != current_user:
        flash('You do not have permission to edit this course.', 'danger')
        return redirect(url_for('profile'))

    if request.method == 'POST':
        course.title = request.form['title']
        course.description = request.form['description']
        course.content = request.form['content']
        course.price = int(request.form['price'])
        course.num_lectures = int(request.form['num_lectures'])
        course.availability = request.form['availability']
        course.meeting_platform = request.form.get('meeting_platform', 'zoom')
        course.meeting_link = request.form.get('meeting_link', '')

        # Handle thumbnail file upload if a new one is provided
        file = request.files.get('thumbnail_file')
        if file and file.filename != '':
            if not allowed_file(file.filename):
                flash('Unsupported file type. Use JPG or PNG.', 'danger')
                return redirect(request.url)
            
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            course.thumbnail = filename

        db.session.commit()
        flash('Course updated successfully!', 'success')
        return redirect(url_for('profile'))

    return render_template('edit_course.html', course=course)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)



