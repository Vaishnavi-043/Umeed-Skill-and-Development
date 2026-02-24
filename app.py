from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date, datetime
from config import Config
from flask_migrate import Migrate

app = Flask(__name__)
app.config.from_object(Config)

db = SQLAlchemy(app)
migrate = Migrate(app, db)

# ---------------------------
# MODELS
# ---------------------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="child")

    def check_password(self, password):
        return check_password_hash(self.password, password)


class Journal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    mood = db.Column(db.String(50))
    note = db.Column(db.Text)
    date = db.Column(db.Date, default=date.today())
    user = db.relationship("User", backref="journals")


class QuizQuestion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    skill_id = db.Column(db.Integer, db.ForeignKey('skill.id'))
    question = db.Column(db.String(255), nullable=False)
    option_a = db.Column(db.String(255), nullable=False)
    option_b = db.Column(db.String(255), nullable=False)
    option_c = db.Column(db.String(255), nullable=False)
    option_d = db.Column(db.String(255), nullable=False)
    correct_answer = db.Column(db.String(1), nullable=False)


class QuizResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False)
    skill_id = db.Column(db.Integer, nullable=False)
    score = db.Column(db.Integer)
    date_taken = db.Column(db.DateTime, default=datetime.utcnow)
    certificate_url = db.Column(db.String(255))


class Skill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120))
    summary = db.Column(db.Text)


class Celebration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150))
    description = db.Column(db.Text)
    img = db.Column(db.String(300))
    date = db.Column(db.String(50))


# ---------- MENTOR MODEL ----------
class Mentor(db.Model):
    __tablename__ = "mentors"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    expertise = db.Column(db.String(200))
    email = db.Column(db.String(120), unique=True)
    password = db.Column(db.String(255))
    status = db.Column(db.String(50), default="verified")


class MentorRequest(db.Model):
    __tablename__ = 'mentor_requests'
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    mentor_id = db.Column(db.Integer, db.ForeignKey("mentors.id"))
    reason = db.Column(db.Text)
    status = db.Column(db.String(50), default="Pending")
    request_date = db.Column(db.DateTime, default=db.func.current_timestamp())

    # relationships to access child.name, mentor.name directly
    child = db.relationship("User", backref="mentor_requests")
    mentor = db.relationship("Mentor", backref="session_requests")


