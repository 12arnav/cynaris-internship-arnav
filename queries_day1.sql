-- : Display customer, product, and sale amount
SELECT customer_name, product, amount
FROM sales;
-- Query 2
SELECT *
FROM sales
WHERE amount > 500;
-- Query 3
SELECT *
FROM sales
WHERE amount > 500
AND category = 'Electronics';
-- Query 4
SELECT *
FROM sales
WHERE city = 'Bangalore'
OR city = 'Mumbai';
-- Query 6
SELECT *
FROM sales
WHERE NOT category = 'Electronics';
-- Query 7
SELECT *
FROM sales
WHERE customer_name LIKE 'A%';
-- Query 8
SELECT *
FROM sales
WHERE city IN ('Bangalore', 'Mumbai', 'Delhi');
-- Query 9
SELECT *
FROM sales
WHERE amount BETWEEN 500 AND 1000;
-- Query 10
SELECT *
FROM sales
WHERE city IS NULL;