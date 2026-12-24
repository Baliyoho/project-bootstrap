"""開發環境與產物：測試套件、依賴鎖定、範本與副本由來源生成。"""
import json
import pathlib
import re
import sys
import tempfile

from verification.common import EXPECTED, kit_text, read_lf, record, ROOT, run
# 範本全文不再是檔案（v3 Q50，見 kit_text）；KIT 只剩一個名字，用來擋有人把 PROJECT-BOOTSTRAP.md 放回來。
KIT = ROOT / 'PROJECT-BOOTSTRAP.md'


def portability_problems(files):
    """files 是 (相對路徑, 內容) 清單；回傳「路徑:行號  問題  原文」清單。"""
    abs_re = re.compile(r'[A-Za-z]:[\\/]Users[\\/]|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/')
    py_re = re.compile(r'(?<![a-zA-Z0-9_./-])python(?!3)(?![a-zA-Z0-9_])')
    bad = []
    for rel, text in files:
        # 判準是「整份檔案有沒有交代退路」，不是每一行都得重述——逐行要求會逼出
        # 一堆複述噪音，而讀者是整份讀的。檔內任何一處提到 python3 就算交代過了。
        told = 'python3' in text
        for n, line in enumerate(text.split('\n'), 1):
            if abs_re.search(line):
                bad.append(f'{rel}:{n}  絕對路徑  {line.strip()[:60]}')
            if not told and py_re.search(line):
                bad.append(f'{rel}:{n}  用了 python 但整份沒交代 python3 退路  {line.strip()[:60]}')
    return bad


def step_portability(dest):
    """跨平台／跨工具的靜默失效防呆。

    這兩類問題的共通點是「在原機器上完全正常，換一台才壞，而且壞得無聲無息」：
      - 絕對路徑：曾經真的發生——某專案的 .codex/hooks.json 寫死了
        C:\\Users\\<某人>\\Desktop\\<專案>\\...，那台機器一切正常，Mac 上 hook 直接不執行。
      - 硬寫 `python`：macOS／Linux 常常只有 python3，`python` 不存在。文件裡寫死
        `python xxx.py` 的那一行，換平台就是一句跑不動的指令。
    """
    files = [(f.relative_to(dest).as_posix(), f.read_text(encoding='utf-8'))
             for f in sorted(dest.rglob('*')) if f.is_file() and '.git' not in f.parts]
    bad = portability_problems(files)
    # 反例：絕對路徑、沒交代退路的 python 都要抓到，交代過 python3 的不算（F29：骨架乾淨時這項本來沒有東西可抓）。
    probes = [('a.md', 'C:\\Users\\someone\\proj\\x'), ('b.md', 'run: python x.py'),
              ('c.md', 'python x.py（沒有就用 python3）')]
    if [p.split(':')[0] for p in portability_problems(probes)] != ['a.md', 'b.md']:
        bad.append('反例沒照預期：絕對路徑與沒交代退路的 python 要抓到，交代過 python3 的不算')
    if bad:
        record('FAIL', '跨平台防呆', f'{len(bad)} 處：\n           ' + '\n           '.join(bad[:8]))
        return False
    record('OK', '跨平台防呆', '無絕對路徑、無缺 python3 退路的 python 呼叫')
    return True

# ── Python 版本下限（F14）────────────────────────────────────────────────
PY_FLOOR_SOURCES = ('tools/verify_bootstrap.py', 'tools/sync_project.py', 'src/project_bootstrap/installer.py')


def py_floor_problems(texts, pyproject, readme):
    """texts：{路徑: 原始碼}。回傳 (下限, 問題清單)。"""
    problems, floors = [], {}
    for rel, text in sorted(texts.items()):
        m = re.search(r'^MIN_PY = \((\d+), (\d+)\)$', text, re.M)
        if not m:
            problems.append('%s 沒有 `MIN_PY = (x, y)`' % rel)
            continue
        floors[rel] = (int(m.group(1)), int(m.group(2)))
        if not re.search(r'^\s*if sys\.version_info < MIN_PY:', text, re.M) or '需要 Python' not in text:
            problems.append('%s 宣告了 MIN_PY 卻沒有擋下舊版並清楚報錯' % rel)
    m = re.search(r'^requires-python = ">=(\d+)\.(\d+)"$', pyproject, re.M)
    if not m:
        problems.append('pyproject.toml 沒有 requires-python = ">=x.y"')
    else:
        floors['pyproject.toml'] = (int(m.group(1)), int(m.group(2)))
    if len(set(floors.values())) > 1:
        problems.append('Python 下限各處不同：%s' % '、'.join('%s %d.%d' % ((k,) + v) for k, v in sorted(floors.items())))
    floor = sorted(floors.values())[0] if floors else None
    if floor and '需要 Python %d.%d 以上' % floor not in readme:
        problems.append('README.md 範本沒有寫「需要 Python %d.%d 以上」' % floor)
    return floor, problems


