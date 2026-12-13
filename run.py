"""ПЖ No13 — Regression Testing: барлық қадамдарды іске қосу.

Қолдану (жоба папкасынан, PyCharm Terminal):
    python run.py smoke       # 3-тапсырма: Smoke Test
    python run.py v1          # 9-10: бастапқы нұсқада барлық тесттер + coverage
    python run.py v2          # 12-13: өзгерістен кейін регрессияны қайта жүргізу
    python run.py compare     # 14-15: v1 / v2 салыстыру, Broken Function
    python run.py flaky       # 16: Flaky Test іздеу (тесттер 10 рет кездейсоқ ретпен)
    python run.py optimized   # 17: оңтайландырылған Test Suite
    python run.py metrics     # 18-19: Test Coverage, Automation Rate
    python run.py all         # барлығы ретімен
"""
import csv
import json
import os
import pathlib
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = pathlib.Path(__file__).resolve().parent
RES = ROOT / "results"
DOCS = ROOT / "docs"
RES.mkdir(exist_ok=True)


def pytest(version, junit, extra=(), optimized=False, html=True, cov=False):
    env = dict(os.environ, APP_VERSION=version, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    env.pop("OPTIMIZED", None)
    if optimized:
        env["OPTIMIZED"] = "1"
    cmd = [sys.executable, "-m", "pytest", f"--junitxml={RES / junit}"]
    if html:
        cmd += [f"--html={RES / junit.replace('.xml', '.html')}", "--self-contained-html"]
    if cov:
        cmd += [f"--cov=app_{version}", "--cov-report=term",
                f"--cov-report=json:{RES / f'cov_{version}.json'}",
                f"--cov-report=html:{RES / f'cov_{version}'}"]
    cmd += list(extra)
    print("\n>>>", f"APP_VERSION={version}" + (" OPTIMIZED=1" if optimized else ""), " ".join(cmd[2:]), flush=True)
    return subprocess.run(cmd, cwd=ROOT, env=env).returncode


# ---------- JUnit XML талдау ----------
def read_junit(path):
    """{тест_аты: {'status', 'time'}} — параметрленген тесттер бір атқа біріктіріледі."""
    res = {}
    root = ET.parse(path).getroot()
    for tc in root.iter("testcase"):
        base = tc.get("name").split("[")[0]
        t = float(tc.get("time") or 0)
        if tc.find("failure") is not None or tc.find("error") is not None:
            st = "FAILED"
        elif tc.find("skipped") is not None:
            st = "SKIPPED"
        else:
            st = "PASSED"
        prev = res.get(base)
        if prev is None:
            res[base] = {"status": st, "time": t, "n": 1}
        else:
            prev["time"] += t
            prev["n"] += 1
            if st == "FAILED" or (prev["status"] == "SKIPPED" and st == "PASSED"):
                prev["status"] = st
    return res


def counts(path):
    root = ET.parse(path).getroot()
    s = {"passed": 0, "failed": 0, "skipped": 0, "time": 0.0}
    for tc in root.iter("testcase"):
        s["time"] += float(tc.get("time") or 0)
        if tc.find("failure") is not None or tc.find("error") is not None:
            s["failed"] += 1
        elif tc.find("skipped") is not None:
            s["skipped"] += 1
        else:
            s["passed"] += 1
    return s


def test_cases():
    with open(DOCS / "test_cases.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


def functions():
    with open(DOCS / "functions.csv", encoding="utf-8") as f:
        return {r["ID"]: r["Функция"] for r in csv.DictReader(f, delimiter=";")}


def tc_by_test():
    return {r["Тест (pytest)"]: r for r in test_cases() if r["Тест (pytest)"]}


# ---------- Қадамдар ----------
def cmd_smoke():
    pytest("v1", "smoke.xml", ["-m", "smoke"])


def cmd_v1():
    pytest("v1", "v1.xml", cov=True)


def cmd_v2():
    pytest("v2", "v2.xml", cov=True)


def verdict(a, b):
    if a in (None, "SKIPPED"):
        return "ЖАҢА ТЕСТ – өтті" if b == "PASSED" else "ЖАҢА ТЕСТ – құлады"
    if a == "PASSED" and b == "PASSED":
        return "OK"
    if a == "PASSED" and b == "FAILED":
        return "REGRESSION"
    if a == "FAILED" and b == "PASSED":
        return "ТҮЗЕТІЛДІ"
    return "БҰРЫННАН ҚҰЛАЙДЫ"


def cmd_compare():
    v1, v2 = RES / "v1.xml", RES / "v2.xml"
    if not (v1.exists() and v2.exists()):
        sys.exit("Алдымен: python run.py v1  және  python run.py v2")
    a, b = read_junit(v1), read_junit(v2)
    tcs, funcs = tc_by_test(), functions()
    rows, broken = [], []
    for name in list(dict.fromkeys(list(a) + list(b))):
        sa, sb = a.get(name, {}).get("status"), b.get(name, {}).get("status")
        v = verdict(sa, sb)
        tc = tcs.get(name, {})
        rows.append([tc.get("ID", ""), tc.get("Функция", ""), name, sa or "-", sb or "-", v])
        if v == "REGRESSION":
            broken.append((tc.get("Функция", ""), funcs.get(tc.get("Функция", ""), ""), name))
    with open(RES / "compare.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["TC", "Функция", "Тест", "v1.0", "v2.0", "Нәтиже"])
        w.writerows(rows)
    c1, c2 = counts(v1), counts(v2)
    print("\n=========== v1.0 және v2.0 нәтижелерін салыстыру ===========")
    print(f"{'Тест':<42}{'v1.0':<9}{'v2.0':<9}Нәтиже")
    for r in rows:
        print(f"{r[2]:<42}{r[3]:<9}{r[4]:<9}{r[5]}")
    print("-" * 75)
    for k, c in (("v1.0", c1), ("v2.0", c2)):
        tot = c["passed"] + c["failed"]
        print(f"{k}: passed={c['passed']} failed={c['failed']} skipped={c['skipped']} "
              f"pass rate={100 * c['passed'] / tot:.1f}%  уақыт={c['time']:.2f} c")
    print("\nBroken Function (регрессиялық ақаулар):")
    for fid, fname, test in broken or [("-", "табылмады", "")]:
        print(f"  {fid}  {fname}   ← {test}")
    print(f"\nCSV: {RES / 'compare.csv'}")


def cmd_flaky(n=10):
    folder = RES / "flaky"
    folder.mkdir(exist_ok=True)
    history = defaultdict(list)
    for seed in range(1, n + 1):
        f = f"flaky/run_{seed:02d}.xml"
        pytest("v1", f, ["--shuffle-seed", str(seed), "-q", "--no-header"], html=False)
        for name, r in read_junit(RES / f).items():
            history[name].append(r["status"])
    print(f"\n=========== Flaky Test іздеу: v1.0, {n} рет кездейсоқ ретпен ===========")
    rows = []
    for name, st in history.items():
        p, fl = st.count("PASSED"), st.count("FAILED")
        kind = "FLAKY" if p and fl else ("ТҰРАҚТЫ ҚҰЛАЙДЫ" if fl else "тұрақты")
        rows.append([name, p, fl, kind])
    with open(RES / "flaky.csv", "w", newline="", encoding="utf-8-sig") as fcsv:
        w = csv.writer(fcsv, delimiter=";")
        w.writerow(["Тест", "PASSED", "FAILED", "Қорытынды"])
        w.writerows(rows)
    for r in sorted(rows, key=lambda r: r[3] != "FLAKY"):
        if r[3] != "тұрақты":
            print(f"  {r[0]:<40} passed={r[1]}  failed={r[2]}  → {r[3]}")
    if not any(r[3] != "тұрақты" for r in rows):
        print("  Тұрақсыз тест табылмады")
    print(f"CSV: {RES / 'flaky.csv'}")


def cmd_optimized():
    print("\n--- Оңтайландырылған жиынтық: тесттер оқшауланған, қайталанатын тесттер алынды ---")
    pytest("v1", "v1_optimized.xml", optimized=True)
    stable = True
    for seed in range(1, 6):
        f = f"flaky/opt_{seed:02d}.xml"
        pytest("v1", f, ["--shuffle-seed", str(seed), "-q", "--no-header"], optimized=True, html=False)
        stable &= counts(RES / f)["failed"] == 0
    base = RES / "v1.xml"
    if base.exists():
        c0, c1 = counts(base), counts(RES / "v1_optimized.xml")
        print("\n=========== Оңтайландыруға дейін / кейін (v1.0) ===========")
        print(f"Дейін : тест саны={c0['passed'] + c0['failed']}, уақыт={c0['time']:.2f} c")
        print(f"Кейін : тест саны={c1['passed'] + c1['failed']}, уақыт={c1['time']:.2f} c")
    print("Кездейсоқ ретпен 5 жүргізу:", "барлығы өтті – flaky жоқ" if stable else "құлаған тест бар")


def cmd_metrics():
    tcs, funcs = test_cases(), functions()
    total = len(tcs)
    auto = [t for t in tcs if t["Автоматтандырылған"] == "иә"]
    regr = [t for t in tcs if t["Түрі"] in ("smoke", "regression")]
    regr_auto = [t for t in regr if t["Автоматтандырылған"] == "иә"]
    f_all = set(funcs)
    f_tested = {t["Функция"] for t in tcs}
    f_auto = {t["Функция"] for t in auto}
    lines = [
        "=========== Метрикалар ===========",
        f"Тест-кейстер барлығы: {total}, автоматтандырылған: {len(auto)}, қолмен: {total - len(auto)}",
        f"Automation Rate = {len(auto)} / {total} × 100 = {100 * len(auto) / total:.1f}%",
        f"Regression Automation Rate = {len(regr_auto)} / {len(regr)} × 100 = {100 * len(regr_auto) / len(regr):.1f}%",
        f"Функциялар бойынша қамту (Requirements Coverage) = {len(f_tested)} / {len(f_all)} × 100 = "
        f"{100 * len(f_tested) / len(f_all):.1f}%",
        f"Автотестпен қамтылған функциялар = {len(f_auto)} / {len(f_all)} × 100 = {100 * len(f_auto) / len(f_all):.1f}%",
    ]
    for v in ("v1", "v2"):
        p = RES / f"cov_{v}.json"
        if p.exists():
            t = json.loads(p.read_text(encoding="utf-8"))["totals"]
            lines.append(f"Code Coverage app_{v}: {t['covered_lines']} / {t['num_statements']} жол = "
                         f"{t['percent_covered']:.1f}%")
        x = RES / f"{v}.xml"
        if x.exists():
            c = counts(x)
            tot = c["passed"] + c["failed"]
            lines.append(f"Pass rate {v}: {c['passed']} / {tot} = {100 * c['passed'] / tot:.1f}%  "
                         f"(skipped {c['skipped']}), уақыт {c['time']:.2f} c")
    text = "\n".join(lines)
    print("\n" + text)
    (RES / "metrics.txt").write_text(text, encoding="utf-8")


CMDS = {"smoke": cmd_smoke, "v1": cmd_v1, "v2": cmd_v2, "compare": cmd_compare,
        "flaky": cmd_flaky, "optimized": cmd_optimized, "metrics": cmd_metrics}

if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what == "all":
        for k in ("smoke", "v1", "v2", "compare", "flaky", "optimized", "metrics"):
            CMDS[k]()
    elif what in CMDS:
        CMDS[what]()
    else:
        sys.exit(__doc__)
