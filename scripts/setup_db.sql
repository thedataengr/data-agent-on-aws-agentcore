-- data_agent sample database setup
-- Run this script to create the sample database used by the app.

CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    customer_id INT,
    status VARCHAR(50),
    amount DECIMAL(10,2),
    created_at TIMESTAMP
);

CREATE TABLE customers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(150),
    country VARCHAR(50),
    created_at TIMESTAMP
);

CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100),
    price DECIMAL(10,2),
    category VARCHAR(50),
    stock_count INT
);

CREATE TABLE order_items (
    order_item_id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price NUMERIC(10, 2) NOT NULL
);

INSERT INTO orders (customer_id, status, amount, created_at) VALUES
(1, 'completed', 150.00, NOW()),
(2, 'pending', NULL, NOW()),
(NULL, 'completed', 200.00, NOW()),
(3, 'completed', -50.00, NOW()),
(4, NULL, 300.00, NOW()),
(5, 'completed', 175.00, NOW()),
(NULL, NULL, NULL, NOW()),
(6, 'pending', 90.00, NOW()),
(7, 'completed', 110.00, NOW()),
(8, 'completed', NULL, NOW());

INSERT INTO customers (name, email, country, created_at) VALUES
('Alice Smith', 'alice@example.com', 'US', NOW()),
('Bob Jones', NULL, 'UK', NOW()),
('Carol White', 'carol@example.com', NULL, NOW()),
('Dave Brown', 'alice@example.com', 'US', NOW()),
('Eve Davis', 'eve@example.com', 'IN', NOW()),
('Frank Miller', NULL, 'AU', NOW()),
('Grace Wilson', 'grace@example.com', 'US', NOW()),
(NULL, 'noname@example.com', 'CA', NOW());

INSERT INTO products (name, price, category, stock_count) VALUES
('Laptop', 999.99, 'Electronics', 50),
('Mouse', NULL, 'Electronics', 200),
('Keyboard', 49.99, NULL, 150),
('Monitor', -199.99, 'Electronics', 30),
('Desk', 299.99, 'Furniture', NULL),
('Chair', 199.99, 'Furniture', 75),
(NULL, 29.99, 'Accessories', 500),
('Headphones', 79.99, 'Electronics', 100);

INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES
(1, 7, 1, 29.99),
(1, 8, 1, 79.99),
(1, 3, 1, 40.02),
(3, 7, 2, 29.99),
(3, 8, 1, 79.99),
(3, 3, 1, 60.03),
(4, 7, -1, 29.99),
(4, 8, -1, 20.01),
(5, 6, 1, 199.99),
(5, 7, 1, 29.99),
(5, 8, 1, 70.02),
(6, 7, 2, 29.99),
(6, 8, 1, 79.99),
(6, 3, 1, 35.03),
(8, 7, 1, 29.99),
(8, 3, 1, 60.01),
(9, 7, 2, 29.99),
(9, 3, 1, 50.02);
