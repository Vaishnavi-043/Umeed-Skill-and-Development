from extensions import db
from datetime import date, datetime

# QUIZ MODELS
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



class Mentor(db.Model):
    __tablename__ = "mentors"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    expertise = db.Column(db.String(200))
    email = db.Column(db.String(120), unique=True)
    password = db.Column(db.String(200))
    status = db.Column(db.String(50), default="verified")


#menor module

class MentorRequest(db.Model):
    __tablename__ = 'mentor_requests'
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, nullable=False)
    mentor_id = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.Text)
    status = db.Column(db.String(50), default="Pending")
    request_date = db.Column(db.DateTime, default=db.func.current_timestamp())

class Mentor(db.Model):
    __tablename__ = 'mentors'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    expertise = db.Column(db.String(200))
    email = db.Column(db.String(120))
    password = db.Column(db.String(120))
    status = db.Column(db.String(50), default="verified")