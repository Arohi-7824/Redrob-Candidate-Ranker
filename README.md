# Redrob Hackathon — Intelligent Candidate Ranker

## Reproduce

```bash
python main.py --candidates ./candidates.jsonl --out ./output/submission.csv
```

## Validate

```bash
python validate_submission.py ./output/submission.csv
```

## Architecture

Six scoring signals, combined as a weighted sum:

| Module | Signal | Weight |
|--------|--------|--------|
| `scorers.score_title()` | Title/role alignment | 25% |
| `scorers.score_skills()` | Core skills match | 25% |
| `scorers.score_career()` | Career narrative (deployed ML) | 20% |
| `scorers.score_experience()` | Experience fit (5-9yr ideal) | 10% |
| `scorers.score_education()` | CS/ML field + tier | 5% |
| `scorers.score_behavioral()` | Activity, location, response rate | 15% |

Honeypot detection runs first (`honeypot.py`) — flagged profiles get score 0.001.

## Customise

All weights, keyword lists, and thresholds live in `src/config.py`. To change scoring behaviour, edit only that file.
