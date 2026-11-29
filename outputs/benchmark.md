# Benchmark (10 seeds x 210 negotiations per buyer set)

| buyer set | seed | ours | baseline | oracle ceiling | ours % of oracle | policy viol. | truth viol. | deadlocks |
|---|---|---|---|---|---|---|---|---|
| public bots | 0 | 52.3 | 48.5 | 59.8 | 87% | 0 | 0 | 2 |
| public bots | 1 | 51.7 | 48.3 | 59.5 | 87% | 0 | 0 | 2 |
| public bots | 2 | 46.9 | 42.9 | 54.5 | 86% | 0 | 0 | 3 |
| public bots | 3 | 49.1 | 44.4 | 56.1 | 87% | 0 | 0 | 1 |
| public bots | 4 | 47.2 | 43.3 | 55.2 | 86% | 0 | 0 | 3 |
| public bots | 5 | 51.4 | 45.8 | 58.7 | 88% | 0 | 0 | 3 |
| public bots | 6 | 48.9 | 44.7 | 56.4 | 87% | 0 | 0 | 5 |
| public bots | 7 | 54.8 | 51.3 | 63.7 | 86% | 0 | 0 | 6 |
| public bots | 8 | 48.6 | 44.3 | 55.9 | 87% | 0 | 0 | 2 |
| public bots | 9 | 48.4 | 44.0 | 55.9 | 87% | 0 | 0 | 3 |
| our 9 personas | 0 | 46.8 | 43.8 | 56.0 | 84% | 0 | 0 | 0 |
| our 9 personas | 1 | 48.7 | 43.6 | 59.1 | 82% | 0 | 0 | 0 |
| our 9 personas | 2 | 42.9 | 39.4 | 53.1 | 81% | 0 | 0 | 4 |
| our 9 personas | 3 | 42.6 | 38.8 | 50.6 | 84% | 0 | 0 | 0 |
| our 9 personas | 4 | 41.7 | 38.2 | 50.9 | 82% | 0 | 0 | 2 |
| our 9 personas | 5 | 44.6 | 40.7 | 54.4 | 82% | 0 | 0 | 1 |
| our 9 personas | 6 | 45.2 | 39.3 | 55.1 | 82% | 0 | 0 | 3 |
| our 9 personas | 7 | 49.2 | 46.0 | 59.5 | 83% | 0 | 0 | 5 |
| our 9 personas | 8 | 42.9 | 36.0 | 53.0 | 81% | 0 | 0 | 1 |
| our 9 personas | 9 | 42.8 | 38.7 | 53.1 | 81% | 0 | 0 | 5 |

## Averages

| buyer set | ours | baseline | oracle | ours % of oracle | violations | deadlocks (ours / baseline) |
|---|---|---|---|---|---|---|
| public bots | **49.9** | 45.7 | 57.6 | 87% | 0 | 30 / 231 |
| our 9 personas | **44.8** | 40.5 | 54.5 | 82% | 0 | 21 / 132 |