def step_python_floor(dest):
    """Python 版本下限各處同號（查核報告 F14）。

    安裝程式要 3.12，沒有 3.12 的機器裝不起專案，所以維護工具、開發環境與部署後工具都用同一個
    下限。部署後的兩支不加守門（加了就得跳標記、同步每個專案），下限寫在 README 範本。
    只查宣告一致，不保證沒人用了比下限更新的 API。
    """
    texts = {rel: read_lf(ROOT / rel) for rel in PY_FLOOR_SOURCES}
    pyproject, readme = read_lf(ROOT / 'pyproject.toml'), read_lf(dest / 'README.md')
    floor, problems = py_floor_problems(texts, pyproject, readme)
    if not problems:
        first = PY_FLOOR_SOURCES[0]
        cases = (
            ('一支工具的 MIN_PY 不同', dict(texts, **{first: texts[first].replace(
                'MIN_PY = (%d, %d)' % floor, 'MIN_PY = (3, 8)', 1)}), pyproject, readme),
            ('拿掉檔頭守門', dict(texts, **{first: texts[first].replace(
                'if sys.version_info < MIN_PY', 'if False', 1)}), pyproject, readme),
            ('pyproject 下限不同', texts, pyproject.replace('>=%d.%d' % floor, '>=3.11', 1), readme),
            ('README 範本沒寫下限', texts, pyproject, readme.replace('需要 Python', '需要 python', 1)),
        )
        problems = ['負向測試未擋：' + name for name, *args in cases if not py_floor_problems(*args)[1]]
    if problems:
        record('FAIL', 'Python 版本下限', '；'.join(problems))
        return False
    record('OK', 'Python 版本下限', '兩支維護工具、安裝程式與 pyproject 都是 %d.%d，README 範本寫出同一個下限；'
           '%d 個負向測試（只查宣告一致）' % (floor + (len(cases),)))
    return True


def json_problem(text):
    """不是合法 JSON 就回錯誤訊息，合法回空字串。"""
    try:
        json.loads(text)
    except ValueError as e:
        return str(e) or 'JSON 無效'
    return ''


def version_file_problem(version, kit):
    """VERSION 檔內容（None 表示不存在）對範本開頭「> 版本：**…**」那一行；一致回空字串。"""
    kit_ver = re.search(r'^> 版本：\*\*([^*]+)\*\*', kit, re.M)
    if version is None:
        return '不存在——落後偵測沒有依據'
    if not kit_ver:
        return '範本找不到「> 版本：**…**」那一行'
    if version.strip() != kit_ver.group(1).strip():
        return 'VERSION=%s 但範本版本行=%s' % (version.strip(), kit_ver.group(1).strip())
    return ''


def step_misc(dest):
    ok = True
    for label, rel in (('settings.json', '.claude/settings.json'),
                       ('.codex/hooks.json', '.codex/hooks.json')):
        problem = json_problem((dest / rel).read_text(encoding='utf-8'))
        # 反例：壞掉的 JSON 要被報出來（F29：範本合法時這項本來沒有東西可抓）。
        if not json_problem('{ "hooks": '):
            problem = problem or '反例沒被抓到：壞掉的 JSON 被當成合法'
        if problem:
            record('FAIL', f'{label} 合法 JSON', problem)
            ok = False
        else:
            record('OK', f'{label} 合法 JSON', '1 個反例')

    # VERSION 檔是落後偵測的依據：各專案抓它跟自己的 source 標記比。它跟範本開頭
    # 「版本：**…**」那一行必須一致——不一致的話偵測就會說謊，而那種謊沒有任何徵兆：
    # 落後的專案會以為自己是最新的，正好是這個機制要解決的問題本身。
    vfile = ROOT / 'VERSION'
    kit = kit_text()
    problem = version_file_problem(vfile.read_text(encoding='utf-8') if vfile.exists() else None, kit)
    # 反例：VERSION 跟範本版本行不同、範本沒有版本行，都要被報出來（F29：兩者一致時這項本來沒有東西可抓）。
    if not version_file_problem('1999-01-01', kit) or not version_file_problem('1999-01-01', '# 沒有版本行\n'):
        problem = problem or '反例沒被抓到：版本不一致或缺版本行被當成一致'
    if problem:
        record('FAIL', 'VERSION 檔', problem)
        ok = False
    else:
        record('OK', 'VERSION 檔', '與範本版本行一致（%s）；2 個反例' % vfile.read_text(encoding='utf-8').strip())
    return ok


def tests_report_problem(report):
    """Reject an empty, partial or failed test report (tools/run_tests.py --json)."""
    try:
        tests = report['tests']
        if report['passed'] is not True or report['registry_errors']:
            return '測試或需求狀態表核對沒過'
        if tests['run'] < 1 or any(tests[key] != 0 for key in ('failed', 'errors', 'skipped')):
            return '測試為空、失敗或有未驗證項'
        if not isinstance(tests.get('needs_uv'), list):
            return '報告沒列出 A4 不跑的測試檔'
    except (KeyError, TypeError):
        return '測試報告缺失或無效'
    return ''


