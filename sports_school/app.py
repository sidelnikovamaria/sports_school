from flask import Flask, render_template, request, redirect, url_for, flash
import database
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'

# Инициализация базы данных при запуске
database.init_db()

# Главная страница
@app.route('/')
def index():
    return render_template('index.html')

# ========== ТРЕНЕРЫ ==========

# Просмотр всех тренеров
@app.route('/coaches')
def coaches():
    conn = database.get_db_connection()
    coaches = conn.execute('SELECT * FROM coaches ORDER BY full_name').fetchall()
    conn.close()
    return render_template('coaches.html', coaches=coaches)

# Добавление тренера
@app.route('/coach/add', methods=['GET', 'POST'])
def add_coach():
    if request.method == 'POST':
        full_name = request.form['full_name']
        birth_date = request.form['birth_date']
        gender = request.form['gender']
        sport_type = request.form['sport_type']
        
        conn = database.get_db_connection()
        conn.execute('INSERT INTO coaches (full_name, birth_date, gender, sport_type) VALUES (?, ?, ?, ?)',
                    (full_name, birth_date, gender, sport_type))
        conn.commit()
        conn.close()
        
        flash('Тренер успешно добавлен', 'success')
        return redirect(url_for('coaches'))
    
    return render_template('coach_form.html', coach=None, title='Добавление тренера')

# Редактирование тренера
@app.route('/coach/edit/<int:id>', methods=['GET', 'POST'])
def edit_coach(id):
    conn = database.get_db_connection()
    
    if request.method == 'POST':
        full_name = request.form['full_name']
        birth_date = request.form['birth_date']
        gender = request.form['gender']
        sport_type = request.form['sport_type']
        
        conn.execute('UPDATE coaches SET full_name = ?, birth_date = ?, gender = ?, sport_type = ? WHERE id = ?',
                    (full_name, birth_date, gender, sport_type, id))
        conn.commit()
        conn.close()
        
        flash('Данные тренера обновлены', 'success')
        return redirect(url_for('coaches'))
    
    coach = conn.execute('SELECT * FROM coaches WHERE id = ?', (id,)).fetchone()
    conn.close()
    
    if coach is None:
        flash('Тренер не найден', 'error')
        return redirect(url_for('coaches'))
    
    return render_template('coach_form.html', coach=coach, title='Редактирование тренера')

# Удаление тренера
@app.route('/coach/delete/<int:id>')
def delete_coach(id):
    conn = database.get_db_connection()
    
    # Проверяем, есть ли у тренера спортсмены
    athletes_count = conn.execute('SELECT COUNT(*) FROM athletes WHERE coach_id = ?', (id,)).fetchone()[0]
    
    if athletes_count > 0:
        flash('Нельзя удалить тренера, у которого есть спортсмены', 'error')
    else:
        # Удаляем расписание тренера
        conn.execute('DELETE FROM schedule WHERE coach_id = ?', (id,))
        # Удаляем тренера
        conn.execute('DELETE FROM coaches WHERE id = ?', (id,))
        conn.commit()
        flash('Тренер успешно удален', 'success')
    
    conn.close()
    return redirect(url_for('coaches'))

# ========== СПОРТСМЕНЫ ==========

# Просмотр всех спортсменов
@app.route('/athletes')
def athletes():
    conn = database.get_db_connection()
    athletes = conn.execute('''
        SELECT a.*, c.full_name as coach_name 
        FROM athletes a 
        LEFT JOIN coaches c ON a.coach_id = c.id
        ORDER BY a.full_name
    ''').fetchall()
    
    coaches = conn.execute('SELECT id, full_name FROM coaches ORDER BY full_name').fetchall()
    conn.close()
    
    return render_template('athletes.html', athletes=athletes, coaches=coaches)

