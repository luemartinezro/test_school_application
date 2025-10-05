#libraries

import streamlit as st
import pandas as pd
import psycopg2
import plotly.express as px
import plotly.graph_objects as go

# Page configuration
st.set_page_config(
    page_title="Educational Portal - Dashboard", 
    page_icon="🎓", 
    layout="wide"
)

# Data connection - Postgres database
@st.cache_resource
def init_connection():
    try:
        conn = psycopg2.connect(
            host="localhost",
            database="school_portal",
            user="school_user",
            password="school123"
        )
        return conn
    except Exception as e:
        st.error(f"Database connection error: {e}")
        return None

conn = init_connection()

# Only show content if connection is successful
if conn is None:
    st.error("Database connection failed. Please check your PostgreSQL configuration.")
    st.stop()

# Title

school_project =  st.sidebar.radio('school_project', ["Student","Teacher","Parent"])

st.title("Educational Portal - Dashboard")
st.markdown("Academic monitoring system and platform use")
st.markdown("---")

# Sidebar filters
st.sidebar.header("Filters")
school_filter = st.sidebar.selectbox(
    "Schools", 
    ["All", "Lincoln High School", "Roosevelt High School"]
)
grade_filter = st.sidebar.selectbox(
    "Grade", 
    ["All", "10th", "11th", "12th"]
)
#user_type_filter = st.sidebar.selectbox(
#    "User Type", 
#    ["All", "Student", "Teacher", "Parent", "School Clerk"]
#)

# Safe SQL query function
def safe_sql_query(query, default_value="N/A"):
    """Execute SQL query safely with error handling"""
    try:
        result = pd.read_sql(query, conn)
        if not result.empty:
            return result.iloc[0][0]
        return default_value
    except Exception as e:
        st.sidebar.warning(f"Query failed: {e}")
        return default_value

# ============================================================================
# PRINCIPAL METRICS SECTION


if school_project == "Teacher":

    st.subheader("Principal Metrics")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        avg_grade = safe_sql_query(
            "SELECT AVG(grade_value) as avg_grade FROM fact_academic_performance", 
            0
        )
        if avg_grade != "N/A":
            st.metric("General Average", f"{avg_grade:.1f}", "Points")
        else:
            st.metric("General Average", "N/A")

    with col2:
        total_students = safe_sql_query(
            "SELECT COUNT(*) AS total_students FROM dim_student WHERE status='active'", 
            0
        )
        st.metric('Active Students', total_students)

    with col3:
        avg_usage = safe_sql_query(
            "SELECT AVG(session_duration_minutes) AS avg_usage FROM fact_platform_usage", 
            0
        )
        if avg_usage != "N/A":
            st.metric("Average Usage", f"{avg_usage:.1f} min")
        else:
            st.metric("Average Usage", "N/A")

    with col4:
        attendance_rate = safe_sql_query(""" 
            SELECT 
                COUNT(CASE WHEN attendance_status = 'present' THEN 1 END) * 100.0/ COUNT(*) AS attendance_rate
            FROM fact_academic_performance
        """, 0)
        if attendance_rate != "N/A":
            st.metric("Attendance Rate", f"{attendance_rate:.1f}%")
        else:
            st.metric("Attendance Rate", "N/A")

    # ============================================================================
    # PERFORMANCE ANALYSIS SECTION

    st.subheader("Performance Analysis")
    col1, col2 = st.columns(2)

    with col1:
        try:
            query = """ 
            SELECT c.course_name, AVG(f.grade_value) as avg_grade
            FROM fact_academic_performance f
            JOIN dim_course c ON f.course_id = c.course_id
            GROUP BY c.course_name
            """
            df_grades = pd.read_sql(query, conn)
            fig = px.bar(df_grades, x='course_name', y='avg_grade',
                         title="Average Grades by Subject",
                         color='avg_grade',
                         color_continuous_scale='viridis',
                         labels={'course_name': 'Course', 'avg_grade': 'Average'})
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(f"Error loading performance chart: {e}")

    with col2:
        try:
            query = "SELECT grade_value FROM fact_academic_performance"
            df_dist = pd.read_sql(query, conn)
            fig = px.histogram(df_dist, x='grade_value', 
                               title="Grade Distribution",
                               nbins=10,
                               labels={'grade_value': 'Grade', 'count': 'Students'})
            st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(f"Error loading distribution chart: {e}")

        # Recent Educational Content
    st.subheader("Recent Educational Content")
    try:
        query = """
        SELECT 
            dc.title,
            dc.content_type,
            du.first_name || ' ' || du.last_name as teacher_name,
            dc.upload_date,
            dc.file_type,
            COUNT(fi.interaction_id) as view_count
        FROM dim_content dc
        JOIN dim_user du ON dc.teacher_id = du.user_id
        LEFT JOIN fact_content_interaction fi ON dc.content_id = fi.content_id
        GROUP BY dc.content_id, dc.title, dc.content_type, teacher_name, dc.upload_date, dc.file_type
        ORDER BY dc.upload_date DESC
        LIMIT 10
        """
        recent_content = pd.read_sql(query, conn)
        if not recent_content.empty:
            st.dataframe(recent_content, use_container_width=True)
        else:
            st.info("No educational content available")
    except Exception as e:
        st.error(f"Error loading recent content: {e}")
    
    # ============================================================================
    # DETAILED STUDENT PERFORMANCE DATA
    
    
    st.subheader("Detailed Student Performance Data")
    try:
        query = """ 
        SELECT
            s.first_name as name,
            s.last_name as last_name,
            s.grade_level as grade,
            c.course_name as course_name,
            f.grade_value as grades,
            f.assignment_type as assignment_type,
            f.attendance_status as attendance_status
        FROM fact_academic_performance f
        JOIN dim_student s ON f.student_id = s.student_id
        JOIN dim_course c ON f.course_id = c.course_id
        ORDER BY s.last_name, s.first_name
        """
        df_detailed = pd.read_sql(query, conn)
        st.dataframe(df_detailed, use_container_width=True)
    except Exception as e:
        st.error(f"Error loading detailed data: {e}")

    st.subheader("Upload files to tasks")
    # Unpload docs    
    Unpload_files = st.file_uploader("Choose the CSV files", accept_multiple_files=True)
    for files in Unpload_files:
        st.write(files.name)
        st.dataframe(pd.read_csv(files))

