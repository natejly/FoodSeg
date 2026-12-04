# fndds_2019_2020_per100g.csv

USDA FNDDS 2019-2020 (food_code level, nutrients per 100 g as eaten), 5,624 foods with kcal/protein/carb/fat.
Source: FoodData Central "Survey (FNDDS)" CSV download, release 2022-10-28:
`https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_csv_2022-10-28.zip`
(`survey_fndds_food.csv` food_code <-> fdc_id, `food.csv` description, `food_nutrient.csv` nutrient numbers
208 Energy kcal, 203 protein, 205 carbohydrate by difference, 204 total fat). Public domain (USDA).
Check: for the 621 MetaFood3D sheet rows with a code in this table, kcal/100 g x weight reproduces the sheet's
"Energy (Kcal)" within 1 % for 98.6 % of rows (the 2024-10-31 release: 82.8 %), so MF3D used FNDDS 2019-2020.
