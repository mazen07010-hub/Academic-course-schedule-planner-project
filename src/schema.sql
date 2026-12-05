CREATE DATABASE IF NOT EXISTS course_planner;
USE course_planner;

CREATE TABLE administrator (
    admin_id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    middle_name VARCHAR(50),
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL
);

CREATE TABLE registrar (
    registrar_id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    middle_name VARCHAR(50),
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL
);

CREATE TABLE instructor (
    instructor_id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    middle_name VARCHAR(50),
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL,
    department VARCHAR(100) NOT NULL
);

CREATE TABLE student (
    student_id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    middle_name VARCHAR(50),
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL,
    earned_credit_hours INT DEFAULT 0
);

CREATE TABLE course (
    course_id INT PRIMARY KEY AUTO_INCREMENT,
    admin_id INT,
    course_name VARCHAR(100) NOT NULL,
    credit_hours INT NOT NULL,
    FOREIGN KEY (admin_id) REFERENCES administrator(admin_id) ON DELETE SET NULL
);

CREATE TABLE prerequisite (
    course_id INT NOT NULL,
    prerequisite_course_id INT NOT NULL,
    PRIMARY KEY (course_id, prerequisite_course_id),
    FOREIGN KEY (course_id) REFERENCES course(course_id) ON DELETE CASCADE,
    FOREIGN KEY (prerequisite_course_id) REFERENCES course(course_id) ON DELETE CASCADE
);

CREATE TABLE section (
    section_id INT PRIMARY KEY AUTO_INCREMENT,
    course_id INT NOT NULL,
    instructor_id INT,
    registrar_id INT,
    semester VARCHAR(30) NOT NULL,
    capacity INT NOT NULL,
    room VARCHAR(30) NOT NULL,
    day_of_week VARCHAR(20) NOT NULL,
    start_time VARCHAR(10) NOT NULL,
    end_time VARCHAR(10) NOT NULL,
    FOREIGN KEY (course_id) REFERENCES course(course_id) ON DELETE CASCADE,
    FOREIGN KEY (instructor_id) REFERENCES instructor(instructor_id) ON DELETE SET NULL,
    FOREIGN KEY (registrar_id) REFERENCES registrar(registrar_id) ON DELETE SET NULL
);

CREATE TABLE enrollment (
    enrollment_id INT PRIMARY KEY AUTO_INCREMENT,
    student_id INT NOT NULL,
    section_id INT NOT NULL,
    status VARCHAR(20) DEFAULT 'Enrolled',
    grade_mark FLOAT DEFAULT NULL,
    grade_letter VARCHAR(2) DEFAULT NULL,
    FOREIGN KEY (student_id) REFERENCES student(student_id) ON DELETE CASCADE,
    FOREIGN KEY (section_id) REFERENCES section(section_id) ON DELETE CASCADE
);

-- Sample Seed Data
INSERT INTO administrator (first_name, middle_name, last_name, email, password)
VALUES ('Admin', 'A', 'User', 'admin@zewailcity.edu.eg', 'admin123');

INSERT INTO registrar (first_name, middle_name, last_name, email, password)
VALUES ('Reg', 'R', 'User', 'registrar@zewailcity.edu.eg', 'reg123');

INSERT INTO instructor (first_name, middle_name, last_name, email, password, department)
VALUES ('Mohamed', 'Sami', 'Rakha', 'dr.rakha@zewailcity.edu.eg', 'inst123', 'CSAI');

INSERT INTO student (first_name, middle_name, last_name, email, password, earned_credit_hours)
VALUES ('Mazen', 'M', 'Mohamed', 'student@zewailcity.edu.eg', 'stud123', 3);

INSERT INTO course (admin_id, course_name, credit_hours) VALUES
(1, 'CSAI 101 - Intro to Programming', 3),
(1, 'CSAI 203 - Intro to Software Engineering', 3),
(1, 'CSAI 205 - Data Structures', 3);

-- CSAI 203 and CSAI 205 require CSAI 101
INSERT INTO prerequisite (course_id, prerequisite_course_id) VALUES (2, 1), (3, 1);

INSERT INTO section (course_id, instructor_id, registrar_id, semester, capacity, room, day_of_week, start_time, end_time) VALUES
(1, 1, 1, 'Spring 2026', 30, 'G-101', 'Sunday', '09:00', '10:30'),
(2, 1, 1, 'Fall 2026', 25, 'G-204', 'Monday', '10:00', '11:30'),
(3, 1, 1, 'Fall 2026', 25, 'G-205', 'Monday', '10:30', '12:00');

-- Mazen already passed CSAI 101 (so prerequisite check succeeds)
INSERT INTO enrollment (student_id, section_id, status, grade_mark, grade_letter)
VALUES (1, 1, 'Passed', 92.0, 'A');