def step_tests(result=None):
    """測試套件與需求狀態表（2026-11-18，v3 Q46 起取代「v2 P0 原型回歸」）。"""
    if result is None:
        result = run([sys.executable, '-X', 'utf8', str(ROOT / 'tools/run_tests.py'), '--json'], cwd=ROOT)
    try:
        report = json.loads(result.stdout)
        problem = tests_report_problem(report)
        valid = result.returncode == 0 and not problem
        needs_uv = report['tests'].get('needs_uv', [])
        scope = '讀本 repo 文件的' if report['tests'].get('scope') == 'quick' else ''
        deployed = report['tests'].get('scope') == 'deployed'
        if deployed and problem:
            problem = '部署測試未達成（執行 {run}、失敗 {failed}、錯誤 {errors}、跳過 {skipped}）'.format(**report['tests'])
        detail = problem or ('%s 個測試通過' % report['tests']['run'] if deployed else '%s 個%s測試通過、需求狀態表與需求文件一致%s' % (
            report['tests']['run'], scope,
            '（另有 %d 個測試檔要外部套件，A4 不跑、要 uv run pytest：%s）' % (
                len(needs_uv), '、'.join(needs_uv)) if needs_uv else ''))
    except (ValueError, KeyError, TypeError):
        valid, detail, deployed = False, '測試報告缺失或無效', False
    # 反例：測試失敗、有跳過、測試為空、報告缺欄位，都要被擋（F29：測試全過時這項本來沒有東西可抓）。
    good = {'passed': True, 'registry_errors': [],
            'tests': {'run': 3, 'failed': 0, 'errors': 0, 'skipped': 0, 'needs_uv': []}}
    probes = [dict(good, passed=False), dict(good, registry_errors=['x']),
              dict(good, tests=dict(good['tests'], failed=1)), dict(good, tests=dict(good['tests'], skipped=1)),
              dict(good, tests=dict(good['tests'], run=0)), {'passed': True}]
    missed = [i for i, report in enumerate(probes) if not tests_report_problem(report)]
    if tests_report_problem(good) or missed:
        valid = False
        detail = '反例沒照預期：正常報告要放行、%d 個壞報告都要擋（漏掉第 %s 個）' % (
            len(probes), '、'.join(str(i + 1) for i in missed) or '無')
    elif valid:
        detail += '；%d 個反例' % len(probes)
    if not valid and result.stderr:
        detail += '\n' + result.stderr
    record('OK' if valid else 'FAIL', '部署後實跑' if deployed else '測試套件與需求狀態表', detail)


# 鎖檔裡的套件名 → import 名，名字不一樣的才列
DEV_IMPORT_NAMES = {'attrs': ('attr', 'attrs'), 'markdown-it-py': ('markdown_it',),
                   'pytest': ('pytest', '_pytest'), 'rpds-py': ('rpds',)}
# A4 會跑到的程式：只能用標準函式庫，沒裝 uv 的機器也要能驗
DEV_STDLIB_ONLY = ('tools', 'tools/verification', 'src/project_bootstrap')
# 只有這幾支可以用鎖檔裡的套件。其他程式不能 import 它們（A4 才碰不到），
# import 它們的測試要以 raise unittest.SkipTest('needs …') 開頭：run_tests 憑這個標記不跑它們並在報告列出。
# 要多一支就加在這裡，這是刻意留的關卡。
DEV_EXTRAS = ('src/project_bootstrap/mdlinks.py', 'src/project_bootstrap/schema_check.py')


def p1_imports(text):
    """頂層 import 的完整模組名；相對 import 不算。"""
    ast = __import__('ast')
    names = []
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and not node.level:
            module = node.module or ''
            names.append(module)
            names += ['%s.%s' % (module, alias.name) for alias in node.names]
    return names