# final assignment table (child <-> mentor link once admin approves)
class MentorChild(db.Model):
    __tablename__ = "mentor_children"
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    mentor_id = db.Column(db.Integer, db.ForeignKey("mentors.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    child = db.relationship("User", backref="mentor_links")
    mentor = db.relationship("Mentor", backref="child_links")


class CelebrationLike(db.Model):
    __tablename__ = "celebration_likes"
    id = db.Column(db.Integer, primary_key=True)
    celebration_id = db.Column(db.Integer, db.ForeignKey("celebration.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    celebration = db.relationship("Celebration", backref="likes")
    user = db.relationship("User")


class CelebrationComment(db.Model):
    __tablename__ = "celebration_comments"
    id = db.Column(db.Integer, primary_key=True)
    celebration_id = db.Column(db.Integer, db.ForeignKey("celebration.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    celebration = db.relationship("Celebration", backref="comments")
    user = db.relationship("User")


class MentorFeedback(db.Model):
    __tablename__ = "mentor_feedback"

    id = db.Column(db.Integer, primary_key=True)
    mentor_id = db.Column(db.Integer, db.ForeignKey("mentors.id"), nullable=False)
    child_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    rating = db.Column(db.Integer)          # 1–5
    summary = db.Column(db.String(200))     # short title
    notes = db.Column(db.Text)              # detailed feedback

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    mentor = db.relationship("Mentor", backref="feedbacks")
    child = db.relationship("User", backref="feedbacks_received")


# ---------------------------
# ROUTES
# ---------------------------

@app.route("/")
def home():
    # If user is logged in, send them to their own home screen
    if session.get("user_id"):
        role = session.get("role")

        if role == "child":
            return redirect(url_for("child_dashboard"))
        elif role == "mentor":
            return redirect(url_for("mentor_dashboard"))
        elif role == "admin":
            return redirect(url_for("admin_dashboard"))

    # Not logged in → show common public homepage
    return render_template("index.html")


@app.route("/skills")
def skills():
    items = Skill.query.all()
    return render_template("skills.html", skills=items)


@app.route("/skill/<int:skill_id>/learn")
def skill_learn(skill_id):
    skill = Skill.query.get_or_404(skill_id)

    # Simple tutorial content mapped by skill_id
    tutorials = {
        1: {
            "title": "Mathematics Basics",
            "content": """
Mathematics helps build logical thinking.

Topics include:
• Numbers
• Addition & Subtraction
• Shapes
• Patterns
• Word Problems
            """
        },
        2: {
            "title": "English Language Basics",
            "content": """
Improve your English communication.

Topics include:
• Grammar rules
• Vocabulary
• Reading comprehension
• Writing basics
            """
        },
        3: {
            "title": "Computer Literacy",
            "content": """
Learn computer fundamentals.

Topics include:
• Keyboard & Mouse
• MS Word / Excel
• Internet safety
• Basic typing
            """
        },
        4: {
            "title": "Life Skills",
            "content": """
Life skills help you in real-world situations.

Topics include:
• Confidence building
• Communication skills
• Emotional balance
• Problem-solving
            """
        }
    }

    tutorial = tutorials.get(
        skill_id,
        {"title": "Tutorial", "content": "Tutorial coming soon!"}
    )

    return render_template("skill_learn.html", skill=skill, tutorial=tutorial)


# ---------------------------
# MENTOR CONNECT MODULE
# ---------------------------

@app.route("/request_session", methods=["GET", "POST"])
def request_session():
    # Must be logged in as child
    if "user_id" not in session or session.get("role") != "child":
        flash("Please login as a child to request a mentor session.", "danger")
        return redirect(url_for("login"))

    child_id = session["user_id"]

    if request.method == "POST":
        mentor_id = int(request.form["mentor_id"])
        reason = request.form["reason"]

        new_request = MentorRequest(
            child_id=child_id,
            mentor_id=mentor_id,
            reason=reason,
            status="Pending"
        )

        db.session.add(new_request)
        db.session.commit()

        return render_template("request_success.html")

    # GET → show form with all mentors
    mentors = Mentor.query.filter_by(status="verified").all()
    return render_template("request_session.html", mentors=mentors)


@app.route("/session_requests")
def session_requests():
    # only admin
    if "user_id" not in session or session.get("role") != "admin":
        flash("Only admin can view session requests.", "danger")
        return redirect(url_for("home"))

    requests = MentorRequest.query.order_by(MentorRequest.request_date.desc()).all()
    return render_template("session_request.html", requests=requests)


@app.route("/approve/<int:req_id>")
def approve(req_id):
    if session.get("role") != "admin":
        flash("Only admin can approve requests.", "danger")
        return redirect(url_for("home"))

    req = MentorRequest.query.get_or_404(req_id)

    # Mark request as approved
    req.status = "Approved"

    # Create mentor-child link if it doesn't already exist
    existing_link = MentorChild.query.filter_by(
        child_id=req.child_id,
        mentor_id=req.mentor_id
    ).first()

    if not existing_link:
        link = MentorChild(
            child_id=req.child_id,
            mentor_id=req.mentor_id
        )
        db.session.add(link)

    db.session.commit()
    flash("Request approved and mentor assigned to the child.", "success")
    return redirect(url_for("session_requests"))


@app.route("/reject/<int:req_id>")
def reject(req_id):
    if session.get("role") != "admin":
        flash("Only admin can reject requests.", "danger")
        return redirect(url_for("home"))

    req = MentorRequest.query.get_or_404(req_id)
    req.status = "Rejected"
    db.session.commit()
    flash("Request rejected.", "info")
    return redirect(url_for("session_requests"))


# ---------------------------
# LOGIN / REGISTER
# ---------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])
        role = request.form.get("role", "child")

        user = User(name=name, email=email, password=password, role=role)
        db.session.add(user)
        db.session.commit()

        flash("Registration successful!", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):

            session["user_id"] = user.id
            session["user_name"] = user.name
            session["role"] = user.role

            if user.role == "admin":
                return redirect(url_for("admin_dashboard"))
            elif user.role == "mentor":
                return redirect(url_for("mentor_dashboard"))
            else:
                return redirect(url_for("child_dashboard"))

        flash("Invalid login", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# ---------------------------
# QUIZ – CHILD SIDE
# ---------------------------

@app.route("/quiz/<int:skill_id>")
def quiz(skill_id):
    # Must be logged in
    if "user_id" not in session:
        flash("Please login to attempt the quiz.", "danger")
        return redirect(url_for("login"))

    # Must be a child
    if session.get("role") != "child":
        flash("Only child users can attempt quizzes.", "danger")
        return redirect(url_for("home"))

    skill = Skill.query.get_or_404(skill_id)
    questions = QuizQuestion.query.filter_by(skill_id=skill_id).all()

    # First time: score is None → no marks shown yet
    return render_template(
        "quiz.html",
        skill=skill,
        questions=questions,
        score=None,
        total=len(questions),
        result_id=None
    )


@app.route("/quiz/submit/<int:skill_id>", methods=["POST"])
def quiz_submit(skill_id):
    # Must be logged in
    if "user_id" not in session:
        flash("Please login to continue.", "danger")
        return redirect(url_for("login"))

    # Must be a child
    if session.get("role") != "child":
        flash("Only child users can submit quizzes.", "danger")
        return redirect(url_for("home"))

    skill = Skill.query.get_or_404(skill_id)
    questions = QuizQuestion.query.filter_by(skill_id=skill_id).all()

    score = 0
    for q in questions:
        selected = request.form.get(str(q.id))
        if selected == q.correct_answer:
            score += 1

    # Save result (for certificates etc.)
    result = QuizResult(
        user_id=session["user_id"],
        skill_id=skill_id,
        score=score
    )
    db.session.add(result)
    db.session.commit()

    # Show SAME page again, but with marks at bottom
    return render_template(
        "quiz.html",
        skill=skill,
        questions=questions,
        score=score,
        total=len(questions),
        result_id=result.id
    )


# ---------------------------
# QUIZ – ADMIN SIDE
# ---------------------------

@app.route("/admin/add_quiz/<int:skill_id>", methods=["GET", "POST"])
def add_quiz_question(skill_id):
    if session.get("role") != "admin":
        flash("Only admin can add quiz questions.", "danger")
        return redirect(url_for("home"))

    skill = Skill.query.get_or_404(skill_id)

    if request.method == "POST":
        question = request.form["question"]
        option_a = request.form["option_a"]
        option_b = request.form["option_b"]
        option_c = request.form["option_c"]
        option_d = request.form["option_d"]
        correct_answer = request.form["correct_answer"]

        q = QuizQuestion(
            skill_id=skill_id,
            question=question,
            option_a=option_a,
            option_b=option_b,
            option_c=option_c,
            option_d=option_d,
            correct_answer=correct_answer
        )

        db.session.add(q)
        db.session.commit()
        flash("Question added!", "success")
        return redirect(url_for("add_quiz_question", skill_id=skill_id))

    return render_template("add_quiz.html", skill=skill)


@app.route("/quiz")
def manage_quizzes():
    # only admin can manage quizzes
    if session.get("role") != "admin":
        flash("Only admin can manage quizzes.", "danger")
        return redirect(url_for("home"))

    skills = Skill.query.all()
    return render_template("manage_quizzes.html", skills=skills)


# ---------------------------
# CERTIFICATES
# ---------------------------

@app.route("/certificate/<int:result_id>")
def generate_certificate(result_id):
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import cm
    from datetime import datetime
    import os

    result = QuizResult.query.get_or_404(result_id)
    user = User.query.get_or_404(result.user_id)
    skill = Skill.query.get_or_404(result.skill_id)

    # 📁 FILE SETUP
    folder = "static/certificates"
    os.makedirs(folder, exist_ok=True)
    file_path = os.path.join(folder, f"UMEED_TRUST_CERT_{result.id}.pdf")

    c = canvas.Canvas(file_path, pagesize=A4)
    width, height = A4

    # 🎨 COLORS
    trust_blue = HexColor("#1e3a8a")
    gold = HexColor("#b45309")
    dark = HexColor("#111827")
    muted = HexColor("#6b7280")

    # 🟦 BORDER
    c.setStrokeColor(trust_blue)
    c.setLineWidth(4)
    c.rect(2*cm, 2*cm, width - 4*cm, height - 4*cm)

    # 🏛️ TRUST NAME
    c.setFont("Helvetica-Bold", 28)
    c.setFillColor(trust_blue)
    c.drawCentredString(width / 2, height - 3*cm, "UMEED TRUST")

    c.setFont("Helvetica", 12)
    c.setFillColor(muted)
    c.drawCentredString(
        width / 2,
        height - 3.9*cm,
        "A Registered Educational & Social Welfare Trust"
    )

    # 🏆 CERTIFICATE TITLE
    c.setFont("Helvetica-Bold", 22)
    c.setFillColor(gold)
    c.drawCentredString(
        width / 2,
        height - 6*cm,
        "CERTIFICATE OF ACHIEVEMENT"
    )

    # 📄 BODY TEXT
    c.setFont("Helvetica", 14)
    c.setFillColor(dark)
    c.drawCentredString(
        width / 2,
        height - 8*cm,
        "This is to certify that"
    )

    # 👤 STUDENT NAME (MAIN FOCUS)
    c.setFont("Helvetica-Bold", 26)
    c.drawCentredString(
        width / 2,
        height - 10*cm,
        user.name.upper()
    )

    # 📘 COURSE DETAILS
    c.setFont("Helvetica", 14)
    c.drawCentredString(
        width / 2,
        height - 12*cm,
        "has successfully completed the assessment in"
    )

    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(
        width / 2,
        height - 13.5*cm,
        skill.title
    )

    # 🏅 SCORE
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(
        width / 2,
        height - 15.5*cm,
        f"with a score of {result.score}%"
    )

    # 📅 DATE
    c.setFont("Helvetica", 11)
    c.setFillColor(muted)
    c.drawString(
        3*cm,
        3.8*cm,
        f"Date of Issue: {result.date_taken.strftime('%d %B %Y')}"
    )

    # ✍️ SIGNATURE
    c.drawRightString(
        width - 3*cm,
        3.8*cm,
        "Authorized Signatory"
    )
    c.line(
        width - 7*cm,
        4.4*cm,
        width - 3*cm,
        4.4*cm
    )

    # 🔐 CERTIFICATE ID
    c.setFont("Helvetica", 9)
    c.drawCentredString(
        width / 2,
        2.9*cm,
        f"Certificate ID: UMEED-TRUST-{result.id}"
    )

    c.showPage()
    c.save()

    # 💾 SAVE URL
    result.certificate_url = "/" + file_path.replace("\\", "/")
    db.session.commit()

    return render_template(
        "certificate_done.html",
        file=result.certificate_url
    )



@app.route("/certificate_done")
def view_certificates():
    if "user_id" not in session or session.get("role") != "child":
        flash("Please login as a child to view certificates.", "danger")
        return redirect(url_for("login"))

    user_id = session["user_id"]

    certificates = QuizResult.query.filter_by(user_id=user_id).all()

    return render_template("my_certificate.html", certificates=certificates)


@app.route("/admin/journals")
def admin_journals():
    # only admin can view all journals
    if "user_id" not in session or session.get("role") != "admin":
        flash("Only admin can view all journals.", "danger")
        return redirect(url_for("home"))

    entries = (
        Journal.query
        .order_by(Journal.date.desc())
        .all()
    )
    return render_template("admin_journals.html", entries=entries)


# ---------------------------
# DASHBOARDS
# ---------------------------

@app.route("/admin_dashboard")
def admin_dashboard():
    return render_template("admin_dashboard.html")




@app.route("/mentor_dashboard")
def mentor_dashboard():
    return render_template("mentor_dashboard.html")


@app.route("/child_dashboard")
def child_dashboard():
    if "user_id" not in session or session.get("role") != "child":
        flash("Please login as a child to view the dashboard.", "danger")
        return redirect(url_for("login"))

    child_id = session["user_id"]

    child = User.query.get_or_404(child_id)

    link = MentorChild.query.filter_by(child_id=child_id).first()
    mentor = link.mentor if link else None

    return render_template("child_dashboard.html", child=child, mentor=mentor)


# ---------------------------
# CELEBRATIONS
# ---------------------------

@app.route("/celebration", methods=["GET", "POST"])
def manage_celebrations():
    # create new celebration
    if request.method == "POST":
        title = request.form["title"].strip()
        description = request.form["description"].strip()
        img = request.form.get("img", "").strip()

        if not title or not description:
            flash("Title and description are required.", "danger")
            return redirect(url_for("manage_celebrations"))

        c = Celebration(
            title=title,
            description=description,
            img=img if img else None,
            date=datetime.utcnow().strftime("%d-%m-%Y"),
        )
        db.session.add(c)
        db.session.commit()
        flash("Celebration posted!", "success")
        return redirect(url_for("manage_celebrations"))

    # show form + all celebrations
    celebrations = Celebration.query.order_by(Celebration.id.desc()).all()
    return render_template("celebration.html", celebrations=celebrations)


@app.route("/celebration/<int:cele_id>/like", methods=["POST"])
def like_celebration(cele_id):
    if "user_id" not in session:
        flash("Please login to like posts.", "danger")
        return redirect(url_for("login"))

    Celebration.query.get_or_404(cele_id)

    # prevent same user liking same post twice
    existing = CelebrationLike.query.filter_by(
        celebration_id=cele_id,
        user_id=session["user_id"]
    ).first()

    if not existing:
        like = CelebrationLike(
            celebration_id=cele_id,
            user_id=session["user_id"]
        )
        db.session.add(like)
        db.session.commit()

    return redirect(url_for("manage_celebrations"))


@app.route("/celebration/<int:cele_id>/comment", methods=["POST"])
def comment_celebration(cele_id):
    if "user_id" not in session:
        flash("Please login to comment.", "danger")
        return redirect(url_for("login"))

    Celebration.query.get_or_404(cele_id)

    text = request.form.get("text", "").strip()
    if text:
        cm = CelebrationComment(
            celebration_id=cele_id,
            user_id=session["user_id"],
            text=text
        )
        db.session.add(cm)
        db.session.commit()

    return redirect(url_for("manage_celebrations"))


# ---------------------------
# MENTOR SECTION
# ---------------------------

@app.route("/mentor_children")
def mentor_children():
    # only mentors can access
    if "user_id" not in session or session.get("role") != "mentor":
        flash("Please login as mentor to view assigned children.", "danger")
        return redirect(url_for("login"))

    # Logged-in user record
    user = User.query.get_or_404(session["user_id"])

    # Match this user with the Mentor profile using email
    mentor = Mentor.query.filter_by(email=user.email).first()
    if not mentor:
        # no mentor profile for this login
        flash("No mentor profile found for this account.", "warning")
        return render_template("mentor_children.html", children=[])

    # All links where this mentor is assigned
    links = MentorChild.query.filter_by(mentor_id=mentor.id).all()
    children = [link.child for link in links]

    return render_template("mentor_children.html", children=children)


@app.route("/admin/mentor_assignments")
def mentor_assignments():
    if "user_id" not in session or session.get("role") != "admin":
        flash("Only admin can view assignments.", "danger")
        return redirect(url_for("home"))

    mentors = Mentor.query.all()
    return render_template("admin_mentor_assignments.html", mentors=mentors)


@app.route("/mentor_sessions")
def mentor_sessions():
    mentor, user = get_logged_in_mentor()
    if not mentor:
        flash("Please login as a mentor.", "danger")
        return redirect(url_for("login"))

    requests = (MentorRequest.query
                .filter_by(mentor_id=mentor.id)
                .order_by(MentorRequest.request_date.desc())
                .all())

    return render_template("mentor_sessions.html", mentor=mentor, requests=requests)


@app.route("/my_requests")
def my_requests():
    # child must be logged in
    if "user_id" not in session or session.get("role") != "child":
        flash("Please login as a child to view your requests.", "danger")
        return redirect(url_for("login"))

    child_id = session["user_id"]

    # Get all requests made by this child
    requests = (MentorRequest.query
                .filter_by(child_id=child_id)
                .order_by(MentorRequest.request_date.desc())
                .all())

    return render_template("my_requests.html", requests=requests)


# mentor feedback

@app.route("/mentor/feedback/<int:child_id>", methods=["GET", "POST"])
def mentor_feedback(child_id):
    # must be mentor
    if "user_id" not in session or session.get("role") != "mentor":
        flash("Please login as a mentor to give feedback.", "danger")
        return redirect(url_for("login"))

    # map logged-in user -> Mentor record via email
    user = User.query.get_or_404(session["user_id"])
    mentor = Mentor.query.filter_by(email=user.email).first()
    if not mentor:
        flash("Mentor profile not found for this account.", "danger")
        return redirect(url_for("mentor_dashboard"))

    # check that this child is actually assigned to this mentor
    link = MentorChild.query.filter_by(child_id=child_id, mentor_id=mentor.id).first()
    if not link:
        flash("This child is not assigned to you.", "danger")
        return redirect(url_for("mentor_children"))

    child = link.child  # same as User.query.get(child_id)

    if request.method == "POST":
        rating = int(request.form["rating"])
        summary = request.form["summary"].strip()
        notes = request.form["notes"].strip()

        fb = MentorFeedback(
            mentor_id=mentor.id,
            child_id=child.id,
            rating=rating,
            summary=summary,
            notes=notes,
        )
        db.session.add(fb)
        db.session.commit()

        flash("Feedback saved.", "success")
        return redirect(url_for("mentor_feedback", child_id=child.id))

    # GET – show previous feedbacks for this child by this mentor
    feedbacks = (
        MentorFeedback.query
        .filter_by(mentor_id=mentor.id, child_id=child.id)
        .order_by(MentorFeedback.created_at.desc())
        .all()
    )
    return render_template(
        "mentor_feedback.html",
        child=child,
        mentor=mentor,
        feedbacks=feedbacks,
    )


# child feedback view

@app.route("/child/feedback")
def child_feedback():
    # only logged-in child can view this
    if "user_id" not in session or session.get("role") != "child":
        flash("Please login as a child to view feedback.", "danger")
        return redirect(url_for("login"))

    child_id = session["user_id"]

    # get all feedback records for this child
    feedback_list = (
        MentorFeedback.query
        .filter_by(child_id=child_id)
        .order_by(MentorFeedback.created_at.desc())   # FIXED HERE
        .all()
    )

    return render_template("child_feedback.html", feedback=feedback_list)


# ---------------------------
# SIMPLE ADMIN PAGES
# ---------------------------

@app.route('/mentor')
def view_mentors():
    # show only verified mentors
    mentors = Mentor.query.filter_by(status="verified").all()
    return render_template('mentor.html', mentors=mentors)


@app.route("/users")
def view_children():
    # only admin can see registered children
    if "user_id" not in session or session.get("role") != "admin":
        flash("Only admin can view registered children.", "danger")
        return redirect(url_for("home"))

    # get all users whose role is child
    children = User.query.filter_by(role="child").order_by(User.id.asc()).all()

    return render_template("admin_children.html", children=children)


@app.route("/admin/journal/edit/<int:journal_id>", methods=["GET", "POST"])
def edit_journal(journal_id):
    if session.get("role") != "admin":
        abort(403)

    journal = Journal.query.get_or_404(journal_id)

    if request.method == "POST":
        journal.mood = request.form["mood"]
        journal.note = request.form["note"]
        db.session.commit()
        flash("Journal updated successfully", "success")
        return redirect(url_for("admin_journals"))

    return render_template("edit_journal.html", journal=journal)


@app.route("/admin/journal/delete/<int:journal_id>", methods=["POST"])
def delete_journal(journal_id):
    if session.get("role") != "admin":
        abort(403)

    journal = Journal.query.get_or_404(journal_id)
    db.session.delete(journal)
    db.session.commit()

    flash("Journal deleted successfully", "danger")
    return redirect(url_for("admin_journals"))


@app.route("/journal", methods=["GET", "POST"])
def view_journals():
    # Only child can use the journal
    if "user_id" not in session or session.get("role") != "child":
        flash("Please login as a child to use the journal.", "danger")
        return redirect(url_for("login"))

    # Save new entry
    if request.method == "POST":
        mood = request.form.get("mood", "")
        note = request.form.get("note", "").strip()

        if note:
            entry = Journal(
                user_id=session["user_id"],
                mood=mood,
                note=note,
            )
            db.session.add(entry)
            db.session.commit()
            flash("Journal entry saved.", "success")

        # IMPORTANT: redirect back to the same page,
        # so you don't get a blank page after POST
        return redirect(url_for("view_journals"))

    # GET – show all previous entries of this child
    entries = (
        Journal.query
        .filter_by(user_id=session["user_id"])
        .order_by(Journal.date.desc())
        .all()
    )

    return render_template("journal.html", entries=entries)


@app.route('/add_mentor', methods=['GET', 'POST'])
def add_mentor():
    # optional: only admin can add mentors
    if session.get("role") != "admin":
        flash("Only admin can add mentors.", "danger")
        return redirect(url_for("home"))

    if request.method == 'POST':
        name = request.form['name']
        expertise = request.form['expertise']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])

        mentor = Mentor(
            name=name,
            expertise=expertise,
            email=email,
            password=password,
            status="verified"
        )
        db.session.add(mentor)
        db.session.commit()

        flash("Mentor added successfully!", "success")
        return redirect(url_for('view_mentors'))

    return render_template('add_mentor.html')


# child progress report for admin

@app.route("/admin/child_progress")
def child_progress_report():
    if "user_id" not in session or session.get("role") != "admin":
        flash("Only admin can view child progress reports.", "danger")
        return redirect(url_for("home"))

    feedbacks = (
        MentorFeedback.query
        .order_by(MentorFeedback.created_at.desc())
        .all()
    )
    return render_template("admin_child_progress.html", feedbacks=feedbacks)


# -------------------------
# utilities for mentor dashboard
# -------------------------

def get_logged_in_mentor():
    """Return (mentor, user) or (None, None) for current session."""
    if "user_id" not in session or session.get("role") != "mentor":
        return None, None

    user = User.query.get(session["user_id"])
    if not user:
        return None, None

    mentor = Mentor.query.filter_by(email=user.email).first()
    return mentor, user


@app.route("/mentor_journals")
def mentor_journals():
    mentor, user = get_logged_in_mentor()
    if not mentor:
        flash("Please login as a mentor.", "danger")
        return redirect(url_for("login"))

    links = MentorChild.query.filter_by(mentor_id=mentor.id).all()
    child_ids = [link.child_id for link in links]

    journals = []
    if child_ids:
        journals = (Journal.query
                    .filter(Journal.user_id.in_(child_ids))
                    .order_by(Journal.date.desc())
                    .all())

    return render_template("mentor_journals.html", mentor=mentor, journals=journals)


@app.route("/mentor_certificates")
def mentor_certificates():
    mentor, user = get_logged_in_mentor()
    if not mentor:
        flash("Please login as a mentor.", "danger")
        return redirect(url_for("login"))

    links = MentorChild.query.filter_by(mentor_id=mentor.id).all()
    child_ids = [link.child_id for link in links]

    results = []
    if child_ids:
        results = (QuizResult.query
                   .filter(QuizResult.user_id.in_(child_ids))
                   .order_by(QuizResult.date_taken.desc())
                   .all())

    return render_template("mentor_certificates.html", mentor=mentor, results=results)


@app.route("/mentor_celebrations")
def mentor_celebrations():
    mentor, user = get_logged_in_mentor()
    if not mentor:
        flash("Please login as a mentor.", "danger")
        return redirect(url_for("login"))

    celebrations = Celebration.query.order_by(Celebration.id.desc()).all()
    return render_template("mentor_celebrations.html", mentor=mentor, celebrations=celebrations)


# ---------------------------
# MAIN START
# ---------------------------

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
