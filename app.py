from flask import Flask, request, render_template, redirect, session, url_for, abort
from models import db, User, Operation
from werkzeug.security import generate_password_hash, check_password_hash
import requests
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:postgres@localhost:5432/finance_app_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = 'f7d8a9e2c4b1f6d3e8a9c2b4f7d8a9e2'

db.init_app(app)

# Создаём таблицы, если их нет (на всякий случай)
with app.app_context():
    db.create_all()

# ------------------------------------------------------------------
# 1. Регистрация 
# ------------------------------------------------------------------
@app.route('/reg', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('register.html')
    
    # POST
    data = request.get_json()
    if not data:
        return {"error": "JSON required"}, 400
    
    login = data.get('login')
    password = data.get('password')
    
    if not login or not password:
        return {"error": "login and password required"}, 400
    
    # Проверка, не занят ли логин
    existing = User.query.filter_by(name=login).first()
    if existing:
        return {"error": "User already exists"}, 400
    
    # Хэшируем пароль
    pwd_hash = generate_password_hash(password)
    new_user = User(name=login, password_hash=pwd_hash)
    db.session.add(new_user)
    db.session.commit()
    
    # Автоматически авторизуем после регистрации (сохраняем id в сессию)
    session['user_id'] = new_user.id
    return {"message": "OK"}, 200

# ------------------------------------------------------------------
# 2. Добавление операции 
# ------------------------------------------------------------------
@app.route('/add_operation', methods=['GET', 'POST'])
def add_operation():
    # Проверка авторизации
    if 'user_id' not in session:
        return redirect('/reg')
    
    if request.method == 'GET':
        return render_template('add_operation.html')
    
    # POST: обработка формы
    type_op = request.form.get('type_operation')
    amount = request.form.get('sum')
    date_str = request.form.get('date')
    payment = request.form.get('payment_method')  # может быть None, если не выбрано
    
    # Валидация
    if not type_op or not amount or not date_str:
        return render_template('add_operation.html', error="Заполните все поля")
    
    try:
        amount = float(amount)
        date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
    except:
        return render_template('add_operation.html', error="Неверный формат суммы или даты")
    
    # Логика варианта 5
    if type_op == 'income':
        payment_method = None
    elif type_op == 'expense':
        if payment not in ('CASH', 'CARD'):
            return render_template('add_operation.html', error="Для расхода укажите способ оплаты: наличные или карта")
        payment_method = payment
    else:
        return render_template('add_operation.html', error="Неверный тип операции")
    
    # Сохраняем
    op = Operation(
        user_id=session['user_id'],
        date=date_obj,
        sum=amount,
        type_operation=type_op,
        payment_method=payment_method
    )
    db.session.add(op)
    db.session.commit()
    
    return redirect(url_for('operations', currency='RUB'))

# ------------------------------------------------------------------
# 3. Просмотр операций с конвертацией валют
# ------------------------------------------------------------------
@app.route('/operations')
def operations():
    if 'user_id' not in session:
        return redirect('/reg')
    
    currency = request.args.get('currency', 'RUB')
    if currency not in ('RUB', 'EUR', 'USD'):
        currency = 'RUB'
    
    # Получаем все операции пользователя
    ops = Operation.query.filter_by(user_id=session['user_id']).order_by(Operation.date.desc()).all()
    
    # Конвертация
    rate = 1.0
    if currency in ('EUR', 'USD'):
        try:
            resp = requests.get(f'http://localhost:5001/rate?currency={currency}', timeout=3)
            if resp.status_code == 200:
                rate = resp.json()['rate']
            else:
                abort(500, description='Ошибка сервиса курсов')
        except Exception:
            abort(500, description='Не удалось连接到 сервису курсов')
    
    # Добавляем к каждой операции поле converted_sum
    for op in ops:
        if rate != 1:
            op.converted_sum = round(float(op.sum) / rate, 2)
        else:
            op.converted_sum = float(op.sum)
    
    return render_template('operations.html', operations=ops, currency=currency)

# ------------------------------------------------------------------
# 4. Логаут 
# ------------------------------------------------------------------
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect('/reg')

# ------------------------------------------------------------------
# Запуск
# ------------------------------------------------------------------
if __name__ == '__main__':
    app.run(port=5000, debug=True)