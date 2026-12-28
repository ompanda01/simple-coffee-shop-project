CREATE TABLE menu_item (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    name         VARCHAR(100)                       NOT NULL,
    category     ENUM('coffee' , 'cold_brew' , 'chai' , 'bakery' , 'sandwich' , 'french fries' ,
    'spicy wings' , 'crispy mushroom' , 'seafood mix' ,
    'milk tea' , 'leamon tea' , 'jasmine tea' , 'tea' , 'snacks')NOT NULL,
    price        DECIMAL(5, 2)                      NOT NULL,
    size         ENUM('small' , 'medium' , 'large' , 'extra_large') NOT NULL,
    is_vegan     BOOLEAN    DEFAULT TRUE               NOT NULL,
    caffeine_mg  INT        DEFAULT 0                 NOT NULL,
    in_stock     BOOLEAN    DEFAULT TRUE              NOT NULL,
    created      TIMESTAMP  DEFAULT CURRENT_TIMESTAMP  NOT NULL
);

-- cart
CREATE TABLE orders (
    id     INT    AUTO_INCREMENT  PRIMARY KEY , 
    items  TEXT    NOT NULL,
    total  DECIMAL(10 , 2) NOT NULL,
    email  VARCHAR(100) NOT NULL,
    phone  VARCHAR(10) NOT NULL,
    note   VARCHAR(200) DEFAULT '' NOT NULL 
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
)AUTO_INCREMENT = 101 ; 



-- Starter menu, so the table isn't empty after every fresh start.
INSERT INTO menu_item (name, category, price, size, is_vegan, caffeine_mg) VALUES

    ('Americano',             'coffee',    150.00, 'medium',      TRUE,  120),
    ('Cafe Latte',            'coffee',    200.00, 'large',       FALSE,  80),
    ('Cafe Mocha',            'coffee',    230.00, 'large',       FALSE,  95),
    ('Classic Cold Brew',     'cold_brew', 180.00, 'medium',      TRUE,  180),
    ('Coconut Cold Brew',     'cold_brew', 240.00, 'extra_large', TRUE,  210),
    ('Ginger Chai',           'chai',       90.00, 'medium',      FALSE,  45),
    ('Milk Tea',              'tea',        90.00, 'medium',      FALSE,  40),
    ('Lemon Tea',             'tea',        70.00, 'small',       TRUE,   30),
    ('Jasmine Tea',           'tea',       100.00, 'small',       TRUE,   25),
    ('Boba Milk Tea',         'tea',       180.00, 'large',       FALSE,  45),
    ('Chocolate Muffin',      'bakery',    110.00, 'medium',      FALSE,  10),
    ('Banana Walnut Bread',   'bakery',    130.00, 'medium',      TRUE,    0),
    ('Veg Grilled Sandwich',  'sandwich',  160.00, 'medium',      TRUE,    0),
    ('Chicken Club Sandwich', 'sandwich',  240.00, 'large',       FALSE,   0),
    ('French Fries',          'snacks',    120.00, 'medium',      TRUE,    0),
    ('Peri Peri Fries',       'snacks',    140.00, 'large',       TRUE,    0),
    ('Spicy Wings',           'snacks',    220.00, 'medium',      FALSE,   0),
    ('Crispy Mushroom',       'snacks',    180.00, 'medium',      TRUE,    0),
    ('Seafood Mix',           'snacks',    320.00, 'large',       FALSE,   0),
    ('Cheese Nachos',         'snacks',    190.00, 'large',       FALSE,   0);

