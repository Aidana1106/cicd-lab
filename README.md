# ПЖ No13 — Regression Testing және Test Automation

Тестіленетін жүйе: **«Студенттерді тіркеу жүйесі» REST API** (FastAPI).
Екі нұсқа бар:

- `app_v1/` — бастапқы нұсқа 1.0 (baseline);
- `app_v2/` — өзгеріс енгізілген нұсқа 2.0 (жаңа функциялар + рефакторинг, `CHANGELOG.md`).

Тесттер `TestClient` арқылы қосымшаны тікелей шақырады, сондықтан серверді (uvicorn) іске қосу қажет емес.

## Құрылымы

```
regression_lab/
├── app_v1/main.py              # бастапқы нұсқа
├── app_v2/main.py              # өзгеріс енгізілген нұсқа
├── tests/
│   ├── conftest.py             # fixtures, нұсқа таңдау, араластыру (--shuffle-seed)
│   ├── data/test_data.json     # Test Data
│   ├── test_01_smoke.py        # Smoke Test (4 тест)
│   ├── test_02_regression.py   # Regression Suite (19 тест-функция)
│   └── test_03_new_features.py # v2.0 жаңа функцияларының тесттері (2)
├── docs/
│   ├── functions.csv           # 20 негізгі функция (+2 жаңа)
│   └── test_cases.csv          # 29 тест-кейс: түрі, басымдығы, автоматтандырылған ба
├── results/                    # барлық нәтижелер осында сақталады
├── run.py                      # барлық қадамдарды іске қосу
├── CHANGELOG.md
├── pytest.ini
└── requirements.txt
```

## Орнату (PyCharm)

1. **File → Open** → `regression_lab` папкасы.
2. Терминалда (PyCharm → Terminal):
   ```
   pip install -r requirements.txt
   ```
3. Барлық команда **`regression_lab` папкасынан** іске қосылады.

## Тапсырмалар → командалар

| Тапсырма | Команда | Нәтиже |
|---|---|---|
| 1–2. Қосымша, 20 функция | — | `app_v1/`, `docs/functions.csv` |
| 3. Smoke Test | `python run.py smoke` | `results/smoke.html` |
| 4–6. Regression Test Case, Test Suite, автоматтандыру таңдауы | — | `docs/test_cases.csv`, `tests/` |
| 7–8. 10+ автотест, Test Data | — | `tests/*.py`, `tests/data/test_data.json` |
| 9–11. Орындау, тіркеу, Failed Test | `python run.py v1` | `results/v1.html`, `results/v1.xml` |
| 12–13. Өзгеріс, регрессияны қайта жүргізу | `python run.py v2` | `results/v2.html` |
| 14–15. Салыстыру, Broken Function | `python run.py compare` | `results/compare.csv` |
| 16. Flaky Test іздеу | `python run.py flaky` | `results/flaky.csv` |
| 17. Test Suite оңтайландыру | `python run.py optimized` | `results/v1_optimized.html` |
| 18–19. Coverage, Automation Rate | `python run.py metrics` | `results/metrics.txt`, `results/cov_v1/index.html` |

Барлығын бірден: `python run.py all`.

## Нәтижені қалай оқу керек

- **PASSED** — функция жұмыс істейді; **FAILED** — тест құлады; **SKIPPED** — v1-де жоқ жаңа функция.
- `compare` нәтижесінде **REGRESSION** — v1-де өткен, бірақ v2-де құлаған тест. Бұл — өзгерістен кейін бұзылған функция (Broken Function).
- `flaky` тесттерді 10 рет әртүрлі ретпен жүргізеді. Бірде өтіп, бірде құлаған тест — **FLAKY**.
- `optimized` режимінде әр тест таза деректермен басталады және қайталанатын тесттер (`@pytest.mark.duplicate`) алынып тасталады.

## Git (міндетті емес)

```
git init
git add . && git commit -m "v1.0 baseline + regression suite"
git tag v1.0
```