def dev_layout_problems(pyproject, lock, sources, tests=None, extras=DEV_EXTRAS):
    """開發骨架的鎖定與 A4 免安裝。

    只查：最低版本是 3.12、還不是可安裝的包；pyproject 宣告的每個依賴都在 uv.lock；
    鎖檔每個外部套件都有 sha256 與授權；A4 會跑到的程式不 import 鎖檔裡的套件。
    `extras` 列的模組可以用鎖檔套件，但別的程式不能 import 它們，import 它們的測試要在缺套件時
    SkipTest。授權字串對不對、鎖檔是不是最新（用 uv lock --check）、importlib 動態載入，這裡看不出來。
    """
    import tomllib  # 標準庫，3.11 起有；放這裡，舊版 Python 才看得到檔頭的版本訊息
    try:
        meta, locked = tomllib.loads(pyproject), tomllib.loads(lock)
    except tomllib.TOMLDecodeError as exc:
        return ['pyproject.toml 或 uv.lock 不是合法的 TOML：%s' % exc]
    bad = []
    project = meta.get('project', {})
    if project.get('requires-python') != '>=3.12':
        bad.append('pyproject 的 requires-python 不是 >=3.12')
    if meta.get('tool', {}).get('uv', {}).get('package') is not False:
        bad.append('pyproject 沒寫 [tool.uv] package = false（打包屬 P2）')
    wanted = project.get('dependencies', []) + [d for group in meta.get('dependency-groups', {}).values()
                                                  for d in group]
    declared = {re.match(r'[A-Za-z0-9_.-]+', d).group(0) for d in wanted}
    packages = {p['name']: p for p in locked.get('package', [])}
    if not declared:
        bad.append('pyproject 沒有宣告任何依賴')
    for name in sorted(declared - set(packages)):
        bad.append('依賴沒進 uv.lock：' + name)
    licenses = meta.get('tool', {}).get('project-bootstrap', {}).get('licenses', {})
    external = {name: p for name, p in packages.items() if 'registry' in p.get('source', {})}
    if 'project-bootstrap' not in packages:
        bad.append('uv.lock 沒有本專案自己')
    for name, p in sorted(external.items()):
        artifacts = p.get('wheels', []) + ([p['sdist']] if 'sdist' in p else [])
        if not artifacts or not all(a.get('hash', '').startswith('sha256:') for a in artifacts):
            bad.append('鎖檔套件沒有 sha256：' + name)
        if name not in licenses:
            bad.append('鎖檔套件沒登記授權：' + name)
    for name in sorted(set(licenses) - set(external)):
        bad.append('授權表有鎖檔沒有的套件：' + name)
    forbidden = set()
    for name in packages:
        forbidden.update(DEV_IMPORT_NAMES.get(name, (name.replace('-', '_'),)))
    forbidden.discard('project_bootstrap')
    extra_modules = {path[len('src/'):-len('.py')].replace('/', '.') for path in extras}
    for path in extras:
        if path not in sources:
            bad.append('DEV_EXTRAS 列的模組不存在：' + path)
    for kind, files in (('程式', sources), ('測試', tests or {})):
        for path, text in sorted(files.items()):
            try:
                names = p1_imports(text)
            except SyntaxError:
                bad.append('解析失敗：' + path)
                continue
            reaches = sorted({n for n in names if n in extra_modules or n.rsplit('.', 1)[0] in extra_modules})
            if kind == '程式' and path not in extras:
                for name in names:
                    if name.split('.')[0] in forbidden:
                        bad.append('A4 會跑到的程式 import 了外部套件：%s（%s）' % (path, name))
                if reaches:
                    bad.append('A4 會跑到的程式 import 了用外部套件的模組：%s（%s）' % (path, '、'.join(reaches)))
            if kind == '測試' and reaches and "raise unittest.SkipTest('needs " not in text:
                bad.append('測試 import 用外部套件的模組卻沒有缺套件時 SkipTest：' + path)
    return bad


def step_dev_layout():
    try:
        pyproject = read_lf(ROOT / 'pyproject.toml')
        lock = read_lf(ROOT / 'uv.lock')
    except OSError as exc:
        record('FAIL', '開發骨架', '讀不到 pyproject.toml 或 uv.lock：%s' % exc)
        return
    sources = {}
    for folder in DEV_STDLIB_ONLY:
        for path in sorted((ROOT / folder).glob('*.py')):
            if not path.name.startswith('test_'):
                sources[path.relative_to(ROOT).as_posix()] = read_lf(path)
    tests = {path.relative_to(ROOT).as_posix(): read_lf(path) for path in sorted((ROOT / 'tests').glob('test_*.py'))}
    bad = dev_layout_problems(pyproject, lock, sources, tests)
    cases = []
    if not bad:
        first = sorted(path for path in sources if path not in DEV_EXTRAS)[0]
        skip_test = next(path for path, text in tests.items() if 'project_bootstrap.mdlinks' in text)

        def lock_block(name, change):
            start = lock.index('\n[[package]]\nname = "%s"\n' % name)
            end = lock.find('\n[[package]]\n', start + 1)
            end = len(lock) if end == -1 else end
            return lock[:start] + change(lock[start:end]) + lock[end:]
        cases = [
            ('依賴沒進鎖檔', dev_layout_problems(pyproject, lock_block('jsonschema', lambda b: ''), sources)),
            ('鎖檔少 sha256', dev_layout_problems(pyproject, lock_block(
                'attrs', lambda b: b.replace('sha256:', 'md5:')), sources)),
            ('授權表少一個', dev_layout_problems(pyproject.replace('\npytest = "MIT"\n', '\n', 1), lock, sources)),
            ('最低版本改 3.11', dev_layout_problems(pyproject.replace('">=3.12"', '">=3.11"', 1), lock, sources)),
            ('拿掉 package = false', dev_layout_problems(pyproject.replace('package = false', '', 1), lock, sources)),
            ('驗證器 import jsonschema', dev_layout_problems(pyproject, lock, dict(
                sources, **{first: sources[first] + '\nimport jsonschema\n'}))),
            ('驗證器 from markdown_it import', dev_layout_problems(pyproject, lock, dict(
                sources, **{first: sources[first] + '\nfrom markdown_it.token import Token\n'}))),
            ('一般模組 import 用外部套件的模組', dev_layout_problems(pyproject, lock, dict(
                sources, **{first: sources[first] + '\nfrom project_bootstrap import mdlinks\n'}), tests)),
            ('測試沒有缺套件時 SkipTest', dev_layout_problems(pyproject, lock, sources, dict(
                tests, **{skip_test: tests[skip_test].replace("raise unittest.SkipTest('needs ", "raise unittest.SkipTest('x ")}))),
            ('DEV_EXTRAS 列了不存在的模組', dev_layout_problems(pyproject, lock, sources, tests,
                                                         DEV_EXTRAS + ('src/project_bootstrap/gone.py',))),
        ]
        for name, problems in cases:
            if not problems:
                bad.append('負向測試未擋：' + name)
    record('FAIL' if bad else 'OK', '開發骨架', '；'.join(bad) if bad else
           'pyproject 依賴都在 uv.lock、%d 個外部套件都有 sha256 與授權、最低 Python 3.12；'
           '%d 支程式除 %d 支指定模組外只用標準函式庫，且不 import 那幾支；import 它們的測試缺套件時 SkipTest；'
           '%d 個負向測試（鎖檔是否最新要另跑 uv lock --check，本項不需要 uv）' % (
               len(re.findall(r'source = \{ registry = ', lock)), len(sources), len(DEV_EXTRAS), len(cases)))