# Добавление спортсмена
@app.route('/athlete/add', methods=['GET', 'POST'])
def add_athlete():
    if request.method == 'POST':
        full_name = request.form['full_name']
        birth_date = request.form['birth_date']
        gender = request.form['gender']
        sport_type = request.form['sport_type']
        coach_id = request.form.get('coach_id') or None
        
        conn = database.get_db_connection()
        conn.execute('INSERT INTO athletes (full_name, birth_date, gender, sport_type, coach_id) VALUES (?, ?, ?, ?, ?)',
                    (full_name, birth_date, gender, sport_type, coach_id))
        conn.commit()
        conn.close()
        
        flash('Спортсмен успешно добавлен', 'success')
        return redirect(url_for('athletes'))
    
    conn = database.get_db_connection()
    coaches = conn.execute('SELECT id, full_name FROM coaches ORDER BY full_name').fetchall()
    conn.close()
    
    return render_template('athlete_form.html', athlete=None, coaches=coaches, title='Добавление спортсмена')

# Редактирование спортсмена
@app.route('/athlete/edit/<int:id>', methods=['GET', 'POST'])
def edit_athlete(id):
    conn = database.get_db_connection()
    
    if request.method == 'POST':
        full_name = request.form['full_name']
        birth_date = request.form['birth_date']
        gender = request.form['gender']
        sport_type = request.form['sport_type']
        coach_id = request.form.get('coach_id') or None
        
        conn.execute('UPDATE athletes SET full_name = ?, birth_date = ?, gender = ?, sport_type = ?, coach_id = ? WHERE id = ?',
                    (full_name, birth_date, gender, sport_type, coach_id, id))
        conn.commit()
        conn.close()
        
        flash('Данные спортсмена обновлены', 'success')
        return redirect(url_for('athletes'))
    
    athlete = conn.execute('SELECT * FROM athletes WHERE id = ?', (id,)).fetchone()
    coaches = conn.execute('SELECT id, full_name FROM coaches ORDER BY full_name').fetchall()
    conn.close()
    
    if athlete is None:
        flash('Спортсмен не найден', 'error')
        return redirect(url_for('athletes'))
    
    return render_template('athlete_form.html', athlete=athlete, coaches=coaches, title='Редактирование спортсмена')

