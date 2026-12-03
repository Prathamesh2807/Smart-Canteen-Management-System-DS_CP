-- ============================================================================
-- Smart Canteen Management System (DS Course Project)
-- MySQL 8.0 Database Schema & Seed Data
--
-- Usage (PowerShell):
--   & "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p < backend/database/schema.sql
-- ============================================================================

CREATE DATABASE IF NOT EXISTS smart_canteen
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE smart_canteen;

-- ----------------------------------------------------------------------------
-- 1. Users Table (Students, Faculty/VIP, Canteen Admin/Staff)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
  user_id INT NOT NULL AUTO_INCREMENT,
  name VARCHAR(100) NOT NULL,
  email VARCHAR(150) NOT NULL,
  password VARCHAR(255) NOT NULL,
  role VARCHAR(20) NOT NULL DEFAULT 'student',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id),
  UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 2. Menu Table (Synced with MenuLinkedList)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS menu (
  food_id INT NOT NULL AUTO_INCREMENT,
  food_name VARCHAR(150) NOT NULL,
  category VARCHAR(80) NOT NULL DEFAULT 'General',
  price DECIMAL(10, 2) NOT NULL,
  available TINYINT(1) NOT NULL DEFAULT 1,
  prep_time_mins INT NULL DEFAULT NULL,
  is_veg TINYINT(1) NOT NULL DEFAULT 1,
  image_url VARCHAR(500) NULL DEFAULT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (food_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 3. Orders Table (Synced with OrderQueue & PriorityOrderQueue)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS orders (
  order_id INT NOT NULL AUTO_INCREMENT,
  user_id INT NOT NULL,
  order_type VARCHAR(100) NOT NULL DEFAULT 'Meal',
  priority INT NOT NULL DEFAULT 0,
  status VARCHAR(30) NOT NULL DEFAULT 'pending',
  payment_method VARCHAR(50) NOT NULL DEFAULT 'Cash',
  payment_status VARCHAR(50) NOT NULL DEFAULT 'Pending',
  total_price DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  status_updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (order_id),
  KEY idx_orders_user_id (user_id),
  KEY idx_orders_status_priority (status, priority),
  CONSTRAINT fk_orders_user
    FOREIGN KEY (user_id) REFERENCES users (user_id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 4. Order Items Table (Line Items per Order)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS order_items (
  item_id INT NOT NULL AUTO_INCREMENT,
  order_id INT NOT NULL,
  item_name VARCHAR(150) NOT NULL,
  quantity INT NOT NULL DEFAULT 1,
  price DECIMAL(10, 2) NOT NULL,
  PRIMARY KEY (item_id),
  KEY idx_order_items_order_id (order_id),
  CONSTRAINT fk_order_items_order
    FOREIGN KEY (order_id) REFERENCES orders (order_id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 5. Food Popularity Table (Synced with FoodHashTable)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS food_popularity (
  food_name VARCHAR(150) NOT NULL,
  order_count INT NOT NULL DEFAULT 0,
  PRIMARY KEY (food_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 6. Campus Edge Walking Times (Separate from Dijkstra Graph Weights)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS campus_walk_times (
  edge_key VARCHAR(30) NOT NULL,
  from_node VARCHAR(20) NOT NULL,
  to_node VARCHAR(20) NOT NULL,
  graph_weight INT NOT NULL,
  walk_time_mins INT NULL DEFAULT NULL,
  PRIMARY KEY (edge_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 7. Canteen Settings (e.g., Smart Departure Safety Buffer)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS canteen_settings (
  setting_key VARCHAR(60) NOT NULL,
  setting_value VARCHAR(100) NOT NULL,
  PRIMARY KEY (setting_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================================
-- Seed Data (Idempotent: safe to re-run without overwriting existing data)
-- ============================================================================

-- Demo Accounts (Matches frontend/index.html & README.md)
-- Note: user_id 1 (Student) and 3 (Faculty) are also used by backend/main.cpp
INSERT IGNORE INTO users (user_id, name, email, password, role) VALUES
  (1, 'Prathamesh', 'prathamesh@vit.edu', 'pass123', 'student'),
  (2, 'Canteen Admin', 'admin@canteen.com', 'admin123', 'admin'),
  (3, 'Prof. Kulkarni', 'faculty@vit.edu', 'faculty123', 'faculty');

-- Sample Menu Catalog across UI categories (with initial provisional prep times)
INSERT IGNORE INTO menu (food_id, food_name, category, price, available, prep_time_mins, is_veg, image_url) VALUES
  (1, 'Vada Pav', 'Maharashtrian Snacks', 20.00, 1, 3, 1, 'images/food/vada_pav.jpg'),
  (2, 'Samosa Plate', 'Maharashtrian Snacks', 30.00, 1, 3, 1, 'images/food/samosa.jpg'),
  (3, 'Misal Pav', 'Breakfast', 55.00, 1, 6, 1, 'images/food/misal_pav.jpg'),
  (4, 'Poha', 'Breakfast', 25.00, 1, 4, 1, 'images/food/poha.jpg'),
  (5, 'Masala Dosa', 'South Indian', 60.00, 1, 8, 1, 'images/food/masala_dosa.jpg'),
  (6, 'Idli Sambar', 'South Indian', 40.00, 1, 4, 1, 'images/food/idli_sambar.jpg'),
  (7, 'Veg Cheese Sandwich', 'Sandwiches & Burgers', 50.00, 1, 6, 1, 'images/food/sandwich.jpg'),
  (8, 'Schezwan Fried Rice', 'Chinese', 85.00, 1, 10, 1, 'images/food/fried_rice.jpg'),
  (9, 'Veg Mini Thali', 'Meals & Thalis', 100.00, 1, 9, 1, 'images/food/veg_thali.jpg'),
  (10, 'Paneer Tikka Roll', 'Rolls & Frankie', 75.00, 1, 8, 1, 'images/food/frankie_roll.jpg'),
  (11, 'Cold Coffee', 'Beverages', 45.00, 1, 3, 1, 'images/food/cold_coffee_shakes.jpg'),
  (12, 'Masala Chai', 'Beverages', 15.00, 1, 3, 1, 'images/food/chai_coffee.jpg');

-- Confirmed 10 campus edges (walking times start NULL until configured by Admin)
INSERT IGNORE INTO campus_walk_times (edge_key, from_node, to_node, graph_weight, walk_time_mins) VALUES
  ('B1-SA', 'B1', 'SA', 2, NULL),
  ('SA-B3', 'SA', 'B3', 3, NULL),
  ('B1-BC', 'B1', 'BC', 3, NULL),
  ('BC-B3', 'BC', 'B3', 4, NULL),
  ('B3-B4', 'B3', 'B4', 1, NULL),
  ('B4-CANTEEN', 'B4', 'CANTEEN', 3, NULL),
  ('BC-KC', 'BC', 'KC', 3, NULL),
  ('KC-CANTEEN', 'KC', 'CANTEEN', 6, NULL),
  ('KC-B2', 'KC', 'B2', 1, NULL),
  ('B2-CANTEEN', 'B2', 'CANTEEN', 5, NULL);

INSERT IGNORE INTO canteen_settings (setting_key, setting_value) VALUES
  ('safety_buffer_mins', '2');

-- Initial Popularity Counts for FoodHashTable Analytics
INSERT IGNORE INTO food_popularity (food_name, order_count) VALUES
  ('Vada Pav', 18),
  ('Masala Dosa', 14),
  ('Misal Pav', 12),
  ('Cold Coffee', 11),
  ('Paneer Tikka Roll', 8),
  ('Masala Chai', 15);

-- Sample Orders for immediate Queue & Order History preview
INSERT IGNORE INTO orders (order_id, user_id, order_type, priority, status, payment_method, payment_status, total_price) VALUES
  (1, 1, 'Vada Pav x2, Masala ', 0, 'completed', 'Online / UPI', 'Paid', 55.00),
  (2, 1, 'Misal Pav x1', 0, 'pending', 'Cash', 'Pending', 55.00),
  (3, 3, 'Masala Dosa x1, Cold', 3, 'pending', 'Online / UPI', 'Pending', 105.00);

INSERT IGNORE INTO order_items (item_id, order_id, item_name, quantity, price) VALUES
  (1, 1, 'Vada Pav', 2, 20.00),
  (2, 1, 'Masala Chai', 1, 15.00),
  (3, 2, 'Misal Pav', 1, 55.00),
  (4, 3, 'Masala Dosa', 1, 60.00),
  (5, 3, 'Cold Coffee', 1, 45.00);