def bootstrap_source_problems(build_kit, files, installer, sync, current):
    """bootstrap.py 必須等於 build_kit 的生成結果（v3 Q49）。

    來源有三個：src/kit 的範本與 owners.json、src/project_bootstrap/installer.py、
    tools/sync_project.py 的合併函式。任何一個改了沒重生都要擋，手改產物也要擋。
    """
    owners = json.loads(read_lf(ROOT / 'src/kit/owners.json'))['files']
    try:
        built = build_kit.build_bootstrap(files, installer, sync, owners)
    except (build_kit.KitError, SyntaxError) as exc:
        return ['生不出 bootstrap.py：%s' % exc]
    if built != current:
        return ['bootstrap.py 與來源生成結果不同；改來源後跑 python3 -X utf8 tools/build_kit.py，不要手改 bootstrap.py']
    return []


def kit_source_problems(build_kit, prose, files, retired_exists):
    """src/kit 生得出範本全文、範本集合等於 EXPECTED，而且 PROJECT-BOOTSTRAP.md 沒被放回來。

    範本全文只在記憶體生成（kit_text，v3 Q50）；那個檔放回來就多一份會過期的範本副本。
    範本內容對不對由其他模組的各項驗。
    """
    try:
        build_kit.build(prose, files)
    except build_kit.KitError as exc:
        return ['src/kit 生不出範本：%s' % exc]
    bad = []
    if retired_exists:
        bad.append('PROJECT-BOOTSTRAP.md 已退休（v3 Q50），不要提交回來；說明在 src/kit/kit.md')
    if set(files) != EXPECTED:
        bad.append('src/kit/files 的範本與 EXPECTED 不同：缺 %s 多 %s'
                   % (sorted(EXPECTED - set(files)), sorted(set(files) - EXPECTED)))
    return bad


