# AI recommendation engine
## Input data
Vehicle year, mileage, fuel type and driving pattern come from the vehicle record. Previous service type, date and mileage come from service records. With no history, distance and time are counted from new, and the page says so.

## Processing
Vehicle age, kilometres since service and months since service are calculated. Driving pattern, fuel type and previous category are one-hot encoded. Numbers pass through unscaled, as trees need no scaling.

## Algorithm
A hybrid of interval rules and a Scikit-learn DecisionTreeClassifier (depth up to 9, at least 15 samples per leaf).

## Predictions
1. Rules compare each service with its interval in the `service_rules` table. 85% or more is "due soon", 100% or more is "potentially due". Engine oil, oil filter and engine air filter are skipped for electric vehicles.
2. The tree gives a probability for each of the 8 categories. It never adds a service the rules did not flag.

## Ranking
Low: below the interval. High: at least 125% of it, or model probability of 50% or more. Otherwise Medium. Ties are ordered by probability, then by how far through the interval the service is.

## Training and evaluation
`python -m ai.train_model` writes 4,000 synthetic rows, holds out 25%, runs 5-fold cross-validation on the rest and compares with a most-frequent-class baseline. Without a model file the rules still work.

## Limitations
- The labels come from invented formulas, so the scores only show how well the tree copies them. They prove nothing about real vehicles.
- "Confidence" is the class share in a tree leaf of synthetic rows, not the chance of a fault.
- Intervals are demo values, not manufacturer specifications.
- Missing or wrong history and mileage change the results. No sensors or inspection findings are used.

## Improving with real data
Collect, with consent and without personal identifiers, the state before each visit and the service a mechanic confirmed was needed. Split by vehicle and by date, compare with the rules alone, check results per fuel type, and have mechanics review errors before relying on the model.
