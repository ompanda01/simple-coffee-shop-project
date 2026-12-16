CREATE TABLE menu_item (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    name         VARCHAR(100)                       NOT NULL,
    category     ENUM('coffee' , 'cold_brew' , 'chai' , 'bakery' , 'sandwich')    NOT NULL,
    price        DECIMAL(5, 2)                      NOT NULL,
    size         ENUM('small' , 'medium' , 'large' , 'extra_large') NOT NULL,
    is_vegan     BOOLEAN    DEFAULT TRUE               NOT NULL,
    caffeine_mg  INT        DEFAULT 0                 NOT NULL,
    created      TIMESTAMP  DEFAULT CURRENT_TIMESTAMP  NOT NULL
);

-- Starter menu, so the table isn't empty after every fresh start.
INSERT INTO menu_item (name, category, price, size, is_vegan, caffeine_mg) VALUES
    ('Espresso',          'coffee',    140.00, 'small',  TRUE,  130),
    ('Cappuccino',        'coffee',    190.00, 'medium', FALSE,  75),
    ('Jaggery Cold Brew', 'cold_brew', 210.00, 'large',  TRUE,  200),
    ('Masala Chai',       'chai',       80.00, 'small',  FALSE,  50),
    ('Butter Croissant',  'bakery',    120.00, 'medium', FALSE,   0),
    ('Paneer Sandwich',   'sandwich', 180.00, 'medium', FALSE,   0);
    