def step_generated_copies():
    """範本裡的兩份產生副本都還跟來源一致（通則 1、通則 4）。

    `docs/doc-guide.md` 的共用文件規定是 kit.md 第 2 節的副本、`ARCHITECTURE.md` 的共用結構段是
    從它的文件表與機制表產生的短表，Codex 指標檔的 description 是
    權威版 frontmatter 的副本。兩份都曾經是手抄的，抄完就各自演進——指標檔的版本標記
    2026-12-08 盤點時還停在 2026-11-13。這一項釘住「改了來源沒重生」會被看見。
    """
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        import build_kit
        prose, files = build_kit.load_raw()
        source = (ROOT / build_kit.GLOSSARY).read_text(encoding='utf-8')
    except Exception as exc:
        record('FAIL', '範本裡的產生副本', '讀不到來源：%s' % exc)
        return
    finally:
        sys.path.remove(str(ROOT / 'tools'))
    bad = []
    if build_kit.stamp_structure(files, prose) != files[build_kit.STRUCTURE_FILE]:
        bad.append('%s 的共用結構段跟 kit.md 第 2 節不一致：跑 tools/build_kit.py' % build_kit.STRUCTURE_FILE)
    if build_kit.stamp_guide(files, prose) != files[build_kit.GUIDE_FILE]:
        bad.append('%s 的共用文件規定跟 kit.md 第 2 節不一致：跑 tools/build_kit.py' % build_kit.GUIDE_FILE)
    if build_kit.stamp_repo_guide(prose) != (ROOT / build_kit.GUIDE_FILE).read_text(encoding='utf-8'):
        bad.append('本 repo 的 %s 共用文件規定跟 kit.md 第 2 節不一致：跑 tools/build_kit.py' % build_kit.GUIDE_FILE)
    short = build_kit.short_table(prose)
    if '#### ' in short or '| 路徑 | 回答什麼 | 必備／條件式 |' not in short:
        bad.append('ARCHITECTURE 共用結構段不是短表')
    if '見下' in short or '通則' in short:
        bad.append('ARCHITECTURE 共用結構段有指不到東西的字（「見下」或通則編號）')
    if build_kit.stamp_pointer(files) != files[build_kit.POINTER]:
        bad.append('%s 的 description 跟權威版不一致：跑 tools/build_kit.py' % build_kit.POINTER)
    glossary = files[build_kit.GLOSSARY]
    if build_kit.stamp_glossary(files, source) != glossary:
        bad.append('部署共用名詞過期，跑 tools/build_kit.py')
    changed = source.replace(' <!-- deploy -->', '新定義 <!-- deploy -->', 1)
    if build_kit.stamp_glossary(files, changed) == glossary:
        bad.append('負向測試未抓到部署名詞定義改動')
    missing = build_kit.untagged_terms(files, source)
    if missing:
        bad.append('部署檔用到、docs/glossary.md 卻沒標 <!-- deploy --> 的共用名詞：%s' % '、'.join(missing))
    untagged = re.sub(r'(?m)^(- \*\*孤兒文件\*\*.*) <!-- deploy -->$', r'\1', source)
    if untagged == source or '孤兒文件' not in build_kit.untagged_terms(files, untagged):
        bad.append('負向測試未重現：拿掉一個用到的名詞的部署標記，卻沒報出')
    copy = build_kit.structure_copy(prose)
    for token in ('owners.json', '見 3.'):
        if token in copy:
            bad.append('共用結構段還留著部署專案讀不到的「%s」' % token)
    if '### 文件' not in copy or '### 機制' not in copy:
        bad.append('共用結構段少了文件表或機制表')
    # 負向：本 repo 文件指南的標記停在舊版，重生要改回 VERSION（2026-12-23 自檢 C-14）
    guide = (ROOT / build_kit.GUIDE_FILE).read_text(encoding='utf-8')
    old_mark = build_kit.stamp(guide, '2000-01-01')
    if old_mark == guide or build_kit.stamp_repo_guide(prose, old_mark) != guide:
        bad.append('負向測試未重現：本 repo 文件指南的版本標記停在舊版，重生卻沒改回來')
    # 負向：來源改了而副本沒跟上，兩項都要看得出來
    stale_prose = prose.replace('### 放哪裡、怎麼命名', '### 放哪裡、怎麼命名（改過）', 1)
    if build_kit.stamp_guide(files, stale_prose) == files[build_kit.GUIDE_FILE]:
        bad.append('負向測試未重現：kit.md 第 2 節改了，文件指南卻顯示一致')
    stale_row = prose.replace('| `docs/glossary.md` | 名詞是什麼意思 |', '| `docs/glossary.md` | 名詞的意思（改過） |', 1)
    if stale_row == prose or build_kit.stamp_structure(files, stale_row) == files[build_kit.STRUCTURE_FILE]:
        bad.append('負向測試未重現：文件表改了，共用結構段卻顯示一致')
    stale = dict(files)
    stale[build_kit.AUTHORITY] = stale[build_kit.AUTHORITY].replace('description: ', 'description: 改過的 ', 1)
    if build_kit.stamp_pointer(stale) == files[build_kit.POINTER]:
        bad.append('負向測試未重現：權威版 description 改了，指標檔卻顯示一致')
    # 負向：第 2 節留著需求編號時，產生副本必須失敗而不是默默發出去
    try:
        build_kit.structure_copy(prose.replace('### 機制', '### 機制 照 F99 做', 1))
        bad.append('負向測試未重現：第 2 節的句子裡多一個需求編號仍生得出副本')
    except Exception:
        pass
    record('FAIL' if bad else 'OK', '範本裡的產生副本', '；'.join(bad) if bad else
           '文件指南的共用文件規定是 kit.md 第 2 節的副本（%d 行，沒有需求編號、章節號與範本自己的檔名）、'
           'ARCHITECTURE 共用結構段是 %d 行的短表、Codex 指標檔的 description 取自權威版 frontmatter，'
           '部署共用名詞取自完整名詞表，部署檔用到的都有標；7 個負向測試' % (len(copy.split('\n')), len(short.split('\n'))))


