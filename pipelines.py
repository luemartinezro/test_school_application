# etl_pipeline.py
import pandas as pd
import psycopg2
import logging
from datetime import datetime, timedelta
import os
from pathlib import Path

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('etl_pipeline.log'),
        logging.StreamHandler()
    ]
)

class EducationalETLPipeline:
    def __init__(self):
        self.source_conn = None
        self.target_conn = None
        self.processed_files = set()
        
    def connect_target(self):
        """Conectar al data warehouse PostgreSQL"""
        try:
            self.target_conn = psycopg2.connect(
                host="localhost",
                database="school_portal",
                user="school_user",
                password="school123"
            )
            logging.info("Conectado al data warehouse PostgreSQL")
            return True
        except Exception as e:
            logging.error(f"Error conectando al target: {e}")
            return False
    
    def extract_from_csv(self, file_path):
        """Extraer datos desde archivos CSV"""
        try:
            if not os.path.exists(file_path):
                logging.warning(f"Archivo no encontrado: {file_path}")
                return None
            
            df = pd.read_csv(file_path)
            logging.info(f"Datos extraídos de {file_path}: {len(df)} registros")
            return df
        except Exception as e:
            logging.error(f"Error extrayendo de CSV {file_path}: {e}")
            return None
    
    def extract_from_mysql(self):
        """Extraer datos desde MySQL (simulado para demo)"""
        # En producción, esto conectaría a una base de datos MySQL real
        try:
            # Simulamos datos de un sistema transaccional
            student_data = [
                (16, 'Marco', 'López', '11th', '2023-08-15', 'active'),
                (17, 'Teresa', 'Gómez', '10th', '2024-01-10', 'active'),
                (18, 'Raúl', 'Díaz', '12th', '2022-08-20', 'active')
            ]
            
            grade_data = [
                (16, 1, 1, 1, 1, 92.5, 'exam', '2024-02-01', 'present'),
                (17, 2, 2, 1, 2, 88.0, 'quiz', '2024-02-02', 'present'),
                (18, 3, 3, 2, 3, 95.0, 'project', '2024-02-03', 'present')
            ]
            
            logging.info("Datos extraídos de MySQL simulado")
            return student_data, grade_data
        except Exception as e:
            logging.error(f"Error extrayendo de MySQL: {e}")
            return None, None
    
    def transform_student_data(self, raw_data):
        """Transformar datos de estudiantes"""
        try:
            transformed = []
            for student in raw_data:
                # Aplicar transformaciones
                transformed_student = {
                    'student_id': student[0],
                    'first_name': student[1].strip().title(),
                    'last_name': student[2].strip().title(),
                    'grade_level': student[3],
                    'enrollment_date': student[4],
                    'status': student[5].lower()
                }
                transformed.append(transformed_student)
            
            logging.info(f"Estudiantes transformados: {len(transformed)}")
            return transformed
        except Exception as e:
            logging.error(f"Error transformando datos de estudiantes: {e}")
            return []
    
    def transform_grade_data(self, raw_data):
        """Transformar datos de calificaciones"""
        try:
            transformed = []
            for grade in raw_data:
                # Validar y transformar calificaciones
                if 0 <= grade[5] <= 100:  # Validar rango de calificación
                    transformed_grade = {
                        'student_id': grade[0],
                        'teacher_id': grade[1],
                        'course_id': grade[2],
                        'school_id': grade[3],
                        'date_id': grade[4],
                        'grade_value': round(grade[5], 2),
                        'assignment_type': grade[6].lower(),
                        'submission_date': grade[7],
                        'attendance_status': grade[8].lower()
                    }
                    transformed.append(transformed_grade)
            
            logging.info(f"Calificaciones transformadas: {len(transformed)}")
            return transformed
        except Exception as e:
            logging.error(f"Error transformando datos de calificaciones: {e}")
            return []
    
    def load_students(self, students_data):
        """Cargar estudiantes al data warehouse"""
        try:
            cursor = self.target_conn.cursor()
            
            for student in students_data:
                cursor.execute("""
                    INSERT INTO dim_student 
                    (student_id, first_name, last_name, grade_level, enrollment_date, status)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (student_id) DO UPDATE SET
                    first_name = EXCLUDED.first_name,
                    last_name = EXCLUDED.last_name,
                    status = EXCLUDED.status
                """, (
                    student['student_id'],
                    student['first_name'],
                    student['last_name'],
                    student['grade_level'],
                    student['enrollment_date'],
                    student['status']
                ))
            
            self.target_conn.commit()
            logging.info(f"Estudiantes cargados: {len(students_data)}")
            return True
        except Exception as e:
            logging.error(f"Error cargando estudiantes: {e}")
            self.target_conn.rollback()
            return False
    
    def load_grades(self, grades_data):
        """Cargar calificaciones al data warehouse"""
        try:
            cursor = self.target_conn.cursor()
            
            for grade in grades_data:
                cursor.execute("""
                    INSERT INTO fact_academic_performance 
                    (student_id, teacher_id, course_id, school_id, date_id, 
                     grade_value, assignment_type, submission_date, attendance_status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    grade['student_id'],
                    grade['teacher_id'],
                    grade['course_id'],
                    grade['school_id'],
                    grade['date_id'],
                    grade['grade_value'],
                    grade['assignment_type'],
                    grade['submission_date'],
                    grade['attendance_status']
                ))
            
            self.target_conn.commit()
            logging.info(f"Calificaciones cargadas: {len(grades_data)}")
            return True
        except Exception as e:
            logging.error(f"Error cargando calificaciones: {e}")
            self.target_conn.rollback()
            return False
    
    def run_data_quality_checks(self):
        """Ejecutar verificaciones de calidad de datos"""
        try:
            cursor = self.target_conn.cursor()
            
            # Verificar estudiantes sin calificaciones
            cursor.execute("""
                SELECT COUNT(*) 
                FROM dim_student s
                LEFT JOIN fact_academic_performance f ON s.student_id = f.student_id
                WHERE f.student_id IS NULL AND s.status = 'active'
            """)
            missing_grades = cursor.fetchone()[0]
            
            # Verificar calificaciones fuera de rango
            cursor.execute("""
                SELECT COUNT(*) 
                FROM fact_academic_performance 
                WHERE grade_value < 0 OR grade_value > 100
            """)
            invalid_grades = cursor.fetchone()[0]
            
            logging.info(f"Quality Check - Estudiantes sin calificaciones: {missing_grades}")
            logging.info(f"Quality Check - Calificaciones inválidas: {invalid_grades}")
            
            return missing_grades == 0 and invalid_grades == 0
        except Exception as e:
            logging.error(f"Error en quality checks: {e}")
            return False
    
    def run_pipeline(self):
        """Ejecutar pipeline ETL completo"""
        logging.info("Iniciando pipeline ETL...")
        
        try:
            # Conectar al target
            if not self.connect_target():
                return False
            
            # EXTRACT - Extraer datos de múltiples fuentes
            logging.info("Fase EXTRACT: Extrayendo datos...")
            
            # Datos de MySQL (simulado)
            mysql_students, mysql_grades = self.extract_from_mysql()
            
            # Datos de CSV (ejemplo)
            csv_data = self.extract_from_csv('new_students.csv')
            
            # TRANSFORM - Transformar datos
            logging.info("Fase TRANSFORM: Transformando datos...")
            
            transformed_students = self.transform_student_data(mysql_students)
            transformed_grades = self.transform_grade_data(mysql_grades)
            
            # LOAD - Cargar datos
            logging.info("Fase LOAD: Cargando datos...")
            
            if not self.load_students(transformed_students):
                return False
            
            if not self.load_grades(transformed_grades):
                return False
            
            # Quality Checks
            logging.info("Ejecutando verificaciones de calidad...")
            quality_ok = self.run_data_quality_checks()
            
            if quality_ok:
                logging.info("Pipeline ETL completado exitosamente")
                return True
            else:
                logging.warning("Pipeline completado con advertencias de calidad")
                return True
                
        except Exception as e:
            logging.error(f"Error en el pipeline ETL: {e}")
            return False
        finally:
            if self.target_conn:
                self.target_conn.close()

# Ejecutar el pipeline
if __name__ == "__main__":
    pipeline = EducationalETLPipeline()
    success = pipeline.run_pipeline()
    
    if success:
        print("Pipeline ETL ejecutado correctamente")
    else:
        print("Error en el pipeline ETL")