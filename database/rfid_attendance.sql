-- 1. Database create karein
CREATE DATABASE IF NOT EXISTS rfid_attendance 
DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;

USE rfid_attendance;

-- 2. Table: attendance_logs
CREATE TABLE attendance_logs (
  id INT(11) NOT NULL AUTO_INCREMENT,
  card_uid VARCHAR(50) NOT NULL,
  student_name VARCHAR(100) NOT NULL,
  roll_no VARCHAR(50) NOT NULL,
  scan_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP(),
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- 3. Table: students
CREATE TABLE students (
  id INT(11) NOT NULL AUTO_INCREMENT,
  card_uid VARCHAR(50) NOT NULL,
  student_name VARCHAR(100) NOT NULL,
  roll_no VARCHAR(50) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY card_uid (card_uid)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- 4. Table: users
CREATE TABLE users (
  id INT(11) NOT NULL AUTO_INCREMENT,
  full_name VARCHAR(100) NOT NULL,
  email VARCHAR(100) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(50) DEFAULT 'Admin',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP(),
  PRIMARY KEY (id),
  UNIQUE KEY email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