# Удаление спортсмена
@app.route('/athlete/delete/<int:id>')
def delete_athlete(id):
    conn = database.get_db_connection()
    conn.execute('DELETE FROM athletes WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    
    flash('Спортсмен успешно удален', 'success')
    return redirect(url_for('athletes'))

# ========== РАСПИСАНИЕ ==========

# Просмотр расписания
@app.route('/schedule')
def schedule():
    conn = database.get_db_connection()
    
    # Получаем расписание с именами тренеров
    schedule_data = conn.execute('''
        SELECT s.*, c.full_name as coach_name 
        FROM schedule s 
        JOIN coaches c ON s.coach_id = c.id
        ORDER BY 
            CASE s.day_of_week 
                WHEN 'Понедельник' THEN 1
                WHEN 'Вторник' THEN 2
                WHEN 'Среда' THEN 3
                WHEN 'Четверг' THEN 4
                WHEN 'Пятница' THEN 5
                WHEN 'Суббота' THEN 6
                WHEN 'Воскресенье' THEN 7
                ELSE 8
            END,
            s.start_time
    ''').fetchall()
    
    coaches = conn.execute('SELECT id, full_name FROM coaches ORDER BY full_name').fetchall()
    conn.close()
    
    days_of_week = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье']
    
    return render_template('schedule.html', schedule=schedule_data, coaches=coaches, days_of_week=days_of_week)

# Добавление занятия в расписание
@app.route('/schedule/add', methods=['POST'])
def add_schedule():
    coach_id = request.form['coach_id']
    day_of_week = request.form['day_of_week']
    start_time = request.form['start_time']
    end_time = request.form['end_time']
    activity_type = request.form['activity_type']
    location = request.form.get('location', '')
    
    conn = database.get_db_connection()
    conn.execute('INSERT INTO schedule (coach_id, day_of_week, start_time, end_time, activity_type, location) VALUES (?, ?, ?, ?, ?, ?)',
                (coach_id, day_of_week, start_time, end_time, activity_type, location))
    conn.commit()
    conn.close()
    
    flash('Занятие добавлено в расписание', 'success')
    return redirect(url_for('schedule'))

# Удаление занятия из расписания
@app.route('/schedule/delete/<int:id>')
def delete_schedule(id):
    conn = database.get_db_connection()
    conn.execute('DELETE FROM schedule WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    
    flash('Занятие удалено из расписания', 'success')
    return redirect(url_for('schedule'))

# ========== НАЗНАЧЕНИЯ ==========

# Вывод данных о спортсменах и их тренерах
@app.route('/assignments')
def assignments():
    conn = database.get_db_connection()
    
    # Получаем всех спортсменов с их тренерами
    assignments = conn.execute('''
        SELECT 
            a.id as athlete_id,
            a.full_name as athlete_name,
            a.birth_date as athlete_birth_date,
            a.gender as athlete_gender,
            a.sport_type,
            c.id as coach_id,
            c.full_name as coach_name,
            c.birth_date as coach_birth_date,
            c.gender as coach_gender
        FROM athletes a
        LEFT JOIN coaches c ON a.coach_id = c.id
        ORDER BY a.sport_type, a.full_name
    ''').fetchall()
    
    # Получаем статистику
    stats = conn.execute('''
        SELECT 
            sport_type,
            COUNT(*) as total_athletes,
            COUNT(DISTINCT coach_id) as coaches_count
        FROM athletes 
        WHERE coach_id IS NOT NULL
        GROUP BY sport_type
    ''').fetchall()
    
    conn.close()
    
    return render_template('assignments.html', assignments=assignments, stats=stats)

# ========== РАБОТА С ТРЕНЕРАМИ ==========

@app.route('/coach/add', methods=['POST'])
def add_coach():
    # Получаем данные из формы
    full_name = request.form['full_name']
    birth_date = request.form['birth_date']
    gender = request.form['gender']
    sport_type = request.form['sport_type']
    
    # Добавляем в базу данных
    conn = database.get_db_connection()
    conn.execute('INSERT INTO coaches (full_name, birth_date, gender, sport_type) VALUES (?, ?, ?, ?)',
                (full_name, birth_date, gender, sport_type))
    conn.commit()
    conn.close()
    
    flash('Тренер добавлен!', 'success')
    return redirect(url_for('coaches'))

@app.route('/coach/delete/<int:id>')
def delete_coach(id):
    conn = database.get_db_connection()
    conn.execute('DELETE FROM coaches WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    
    flash('Тренер удален!', 'success')
    return redirect(url_for('coaches'))

# ========== РАБОТА СО СПОРТСМЕНАМИ ==========

@app.route('/athlete/add', methods=['POST'])
def add_athlete():
    full_name = request.form['full_name']
    birth_date = request.form['birth_date']
    gender = request.form['gender']
    sport_type = request.form['sport_type']
    coach_id = request.form.get('coach_id') or None
    
    conn = database.get_db_connection()
    conn.execute('INSERT INTO athletes (full_name, birth_date, gender, sport_type, coach_id) VALUES (?, ?, ?, ?, ?)',
                (full_name, birth_date, gender, sport_type, coach_id))
    conn.commit()
    conn.close()
    
    flash('Спортсмен добавлен!', 'success')
    return redirect(url_for('athletes'))

@app.route('/athlete/delete/<int:id>')
def delete_athlete(id):
    conn = database.get_db_connection()
    conn.execute('DELETE FROM athletes WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    
    flash('Спортсмен удален!', 'success')
    return redirect(url_for('athletes'))

# ========== РАБОТА С РАСПИСАНИЕМ ==========

@app.route('/schedule/add', methods=['POST'])
def add_schedule():
    coach_id = request.form['coach_id']
    day_of_week = request.form['day_of_week']
    start_time = request.form['start_time']
    end_time = request.form['end_time']
    activity_type = request.form['activity_type']
    location = request.form.get('location', '')
    
    conn = database.get_db_connection()
    conn.execute('INSERT INTO schedule (coach_id, day_of_week, start_time, end_time, activity_type, location) VALUES (?, ?, ?, ?, ?, ?)',
                (coach_id, day_of_week, start_time, end_time, activity_type, location))
    conn.commit()
    conn.close()
    
    flash('Тренировка добавлена в расписание!', 'success')
    return redirect(url_for('schedule'))

@app.route('/schedule/delete/<int:id>')
def delete_schedule(id):
    conn = database.get_db_connection()
    conn.execute('DELETE FROM schedule WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    
    flash('Тренировка удалена из расписания!', 'success')
    return redirect(url_for('schedule'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
