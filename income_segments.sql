-- Exploratory: four approximately equal-sized groups by average area income.
-- Run against the validated numeric housing table; prices are in USD.
WITH ranked AS (
    SELECT *, NTILE(4) OVER (ORDER BY income, price, age, rooms, bedrooms, population) AS income_quartile
    FROM housing
)
SELECT income_quartile, COUNT(*) AS records,
       ROUND(MIN(income), 2) AS min_income, ROUND(MAX(income), 2) AS max_income,
       ROUND(AVG(income), 2) AS avg_income, ROUND(AVG(price), 2) AS avg_price,
       ROUND(AVG(rooms), 2) AS avg_rooms
FROM ranked
GROUP BY income_quartile
ORDER BY income_quartile;
