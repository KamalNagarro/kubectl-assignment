CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    price NUMERIC(10, 2) NOT NULL,
    stock INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO products (name, description, price, stock) VALUES
('Kubernetes in Action', 'Comprehensive guide to Kubernetes development and deployment.', 49.99, 100),
('Designing Data-Intensive Applications', 'The bible of system design and data architectures.', 55.00, 85),
('Clean Code', 'A handbook of agile software craftsmanship.', 39.95, 120),
('Phoenix Project', 'A novel about IT, DevOps, and helping your business win.', 24.99, 200),
('Site Reliability Engineering', 'How Google runs production systems.', 34.50, 150),
('Refactoring', 'Improving the design of existing code.', 45.00, 75),
('Pragmatic Programmer', 'Your journey to mastery.', 42.50, 95),
('Domain-Driven Design', 'Tackling complexity in the heart of software.', 59.99, 60);
