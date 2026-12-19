CREATE DATABASE IF NOT EXISTS course_planner;
USE course_planner;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS enrollments;
DROP TABLE IF EXISTS prerequisites;
DROP TABLE IF EXISTS sections;
DROP TABLE IF EXISTS courses;
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS instructors;
DROP TABLE IF EXISTS registrars;
DROP TABLE IF EXISTS administrators;
SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE administrators (
    admin_id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    middle_name VARCHAR(50) DEFAULT '',
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    is_verified TINYINT(1) DEFAULT 1,
    verification_code VARCHAR(10) DEFAULT NULL
);

CREATE TABLE registrars (
    registrar_id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    middle_name VARCHAR(50) DEFAULT '',
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    is_verified TINYINT(1) DEFAULT 1,
    verification_code VARCHAR(10) DEFAULT NULL
);

CREATE TABLE instructors (
    instructor_id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    middle_name VARCHAR(50) DEFAULT '',
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    department VARCHAR(50) DEFAULT 'CSAI',
    is_verified TINYINT(1) DEFAULT 1,
    verification_code VARCHAR(10) DEFAULT NULL
);

CREATE TABLE students (
    student_id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    middle_name VARCHAR(50) DEFAULT '',
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    earned_credit_hours INT DEFAULT 0,
    is_verified TINYINT(1) DEFAULT 0,
    verification_code VARCHAR(10) DEFAULT NULL
);

CREATE TABLE courses (
    course_id INT PRIMARY KEY AUTO_INCREMENT,
    admin_id INT,
    course_name VARCHAR(120) NOT NULL,
    credit_hours INT NOT NULL,
    FOREIGN KEY (admin_id) REFERENCES administrators(admin_id) ON DELETE SET NULL
);

CREATE TABLE prerequisites (
    course_id INT NOT NULL,
    prerequisite_course_id INT NOT NULL,
    PRIMARY KEY (course_id, prerequisite_course_id),
    FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE,
    FOREIGN KEY (prerequisite_course_id) REFERENCES courses(course_id) ON DELETE CASCADE
);

CREATE TABLE sections (
    section_id INT PRIMARY KEY AUTO_INCREMENT,
    course_id INT NOT NULL,
    instructor_id INT,
    registrar_id INT,
    semester VARCHAR(30) NOT NULL,
    capacity INT NOT NULL,
    room VARCHAR(30) NOT NULL,
    days VARCHAR(30) NOT NULL DEFAULT 'Sun/Tue',
    start_time VARCHAR(10) NOT NULL,
    end_time VARCHAR(10) NOT NULL,
    FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE,
    FOREIGN KEY (instructor_id) REFERENCES instructors(instructor_id) ON DELETE SET NULL,
    FOREIGN KEY (registrar_id) REFERENCES registrars(registrar_id) ON DELETE SET NULL
);

CREATE TABLE enrollments (
    enrollment_id INT PRIMARY KEY AUTO_INCREMENT,
    student_id INT NOT NULL,
    section_id INT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Enrolled',
    grade_mark FLOAT DEFAULT NULL,
    grade_letter VARCHAR(2) DEFAULT NULL,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (section_id) REFERENCES sections(section_id) ON DELETE CASCADE
);

CREATE INDEX idx_courses_name ON courses(course_name);
CREATE INDEX idx_sections_semester ON sections(semester);
CREATE INDEX idx_enrollments_student ON enrollments(student_id);
CREATE INDEX idx_enrollments_section ON enrollments(section_id);

-- ==========================================
-- Seed Data (Hashed Passwords with pbkdf2)
-- Demo Passwords:
--   admin@zewailcity.edu.eg      / admin123
--   registrar@zewailcity.edu.eg  / reg123
--   rakha@zewailcity.edu.eg      / inst123
--   student@zewailcity.edu.eg    / stud123
--   fawzy@zewailcity.edu.eg      / stud123
-- ==========================================