if school_project == "Parent":
        
    # USAGE AND ATTENDANCE ANALYSIS SECTION
    st.subheader("Usage and Attendance Analysis")
    col1, col2 = st.columns(2)
    with col1:
        try:
            query = """
            SELECT s.first_name, s.last_name,
                COUNT(CASE WHEN f.attendance_status = 'present' THEN 1 END) * 100.0/ COUNT(*) AS attendance_rate
            FROM fact_academic_performance f
            JOIN dim_student s ON f.student_id = s.student_id
            GROUP BY s.student_id, s.first_name, s.last_name
            """
            df_attendance = pd.read_sql(query, conn)
            df_attendance['full_name'] = df_attendance['first_name'] + ' ' + df_attendance['last_name']
            fig = px.bar(df_attendance, x='full_name', y='attendance_rate', 
                         title='Attendance Rate per Student',
                         labels={'attendance_rate': 'Attendance Rate (%)', 'full_name': 'Student'})
            st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(f"Error loading attendance chart: {e}")
    with col2:
        try:
            query = """ 
            SELECT d.full_date, AVG(f.session_duration_minutes) AS avg_usage
            FROM fact_platform_usage f
            JOIN dim_date d ON f.date_id = d.date_id
            GROUP BY d.full_date
            ORDER BY d.full_date
            """
            df_usage = pd.read_sql(query, conn)
            fig = px.line(df_usage, x='full_date', y='avg_usage', 
                          title='Average Session Time per Day',
                          markers=True,
                          labels={'full_date': 'Date', 'avg_usage': 'Minutes'})
            st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(f"Error loading usage chart: {e}")
    # ============================================================================
    # EDUCATIONAL CONTENT ANALYTICS SECTION
    st.subheader("Educational Content Analytics")
    col1, col2 = st.columns(2)
    with col1:
        # Content Metrics
        try:
            query = """
            SELECT 
                COUNT(DISTINCT dc.content_id) as total_content,
                COUNT(DISTINCT dc.teacher_id) as active_teachers,
                SUM(CASE WHEN interaction_type = 'download' THEN 1 ELSE 0 END) as total_downloads
            FROM dim_content dc
            LEFT JOIN fact_content_interaction fi ON dc.content_id = fi.content_id
            """
            content_stats = pd.read_sql(query, conn).iloc[0]
            st.metric("Total Content", content_stats['total_content'])
            st.metric("Active Teachers", content_stats['active_teachers'])
            st.metric("Content Downloads", content_stats['total_downloads'])
        except Exception as e:
            st.error(f"Error loading content metrics: {e}")
    with col2:
        # Content Usage by Type
        try:
            query = """
            SELECT 
                dc.content_type,
                COUNT(fi.interaction_id) as interaction_count
            FROM fact_content_interaction fi
            JOIN dim_content dc ON fi.content_id = dc.content_id
            GROUP BY dc.content_type
            """
            content_usage = pd.read_sql(query, conn)
            if not content_usage.empty:
                fig = px.pie(content_usage, values='interaction_count', names='content_type',
                             title='Content Usage by Type')
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No content interaction data available")
        except Exception as e:
            st.error(f"Error loading content usage: {e}")
    # User Activity by Role
    st.subheader("User Activity by Role")
    try:
        query = """
        SELECT 
            du.user_type,
            COUNT(DISTINCT fi.user_id) as active_users,
            COUNT(fi.interaction_id) as total_interactions
        FROM fact_content_interaction fi
        JOIN dim_user du ON fi.user_id = du.user_id
        GROUP BY du.user_type
        """
        user_activity = pd.read_sql(query, conn)
        if not user_activity.empty:
            fig = px.bar(user_activity, x='user_type', y='total_interactions',
                         title='User Interactions by Role',
                         color='user_type',
                         labels={'user_type': 'User Type', 'total_interactions': 'Total Interactions'})
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No user activity data available")
    except Exception as e:
        st.error(f"Error loading user activity: {e}")