def step_kit_source():
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        import build_kit
        prose, files = build_kit.load_source()
    except (ImportError, OSError) as exc:
        record('FAIL', '範本由來源生成', '讀不到 tools/build_kit.py 或 src/kit：%s' % exc)
        return
    except Exception as exc:  # build_kit.KitError（例如範本少了 .tmpl）
        record('FAIL', '範本由來源生成', str(exc))
        return
    finally:
        sys.path.remove(str(ROOT / 'tools'))
    retired = KIT.exists()
    bad = kit_source_problems(build_kit, prose, files, retired)
    cases = []
    if not bad:
        name = 'AGENTS.md'
        directive = '<!-- kit-file: %s -->' % name
        cases = [
            ('範本又被放回來', kit_source_problems(build_kit, prose, files, True)),
            ('多一個沒用到的範本', kit_source_problems(build_kit, prose, dict(files, **{'extra.md': 'x\n'}), retired)),
            ('kit.md 指到不存在的範本', kit_source_problems(build_kit, prose.replace(
                directive, '<!-- kit-file: missing.md -->', 1), files, retired)),
            ('同一個範本用兩次', kit_source_problems(build_kit, prose.replace(
                '<!-- kit-file: CLAUDE.md -->', directive, 1), files, retired)),
            ('範本少了結尾換行', kit_source_problems(build_kit, prose, dict(files, **{name: files[name][:-1]}), retired)),
            ('範本含收尾圍籬', kit_source_problems(build_kit, prose, dict(
                files, **{'.gitattributes': files['.gitattributes'] + '````\n'}), retired)),  # 3.13 用四個反引號圍
            ('範本集合少一個', kit_source_problems(build_kit, prose.replace(
                '<!-- kit-file: .gitattributes -->\n', '', 1),
                {k: v for k, v in files.items() if k != '.gitattributes'}, retired)),
        ]
        for label, problems in cases:
            if not problems:
                bad.append('負向測試未擋：' + label)
    record('FAIL' if bad else 'OK', '範本由來源生成', '；'.join(bad) if bad else
           'src/kit（kit.md＋%d 個 .tmpl 範本）生得出範本全文，PROJECT-BOOTSTRAP.md 沒被放回來；'
           '%d 個負向測試（只證明全文生得出來，範本內容由其他各項驗）' % (len(files), len(cases)))
    installer = read_lf(ROOT / 'src/project_bootstrap/installer.py')
    sync = read_lf(ROOT / 'tools/sync_project.py')
    current = read_lf(ROOT / 'bootstrap.py') if (ROOT / 'bootstrap.py').exists() else ''
    bad = bootstrap_source_problems(build_kit, files, installer, sync, current)
    cases = []
    if not bad:
        cases = [
            ('手改 bootstrap.py', bootstrap_source_problems(build_kit, files, installer, sync,
                                                           current.replace('不碰網路', '不碰網際網路', 1))),
            ('改範本沒重生', bootstrap_source_problems(build_kit, dict(files, **{'CLAUDE.md': files['CLAUDE.md'] + 'x\n'}),
                                                    installer, sync, current)),
            ('改 installer.py 沒重生', bootstrap_source_problems(build_kit, files, installer + '\n# x\n', sync, current)),
            ('改 sync_project.py 的合併函式沒重生', bootstrap_source_problems(
                build_kit, files, installer, sync.replace("BUSY_FIELD = '", "BUSY_FIELD = ' ", 1), current)),
            ('sync_project.py 少一個共用函式', bootstrap_source_problems(
                build_kit, files, installer, sync.replace('def ensure_progress_heading(', 'def ensure_progress_heading_x(', 1), current)),
        ]
        bad = ['bootstrap.py 負向測試未擋：' + label for label, problems in cases if not problems]
    record('FAIL' if bad else 'OK', '安裝程式由來源生成', '；'.join(bad) if bad else
           'bootstrap.py 與 src/kit、installer.py、sync_project.py 的生成結果逐位元組相同；%d 個負向測試'
           '（安裝、更新與換行的行為由 tests/test_bootstrap_repo.py 實跑）' % len(cases))
    # 2026-12-07 專用規則 5：每個共用檔的 source 標記都等於 VERSION（I1、F32），由 build_kit 照 VERSION 寫入。
    version = read_lf(ROOT / 'VERSION').strip()
    owners = json.loads(read_lf(ROOT / 'src/kit/owners.json'))['files']
    bad = build_kit.marker_problems(files, owners, version)
    cases = []
    if not bad:
        hook = '.bootstrap/hooks/git-freshness.sh'
        cases = [
            ('hook 標記落後', build_kit.marker_problems(
                dict(files, **{hook: files[hook].replace('v' + version, 'v2000-01-01', 1)}), owners, version)),
            ('制度擁有的檔拿掉標記', build_kit.marker_problems(
                dict(files, **{hook: files[hook].replace('source: src/kit v', 'from v', 1)}), owners, version)),
            ('專案擁有的檔帶了舊標記', build_kit.marker_problems(
                dict(files, **{'README.md': files['README.md'] + '<!-- source: src/kit v2000-01-01 -->\n'}),
                owners, version)),
        ]
        bad = ['負向測試未擋：' + label for label, problems in cases if not problems]
        if build_kit.marker_problems(dict(files, **{'.claude/settings.json': '{}\n'}), owners, version):
            bad.append('誤報：JSON 接線沒有標記也該放行')
    marked = sum(1 for text in files.values() if build_kit.MARKER.search(text))
    record('FAIL' if bad else 'OK', '共用檔版本標記', '；'.join(bad) if bad else
           '%d 個範本的 source 標記都等於 VERSION %s，制度擁有的檔都有標記；%d 個負向測試、1 個放行對照'
           '（只證明標記一致，接棒者會不會報出版本由期 3 的情境驗）' % (marked, version, len(cases)))


