# simple_insert_data.py
import psycopg2

def insert_simple_data():
    conn = psycopg2.connect(
        host="localhost",
        database="school_portal", 
        user="school_user",
        password="school123"
    )
    cursor = conn.cursor()
    
    # Solo 5 nuevos estudiantes para empezar
    new_students = [
        ('Luis', 'Ramírez', '11th', '2023-08-15', 'active'),
        ('Elena', 'Castro', '11th', '2023-08-15', 'active'),
        ('Diego', 'Morales', '10th', '2024-01-10', 'active'),
        ('Paula', 'Rojas', '10th', '2024-01-10', 'active'),
        ('Andrés', 'Silva', '11th', '2022-08-20', 'active')
    ]
    
    for student in new_students:
        cursor.execute(
            "INSERT INTO dim_student (first_name, last_name, grade_level, enrollment_date, status) VALUES (%s, %s, %s, %s, %s)",
            student
        )
    
    # Algunos datos de rendimiento
    cursor.execute("""
        INSERT INTO fact_academic_performance 
        (student_id, teacher_id, course_id, school_id, date_id, grade_value, assignment_type, submission_date, attendance_status) 
        VALUES 
        (6, 1, 1, 1, 1, 88.0, 'homework', '2024-01-22', 'present'),
        (7, 2, 2, 1, 2, 92.5, 'quiz', '2024-01-23', 'present'),
        (8, 3, 3, 2, 3, 85.0, 'exam', '2024-01-24', 'present')
    """)
    
    conn.commit()
    cursor.close()
    conn.close()
    print("Nuevos datos insertados exitosamente")

if __name__ == "__main__":
    insert_simple_data()