if school_project == "Student":

    # Recent Educational Content
    st.subheader("Recent Educational Content")
    try:
        query = """
        SELECT 
            dc.title,
            dc.content_type,
            du.first_name || ' ' || du.last_name as teacher_name,
            dc.upload_date,
            dc.file_type,
            COUNT(fi.interaction_id) as view_count
        FROM dim_content dc
        JOIN dim_user du ON dc.teacher_id = du.user_id
        LEFT JOIN fact_content_interaction fi ON dc.content_id = fi.content_id
        GROUP BY dc.content_id, dc.title, dc.content_type, teacher_name, dc.upload_date, dc.file_type
        ORDER BY dc.upload_date DESC
        LIMIT 10
        """
        recent_content = pd.read_sql(query, conn)
        if not recent_content.empty:
            st.dataframe(recent_content, use_container_width=True)
        else:
            st.info("No educational content available")
    except Exception as e:
        st.error(f"Error loading recent content: {e}")
    
    # ============================================================================
    # DETAILED STUDENT PERFORMANCE DATA
    
    
    st.subheader("Detailed Student Performance Data")
    try:
        query = """ 
        SELECT
            s.first_name as name,
            s.last_name as last_name,
            s.grade_level as grade,
            c.course_name as course_name,
            f.grade_value as grades,
            f.assignment_type as assignment_type,
            f.attendance_status as attendance_status
        FROM fact_academic_performance f
        JOIN dim_student s ON f.student_id = s.student_id
        JOIN dim_course c ON f.course_id = c.course_id
        ORDER BY s.last_name, s.first_name
        """
        df_detailed = pd.read_sql(query, conn)
        st.dataframe(df_detailed, use_container_width=True)
    except Exception as e:
        st.error(f"Error loading detailed data: {e}")

    st.subheader("Upload files to tasks")
    # Unpload docs    
    Unpload_files = st.file_uploader("Choose the CSV files", accept_multiple_files=True)
    for files in Unpload_files:
        st.write(files.name)
        st.dataframe(pd.read_csv(files)) 
# ============================================================================
# FOOTER

st.markdown("---")
st.caption("**Educational Analytics System** | Developed for technical demonstration")
st.caption("Database: PostgreSQL | Dashboard: Streamlit | Visualizations: Plotly")