GLOBAL_SKILL_DIRS = ('.claude/skills/handoff', '.agents/skills/handoff')
# 2026-12-23 以前的位置，工具仍會讀到；還留著就提醒移走。
OLD_GLOBAL_SKILL_DIRS = ('.codex/skills/handoff', '.gemini/config/skills/handoff')


def global_skill_problems(home, templates):
    """家目錄的兩份全域 handoff skill 跟範本比對（2026-11-18 使用者指定）。

    回傳 (已安裝的目錄, 問題)。templates 是 {檔名: 內容}，取自 src/kit 的
    `.bootstrap/handoff/*.tmpl`（這六個範本沒有佔位符，部署出去就是原文）。
    比對整份內容而不只看 `source:` 版本號：同版號但內容不同也算過期。
    """
    installed, problems = [], []
    for rel in GLOBAL_SKILL_DIRS:
        folder = home / rel
        if not folder.is_dir():
            continue
        installed.append('~/' + rel)
        stale = []
        for name, text in sorted(templates.items()):
            try:
                same = (folder / name).read_text(encoding='utf-8') == text
            except (OSError, UnicodeDecodeError):
                same = False
            if not same:
                stale.append(name)
        if stale:
            # 全域副本可能還是 2026-12-08 改名前的標記，兩種都認。
            found = re.search(r'source: (?:src/kit|PROJECT-BOOTSTRAP\.md) v([0-9][0-9.-]*)',
                              (folder / 'SKILL.md').read_text(encoding='utf-8', errors='replace')
                              if (folder / 'SKILL.md').is_file() else '')
            problems.append('~/%s 是 %s，跟範本不同的檔：%s' % (
                rel, found.group(1) if found else '版本不明', '、'.join(stale)))
    for rel in OLD_GLOBAL_SKILL_DIRS:
        if (home / rel).is_dir():
            installed.append('~/' + rel)
            problems.append('~/%s 是舊位置，裝好 ~/%s 後移走' % (rel, GLOBAL_SKILL_DIRS[1]))
    return installed, problems


def step_global_skill():
    """只提醒、不影響結束碼（使用者 2026-11-18 選定）；兩份都沒裝印 skip。"""
    title = '全域 handoff skill 跟範本同版'
    folder = ROOT / 'src/kit/files/.bootstrap/handoff'
    templates = {p.name[:-len('.tmpl')]: p.read_text(encoding='utf-8')
                 for p in sorted(folder.glob('*.tmpl'))}
    with tempfile.TemporaryDirectory() as raw:
        fake = pathlib.Path(raw)
        good = fake / GLOBAL_SKILL_DIRS[0]
        good.mkdir(parents=True)
        for name, text in templates.items():
            (good / name).write_bytes(text.encode('utf-8'))
        cases = [('同內容被當成過期', global_skill_problems(fake, templates)[1] == [])]
        (good / 'env.md').write_bytes((templates['env.md'] + '\n舊內容\n').encode('utf-8'))
        cases.append(('同版號但內容不同沒抓到', global_skill_problems(fake, templates)[1] != []))
        (good / 'env.md').unlink()
        cases.append(('少一個檔沒抓到', global_skill_problems(fake, templates)[1] != []))
        empty = fake / 'empty'
        empty.mkdir()
        cases.append(('沒裝被當成已裝', global_skill_problems(empty, templates)[0] == []))
        for rel in OLD_GLOBAL_SKILL_DIRS:
            old_home = fake / rel.split('/')[0].strip('.')
            (old_home / rel).mkdir(parents=True)
            cases.append(('舊位置沒抓到：' + rel, '舊位置' in ''.join(global_skill_problems(old_home, templates)[1])))
    bad = [label for label, ok in cases if not ok]
    if bad:
        record('FAIL', title, '負向測試未擋：' + '、'.join(bad))
        return
    installed, problems = global_skill_problems(pathlib.Path.home(), templates)
    if not installed:
        record('SKIP', title, '本機沒有 ~/%s 也沒有 ~/%s' % GLOBAL_SKILL_DIRS)
    elif problems:
        record('NOTE', title, '；'.join(problems) + '。要重裝：把 src/kit/files/.bootstrap/handoff/ '
               '的六個範本去掉 .tmpl 覆蓋過去（%d 個負向測試）' % len(cases))
    else:
        record('OK', title, '%s 六個檔跟範本逐字相同；%d 個負向測試' % ('、'.join(installed), len(cases)))
