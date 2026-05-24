from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    
    operations = db.relationship('Operation', backref='user', lazy=True)

class Operation(db.Model):
    __tablename__ = 'operations'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    sum = db.Column(db.Numeric(10,2), nullable=False)
    type_operation = db.Column(db.String(10), nullable=False)
    payment_method = db.Column(db.String(10), nullable=True)  # NULL для доходов