INSERT INTO administrators (first_name, middle_name, last_name, email, password, is_verified)
VALUES ('Admin', '', 'User', 'admin@zewailcity.edu.eg', 'pbkdf2:sha256:1000000$S5OsH4FwVO6txvf7$007d28285b764d206bc444ae8c11638b6bf62b9c8b506eec196295a2b0048b53', 1);

INSERT INTO registrars (first_name, middle_name, last_name, email, password, is_verified)
VALUES ('Registrar', '', 'Office', 'registrar@zewailcity.edu.eg', 'pbkdf2:sha256:1000000$gUoqPqcJRpIu7wkS$f0566a9b3d43b81d6f79c7398f6add7f55f76d441672b7afd5f391c9b01f07d4', 1);

INSERT INTO instructors (first_name, middle_name, last_name, email, password, department, is_verified)
VALUES ('Mohamed', 'Sami', 'Rakha', 'rakha@zewailcity.edu.eg', 'pbkdf2:sha256:1000000$j2uYxAhifZAHGDOB$261576b0ddc75ae7822bc6e8363f3411cdfa511ed05f3f60366587f79211ce08', 'CSAI', 1);

INSERT INTO students (first_name, middle_name, last_name, email, password, earned_credit_hours, is_verified) VALUES
('Mazen', '', 'Mohamed', 'student@zewailcity.edu.eg', 'pbkdf2:sha256:1000000$yrsJSdNtTgC3qzw7$cb9329462b3629880afc2daa600f860653b5b0e19ccb90b318bc1754d6638be9', 6, 1),
('Ahmed', '', 'Fawzy', 'fawzy@zewailcity.edu.eg', 'pbkdf2:sha256:1000000$3vm43ndIVaujqlRs$983b56d506142608fe05eb92dcb52f73be7479b1d7f32e6b4b425389093f7b31', 3, 1);

INSERT INTO courses (admin_id, course_name, credit_hours) VALUES
(1, 'CSAI 101 - Programming Fundamentals', 3),
(1, 'CSAI 102 - Data Structures', 3),
(1, 'CSAI 203 - Introduction to Software Engineering', 3),
(1, 'CSAI 204 - Database Systems', 3),
(1, 'CSAI 301 - Artificial Intelligence', 3),
(1, 'MATH 101 - Calculus I', 3);

-- Prerequisites:
-- CSAI 102 requires CSAI 101
-- CSAI 203 requires CSAI 102
-- CSAI 204 requires CSAI 102
-- CSAI 301 requires CSAI 102 and MATH 101
INSERT INTO prerequisites (course_id, prerequisite_course_id) VALUES
(2, 1),
(3, 2),
(4, 2),
(5, 2),
(5, 6);

-- Past & Current Semester Sections
INSERT INTO sections (course_id, instructor_id, registrar_id, semester, capacity, room, days, start_time, end_time) VALUES
(1, 1, 1, 'Spring 2026', 30, 'B101', 'Sun/Tue', '09:00', '10:30'),
(2, 1, 1, 'Spring 2026', 30, 'B102', 'Mon/Wed', '10:30', '12:00'),
(3, 1, 1, 'Fall 2026', 25, 'B203', 'Sun/Tue', '10:00', '11:30'),
(4, 1, 1, 'Fall 2026', 25, 'B204', 'Sun/Tue', '10:30', '12:00'),
(5, 1, 1, 'Fall 2026', 20, 'B301', 'Mon/Wed', '12:00', '13:30'),
(6, 1, 1, 'Fall 2026', 30, 'C105', 'Mon/Wed', '09:00', '10:30');

-- Sample Past Graded Enrollments (for Transcript & GPA demo)
-- Mazen passed CSAI 101 (A, 94) and CSAI 102 (B+, 86) -> CGPA = 3.65 (21 credit limit)
INSERT INTO enrollments (student_id, section_id, status, grade_mark, grade_letter) VALUES
(1, 1, 'Passed', 94.0, 'A'),
(1, 2, 'Passed', 86.0, 'B+'),
(1, 3, 'Enrolled', NULL, NULL),
(2, 1, 'Passed', 72.0, 'C');
