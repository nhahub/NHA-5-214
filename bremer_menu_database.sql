-- Active: 1789809267086@@127.0.0.1@3306@bremer_ai
-- Bremer restaurant menu database seed
-- Source: menu images supplied in this conversation.
-- Prices are in EGP (L.E.). No DROP statements are used.
USE bremer_ai;

CREATE TABLE IF NOT EXISTS menu_categories (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL UNIQUE,
  image_path VARCHAR(255) NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS menu_items (
  id INT AUTO_INCREMENT PRIMARY KEY,
  category_id INT NOT NULL,
  name VARCHAR(150) NOT NULL,
  description TEXT NULL,
  is_available BOOLEAN NOT NULL DEFAULT TRUE,
  UNIQUE KEY uq_menu_item_category_name (category_id, name),
  CONSTRAINT fk_menu_items_category FOREIGN KEY (category_id) REFERENCES menu_categories(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS menu_item_prices (
  id INT AUTO_INCREMENT PRIMARY KEY,
  item_id INT NOT NULL,
  variant VARCHAR(80) NOT NULL DEFAULT 'Standard',
  price DECIMAL(10,2) NOT NULL,
  UNIQUE KEY uq_item_variant (item_id, variant),
  CONSTRAINT fk_prices_item FOREIGN KEY (item_id) REFERENCES menu_items(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS menu_item_addons (
  id INT AUTO_INCREMENT PRIMARY KEY,
  item_id INT NOT NULL,
  name VARCHAR(100) NOT NULL,
  extra_price DECIMAL(10,2) NOT NULL DEFAULT 0,
  UNIQUE KEY uq_item_addon (item_id, name),
  CONSTRAINT fk_addons_item FOREIGN KEY (item_id) REFERENCES menu_items(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO menu_categories (name, image_path) VALUES
  ('Asian Dishes', NULL),
  ('Buns', NULL),
  ('Desserts', NULL),
  ('Iced Coffee', NULL),
  ('Hot Coffee', NULL),
  ('Cold Drinks', NULL),
  ('Main Dishes', NULL),
  ('Appetizers', NULL),
  ('Oriental Meals', NULL),
  ('Pasta', NULL),
  ('Pizza', NULL),
  ('Rice Dishes', NULL),
  ('Salads', NULL),
  ('Sandwiches', NULL),
  ('Shakes', NULL),
  ('Soft Ice Cream', NULL),
  ('Side Dishes', NULL)
ON DUPLICATE KEY UPDATE image_path = VALUES(image_path);

-- Insert menu items. Descriptions are left NULL where the menu text was not needed for pricing.
INSERT INTO menu_items (category_id, name) SELECT id, 'Sweet & Sour Chicken' FROM menu_categories WHERE name = 'Asian Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Chicken Tikka Masala' FROM menu_categories WHERE name = 'Asian Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Kung Pao Chicken' FROM menu_categories WHERE name = 'Asian Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Hong Kong Beef' FROM menu_categories WHERE name = 'Asian Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Shrimps Masala' FROM menu_categories WHERE name = 'Asian Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Butter Chicken' FROM menu_categories WHERE name = 'Asian Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'OG Burger' FROM menu_categories WHERE name = 'Buns' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Truffle Mushroom Burger' FROM menu_categories WHERE name = 'Buns' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Buff Chicken' FROM menu_categories WHERE name = 'Buns' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Little Nashville' FROM menu_categories WHERE name = 'Buns' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Chocolate Souffle' FROM menu_categories WHERE name = 'Desserts' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Molten Sticks' FROM menu_categories WHERE name = 'Desserts' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Cookie Dough' FROM menu_categories WHERE name = 'Desserts' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Chocolate Cheesecake' FROM menu_categories WHERE name = 'Desserts' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Bueno Cake' FROM menu_categories WHERE name = 'Desserts' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Saltin'' Up' FROM menu_categories WHERE name = 'Desserts' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Tres Leches' FROM menu_categories WHERE name = 'Desserts' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Iced Spanish Latte' FROM menu_categories WHERE name = 'Iced Coffee' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Iced Mocha' FROM menu_categories WHERE name = 'Iced Coffee' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Iced White Mocha' FROM menu_categories WHERE name = 'Iced Coffee' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Espresso' FROM menu_categories WHERE name = 'Hot Coffee' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Cappuccino' FROM menu_categories WHERE name = 'Hot Coffee' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Latte' FROM menu_categories WHERE name = 'Hot Coffee' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Macchiato' FROM menu_categories WHERE name = 'Hot Coffee' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Cortado' FROM menu_categories WHERE name = 'Hot Coffee' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Flat White' FROM menu_categories WHERE name = 'Hot Coffee' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Mocha' FROM menu_categories WHERE name = 'Hot Coffee' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'White Mocha' FROM menu_categories WHERE name = 'Hot Coffee' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Spanish Latte' FROM menu_categories WHERE name = 'Hot Coffee' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'OG Mojito' FROM menu_categories WHERE name = 'Cold Drinks' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Piña Colada Soda' FROM menu_categories WHERE name = 'Cold Drinks' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Piña Colada Slush' FROM menu_categories WHERE name = 'Cold Drinks' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Passion Fruit Mojito' FROM menu_categories WHERE name = 'Cold Drinks' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Cajun Chicken' FROM menu_categories WHERE name = 'Main Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Buffalo Crunchy' FROM menu_categories WHERE name = 'Main Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Chicken à la Crème' FROM menu_categories WHERE name = 'Main Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Steak' FROM menu_categories WHERE name = 'Main Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Buffalo Wings' FROM menu_categories WHERE name = 'Appetizers' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Burger Rolls' FROM menu_categories WHERE name = 'Appetizers' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'BR Fries' FROM menu_categories WHERE name = 'Appetizers' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Texas Fries' FROM menu_categories WHERE name = 'Appetizers' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Chicken Quesadillas' FROM menu_categories WHERE name = 'Appetizers' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Cheesy Nachos' FROM menu_categories WHERE name = 'Appetizers' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Corn Ribs' FROM menu_categories WHERE name = 'Appetizers' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Tandoori & Shish Meal' FROM menu_categories WHERE name = 'Oriental Meals' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Shish Tawook & Kebab Meal' FROM menu_categories WHERE name = 'Oriental Meals' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Mix Grill (Breasts - Shish)' FROM menu_categories WHERE name = 'Oriental Meals' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Kebab & Kofta' FROM menu_categories WHERE name = 'Oriental Meals' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Tandoori Chicken' FROM menu_categories WHERE name = 'Oriental Meals' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Chicken Breasts' FROM menu_categories WHERE name = 'Oriental Meals' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Grilled Kofta' FROM menu_categories WHERE name = 'Oriental Meals' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Tandoori Mix Grill' FROM menu_categories WHERE name = 'Oriental Meals' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'White Nashville' FROM menu_categories WHERE name = 'Pasta' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Creamy Shrimp' FROM menu_categories WHERE name = 'Pasta' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Buffalo Chicken' FROM menu_categories WHERE name = 'Pasta' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Chicken Pomodoro' FROM menu_categories WHERE name = 'Pasta' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Creamy Tandoori' FROM menu_categories WHERE name = 'Pasta' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Chicken Alfredo' FROM menu_categories WHERE name = 'Pasta' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Creamy Shish' FROM menu_categories WHERE name = 'Pasta' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Tandoori Chicken Ranch' FROM menu_categories WHERE name = 'Pizza' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Cheese Lovers' FROM menu_categories WHERE name = 'Pizza' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Quattro Formaggi' FROM menu_categories WHERE name = 'Pizza' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Cheesy Pepperoni' FROM menu_categories WHERE name = 'Pizza' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Vegetarian Pizza' FROM menu_categories WHERE name = 'Pizza' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'BR Pizza' FROM menu_categories WHERE name = 'Pizza' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Special Quattro' FROM menu_categories WHERE name = 'Pizza' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Cheesy Supreme' FROM menu_categories WHERE name = 'Pizza' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Chicken Pizza' FROM menu_categories WHERE name = 'Pizza' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Tuna Pizza' FROM menu_categories WHERE name = 'Pizza' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Super Supreme' FROM menu_categories WHERE name = 'Pizza' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Chicken BBQ' FROM menu_categories WHERE name = 'Pizza' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Tandoori Chicken' FROM menu_categories WHERE name = 'Rice Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Grilled Kofta' FROM menu_categories WHERE name = 'Rice Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Beef Stroganoff' FROM menu_categories WHERE name = 'Rice Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Shish Tawook' FROM menu_categories WHERE name = 'Rice Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Mexican Chicken' FROM menu_categories WHERE name = 'Salads' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Thai Beef' FROM menu_categories WHERE name = 'Salads' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Ranch BBQ Chicken' FROM menu_categories WHERE name = 'Salads' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Fattoush Salad' FROM menu_categories WHERE name = 'Salads' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Chicken Caesar' FROM menu_categories WHERE name = 'Salads' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Sweet Chili Crunchy' FROM menu_categories WHERE name = 'Sandwiches' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Cordon Bleu' FROM menu_categories WHERE name = 'Sandwiches' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Crispy Smoky' FROM menu_categories WHERE name = 'Sandwiches' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Shish Tawook' FROM menu_categories WHERE name = 'Sandwiches' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Buffalo Crunchy' FROM menu_categories WHERE name = 'Sandwiches' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Grilled Chicken' FROM menu_categories WHERE name = 'Sandwiches' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Tandoori Chicken' FROM menu_categories WHERE name = 'Sandwiches' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Grilled Kofta' FROM menu_categories WHERE name = 'Sandwiches' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Philly Cheese Steak' FROM menu_categories WHERE name = 'Sandwiches' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Bueno Shake' FROM menu_categories WHERE name = 'Shakes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Salted Caramel' FROM menu_categories WHERE name = 'Shakes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Lotus Shake' FROM menu_categories WHERE name = 'Shakes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Strawberry' FROM menu_categories WHERE name = 'Shakes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Soft Ice Cream' FROM menu_categories WHERE name = 'Soft Ice Cream' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Wings Combo' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'French Fries' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Regular Combo' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Texas Combo' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'BR Combo' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Sweet Corn' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Small Rice' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Kashmiri Rice' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Pasta' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Creamy Pasta' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Noodles' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Mashed Potatoes' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Coleslaw' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Green Salad' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Sauce' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Soft Drinks' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_items (category_id, name) SELECT id, 'Small Water' FROM menu_categories WHERE name = 'Side Dishes' ON DUPLICATE KEY UPDATE name = VALUES(name);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 295.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Asian Dishes' AND mi.name='Sweet & Sour Chicken' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 315.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Asian Dishes' AND mi.name='Chicken Tikka Masala' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 275.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Asian Dishes' AND mi.name='Kung Pao Chicken' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 420.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Asian Dishes' AND mi.name='Hong Kong Beef' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 500.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Asian Dishes' AND mi.name='Shrimps Masala' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 315.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Asian Dishes' AND mi.name='Butter Chicken' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 295.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Buns' AND mi.name='OG Burger' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 315.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Buns' AND mi.name='Truffle Mushroom Burger' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 205.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Buns' AND mi.name='Buff Chicken' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 185.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Buns' AND mi.name='Little Nashville' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 170.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Desserts' AND mi.name='Chocolate Souffle' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 195.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Desserts' AND mi.name='Molten Sticks' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 170.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Desserts' AND mi.name='Cookie Dough' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 155.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Desserts' AND mi.name='Chocolate Cheesecake' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 250.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Desserts' AND mi.name='Bueno Cake' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 265.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Desserts' AND mi.name='Saltin'' Up' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 190.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Desserts' AND mi.name='Tres Leches' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 110.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Iced Coffee' AND mi.name='Iced Spanish Latte' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 120.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Iced Coffee' AND mi.name='Iced Mocha' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 120.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Iced Coffee' AND mi.name='Iced White Mocha' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Single', 50.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Hot Coffee' AND mi.name='Espresso' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Double', 70.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Hot Coffee' AND mi.name='Espresso' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 100.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Hot Coffee' AND mi.name='Cappuccino' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 100.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Hot Coffee' AND mi.name='Latte' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 80.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Hot Coffee' AND mi.name='Macchiato' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 85.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Hot Coffee' AND mi.name='Cortado' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 85.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Hot Coffee' AND mi.name='Flat White' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 120.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Hot Coffee' AND mi.name='Mocha' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 120.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Hot Coffee' AND mi.name='White Mocha' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 110.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Hot Coffee' AND mi.name='Spanish Latte' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 95.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Cold Drinks' AND mi.name='OG Mojito' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 100.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Cold Drinks' AND mi.name='Piña Colada Soda' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 110.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Cold Drinks' AND mi.name='Piña Colada Slush' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 105.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Cold Drinks' AND mi.name='Passion Fruit Mojito' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 335.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Main Dishes' AND mi.name='Cajun Chicken' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 335.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Main Dishes' AND mi.name='Buffalo Crunchy' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 335.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Main Dishes' AND mi.name='Chicken à la Crème' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 650.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Main Dishes' AND mi.name='Steak' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 160.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Appetizers' AND mi.name='Buffalo Wings' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, '4 PCS', 215.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Appetizers' AND mi.name='Burger Rolls' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, '6 PCS', 285.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Appetizers' AND mi.name='Burger Rolls' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 150.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Appetizers' AND mi.name='BR Fries' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 140.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Appetizers' AND mi.name='Texas Fries' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 190.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Appetizers' AND mi.name='Chicken Quesadillas' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 160.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Appetizers' AND mi.name='Cheesy Nachos' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 140.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Appetizers' AND mi.name='Corn Ribs' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 320.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Oriental Meals' AND mi.name='Tandoori & Shish Meal' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 420.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Oriental Meals' AND mi.name='Shish Tawook & Kebab Meal' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 425.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Oriental Meals' AND mi.name='Mix Grill (Breasts - Shish)' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 475.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Oriental Meals' AND mi.name='Kebab & Kofta' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 320.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Oriental Meals' AND mi.name='Tandoori Chicken' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 315.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Oriental Meals' AND mi.name='Chicken Breasts' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 415.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Oriental Meals' AND mi.name='Grilled Kofta' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 510.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Oriental Meals' AND mi.name='Tandoori Mix Grill' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 315.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pasta' AND mi.name='White Nashville' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 520.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pasta' AND mi.name='Creamy Shrimp' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 280.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pasta' AND mi.name='Buffalo Chicken' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 240.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pasta' AND mi.name='Chicken Pomodoro' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 305.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pasta' AND mi.name='Creamy Tandoori' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 250.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pasta' AND mi.name='Chicken Alfredo' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 310.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pasta' AND mi.name='Creamy Shish' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Medium', 275.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Tandoori Chicken Ranch' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 325.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Tandoori Chicken Ranch' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Medium', 220.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Cheese Lovers' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 260.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Cheese Lovers' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Medium', 240.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Quattro Formaggi' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 275.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Quattro Formaggi' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Medium', 260.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Cheesy Pepperoni' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 295.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Cheesy Pepperoni' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Medium', 200.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Vegetarian Pizza' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 230.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Vegetarian Pizza' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Medium', 280.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='BR Pizza' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 325.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='BR Pizza' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Medium', 265.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Special Quattro' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 295.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Special Quattro' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Medium', 270.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Cheesy Supreme' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 320.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Cheesy Supreme' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Medium', 255.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Chicken Pizza' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 300.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Chicken Pizza' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Medium', 225.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Tuna Pizza' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 260.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Tuna Pizza' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Medium', 260.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Super Supreme' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 310.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Super Supreme' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Medium', 265.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Chicken BBQ' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 305.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Pizza' AND mi.name='Chicken BBQ' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 260.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Rice Dishes' AND mi.name='Tandoori Chicken' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 290.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Rice Dishes' AND mi.name='Grilled Kofta' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 440.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Rice Dishes' AND mi.name='Beef Stroganoff' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 245.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Rice Dishes' AND mi.name='Shish Tawook' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 205.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Salads' AND mi.name='Mexican Chicken' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 220.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Salads' AND mi.name='Thai Beef' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 195.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Salads' AND mi.name='Ranch BBQ Chicken' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 155.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Salads' AND mi.name='Fattoush Salad' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 200.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Salads' AND mi.name='Chicken Caesar' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 180.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Sweet Chili Crunchy' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Baguette', 220.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Sweet Chili Crunchy' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 180.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Cordon Bleu' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Baguette', 215.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Cordon Bleu' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 205.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Crispy Smoky' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Baguette', 250.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Crispy Smoky' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 175.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Shish Tawook' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Baguette', 210.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Shish Tawook' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 205.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Buffalo Crunchy' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Baguette', 250.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Buffalo Crunchy' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 180.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Grilled Chicken' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Baguette', 215.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Grilled Chicken' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 190.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Tandoori Chicken' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Baguette', 230.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Tandoori Chicken' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 185.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Grilled Kofta' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Baguette', 225.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Grilled Kofta' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Large', 340.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Sandwiches' AND mi.name='Philly Cheese Steak' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 175.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Shakes' AND mi.name='Bueno Shake' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 130.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Shakes' AND mi.name='Salted Caramel' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 170.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Shakes' AND mi.name='Lotus Shake' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 120.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Shakes' AND mi.name='Strawberry' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Original', 55.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Soft Ice Cream' AND mi.name='Soft Ice Cream' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 184.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Wings Combo' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 50.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='French Fries' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 74.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Regular Combo' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 164.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Texas Combo' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 174.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='BR Combo' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 65.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Sweet Corn' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 55.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Small Rice' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 70.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Kashmiri Rice' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 80.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Pasta' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 90.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Creamy Pasta' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 80.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Noodles' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 55.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Mashed Potatoes' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 60.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Coleslaw' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 55.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Green Salad' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 20.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Sauce' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 39.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Soft Drinks' ON DUPLICATE KEY UPDATE price=VALUES(price);
INSERT INTO menu_item_prices (item_id, variant, price) SELECT mi.id, 'Standard', 22.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Side Dishes' AND mi.name='Small Water' ON DUPLICATE KEY UPDATE price=VALUES(price);

-- Soft-ice-cream optional toppings: extra prices shown in the menu.
INSERT INTO menu_item_addons (item_id, name, extra_price) SELECT mi.id, 'Bueno', 40.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Soft Ice Cream' AND mi.name='Soft Ice Cream' ON DUPLICATE KEY UPDATE extra_price=VALUES(extra_price);
INSERT INTO menu_item_addons (item_id, name, extra_price) SELECT mi.id, 'Lotus', 35.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Soft Ice Cream' AND mi.name='Soft Ice Cream' ON DUPLICATE KEY UPDATE extra_price=VALUES(extra_price);
INSERT INTO menu_item_addons (item_id, name, extra_price) SELECT mi.id, 'Salted Caramel', 30.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Soft Ice Cream' AND mi.name='Soft Ice Cream' ON DUPLICATE KEY UPDATE extra_price=VALUES(extra_price);
INSERT INTO menu_item_addons (item_id, name, extra_price) SELECT mi.id, 'Strawberry', 35.00 FROM menu_items mi JOIN menu_categories mc ON mc.id=mi.category_id WHERE mc.name='Soft Ice Cream' AND mi.name='Soft Ice Cream' ON DUPLICATE KEY UPDATE extra_price=VALUES(extra_price);

-- Notes:
-- The Triple / The Couple sandwich build-your-own offers have no separate price printed; they are not assigned an invented price.
-- Pizza prices are stored as Medium and Large variants; sandwich prices as Large and Baguette.
-- Espresso is stored as Single and Double; Burger Rolls as 4 PCS and 6 PCS.
-- Menu lists sauce choices but no separate prices beyond the printed Sauce 20 L.E.
