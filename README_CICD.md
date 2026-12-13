# ПЖ14 – CI/CD және Continuous Testing (GitHub Actions)

Pipeline: **Git → Build → Static Analysis → Test + Coverage → Quality Gate → Artifact → Deploy**
Файл: `.github/workflows/ci.yml`

## 1. GitHub-қа жүктеу (бір рет)
GitHub-та жаңа бос репозиторий жасаңыз: `cicd-lab` (README қоспаңыз). Содан кейін осы папкада:
```
git init
git add .
git commit -m "Initial commit: API + tests + CI pipeline"
git branch -M main
git remote add origin https://github.com/<логин>/cicd-lab.git
git push -u origin main
```
GitHub → **Actions** қойындысы → pipeline өзі басталады → 4 job жасыл.

## 2. Failed Pipeline (әдейі қате)
`ci.yml`-де `APP_VERSION: v1` → `APP_VERSION: v2` деп өзгертіп:
```
git commit -am "Switch to v2" && git push
```
Нәтиже: **3. Test** қызыл – 2 тест құлады (PATCH өрістерді өшіреді, teacher студентті жояды).
Deploy іске қосылмайды (Quality Gate). GitHub email арқылы хабар жібереді (Notification).

## 3. Қатені түзету және қайта іске қосу
`app_v2/main.py`:
- `student.update(data.model_dump())` → `student.update(data.model_dump(exclude_unset=True))`
- `delete_student` ішінде `auth(authorization)` → `require_admin(authorization)`
```
git commit -am "Fix PATCH and role check" && git push
```
Нәтиже: бәрі жасыл, Deploy орындалды.

## 4. Artifact
Pipeline бетінің төменгі жағында: **test-report** (HTML есеп, coverage) және **release-v2**.

## 5. Quality Gate
- ruff қатесі болмауы керек;
- барлық тест өтуі керек;
- code coverage ≥ 80% (`--cov-fail-under`).
Бірі орындалмаса – pipeline құлайды, Deploy жүрмейді.
