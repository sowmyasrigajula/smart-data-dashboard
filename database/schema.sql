-- Database schema for Smart Data Dashboard

DROP TABLE IF EXISTS movie_likes;
DROP TABLE IF EXISTS budget_entries;
DROP TABLE IF EXISTS analytics;
DROP TABLE IF EXISTS comments;
DROP TABLE IF EXISTS posts;
DROP TABLE IF EXISTS social_accounts;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE social_accounts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    platform VARCHAR(50) NOT NULL,
    handle VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE posts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    platform VARCHAR(50) NOT NULL,
    scheduled_at DATETIME NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE comments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    post_id INT NULL,
    username VARCHAR(100) NOT NULL,
    comment_text TEXT NOT NULL,
    platform VARCHAR(50) NOT NULL,
    parent_comment_id INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE SET NULL
);

CREATE TABLE analytics (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    post_id INT NULL,
    platform VARCHAR(50) NOT NULL,
    date DATE NOT NULL,
    followers INT DEFAULT 0,
    likes INT DEFAULT 0,
    comments INT DEFAULT 0,
    shares INT DEFAULT 0,
    engagement_rate DECIMAL(6,3) DEFAULT 0.000,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE SET NULL
);

CREATE TABLE activity_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    action VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE crypto_interest (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    coin_id VARCHAR(100) NOT NULL,
    vote TINYINT(1) NOT NULL COMMENT '1=interested 0=not_interested',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_coin (user_id, coin_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE goals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    metric VARCHAR(50) NOT NULL,
    target INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE budget_entries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    type ENUM('income','expense') NOT NULL DEFAULT 'expense',
    category VARCHAR(100) NOT NULL DEFAULT 'Other',
    amount DECIMAL(12,2) NOT NULL,
    note TEXT,
    entry_date DATE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE movie_likes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    movie_id INT NOT NULL,
    movie_title VARCHAR(255) DEFAULT '',
    movie_poster TEXT DEFAULT '',
    lang_code VARCHAR(10) DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_movie (user_id, movie_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Sample data

-- NOTE: The demo user password is 'password123'
INSERT INTO users (name, email, password_hash)
VALUES
('Demo User', 'demo@dashboard.com', 'scrypt:32768:8:1$nAXurvOy3w7Ixw3O$52a5e0b5bab952c9c9e2590a6176df21e3de68b97251cbd92c3a8b943a4b857b464014b92b6ec5e5e3a9abd88cbd6fc7ce4ff6909ed3a72f3bb231bf126b180f');

-- Link at least one social account
INSERT INTO social_accounts (user_id, platform, handle)
VALUES
(1, 'News', '@demo_news'),
(1, 'Blog', '@demo_blog'),
(1, 'Video', '@demo_video');

-- Sample posts
INSERT INTO posts (user_id, title, content, platform, scheduled_at)
VALUES
(1, 'Summer Campaign Launch', 'Launching our new summer collection!', 'News', NULL),
(1, 'Giveaway Alert', 'Enter our latest giveaway now.', 'Blog', NULL),
(1, 'New Blog Post', 'Check out our latest blog post on engagement tips.', 'Video', NULL);

-- Sample analytics data (per day per platform)
INSERT INTO analytics (user_id, post_id, platform, date, followers, likes, comments, shares, engagement_rate)
VALUES
(1, 1, 'News',  '2025-01-01', 1000, 150, 20, 10, 0.180),
(1, 1, 'News',  '2025-01-02', 1100, 170, 25, 15, 0.190),
(1, 2, 'Blog',  '2025-01-01', 800,  90,  15, 30, 0.170),
(1, 2, 'Blog',  '2025-01-02', 850,  95,  18, 35, 0.180),
(1, 3, 'Video', '2025-01-01', 600,  70,  10, 5,  0.150),
(1, 3, 'Video', '2025-01-02', 650,  80,  12, 8,  0.160);

