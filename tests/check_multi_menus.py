"""Real-browser regressions for v1.3 menus, set copying, focus and units."""
import copy
import json
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright


def exercise(identity, name):
    return {'id': identity, 'name': name, 'part': 'その他', 'notes': ''}


def entry(identity, name, weight='', reps='', unit='kg', menu=None):
    e = {'id': identity + '-entry', 'exerciseId': identity, 'name': name, 'part': 'その他',
         'sets': [{'weight': weight, 'reps': reps, 'unit': unit} for _ in range(3)]}
    if menu:
        e.update(templateId=menu, templateName=menu)
    return e


bench = entry('bench', 'ベンチプレス')
leg = entry('leg', 'レッグプレス')
seed = {
    'exercises': [exercise('bench', 'ベンチプレス'), exercise('leg', 'レッグプレス')],
    'templates': [{'id': 'P', 'name': 'Push 文京', 'exercises': [bench]},
                  {'id': 'L', 'name': 'Legs 文京', 'exercises': [leg]},
                  {'id': 'X', 'name': '別メニュー', 'exercises': [bench]}],
    'history': [
        {'id': 'old-P', 'date': '2026-12-01', 'templateId': 'P', 'templateName': 'Push 文京',
         'exercises': [entry('bench', 'ベンチプレス', '50', '8')]},
        {'id': 'old-L', 'date': '2026-12-02', 'templateId': 'L', 'templateName': 'Legs 文京',
         'exercises': [entry('leg', 'レッグプレス', '100', '10')]},
        {'id': 'combined', 'date': '2026-12-03', 'templates': [{'id': 'P', 'name': 'Push 文京'},
                                                         {'id': 'L', 'name': 'Legs 文京'}],
         'exercises': [entry('bench', 'ベンチプレス', '55', '9', menu='P'),
                       entry('leg', 'レッグプレス', '110', '11', menu='L')]},
        {'id': 'global', 'date': '2026-12-04', 'exercises': [entry('bench', 'ベンチプレス', '999', '1')]}
    ], 'drafts': {},
}

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium') or p.chromium.executable_path,
                                headless=True, args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 360, 'height': 800}, accept_downloads=True)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('dialog', lambda d: d.accept())
    page.route('http://gymlog.test/**', lambda r: r.fulfill(
        body=Path('www/index.html').read_text(), content_type='text/html'))
    page.goto('http://gymlog.test/')

    def state():
        return page.evaluate('JSON.parse(localStorage.getItem("ironlog-v1"))')

    def day(value):
        page.locator('#date').fill(value)
        page.locator('#date').dispatch_event('change')

    def field(e, s, key):
        return page.locator(f'[data-e="{e}"][data-s="{s}"][data-k="{key}"]')

    def tab(name):
        page.locator(f'[data-tab="{name}"]').click()

    def install(data):
        page.evaluate('(data)=>localStorage.setItem("ironlog-v1",JSON.stringify(data))', data)
        page.reload()
        day('2026-12-05')

    def selected_load(ids, previous=False):
        tab('settings')
        for identity in ids:
            page.locator(f'[data-template-check="{identity}"]').check()
        page.locator('#loadPreviousTemplates' if previous else '#loadTemplates').click()

    install(seed)
    selected_load(['P', 'L'])
    assert page.locator('.exercise').count() == 2
    assert field(0, 0, 'weight').input_value() == ''
    assert field(1, 0, 'weight').input_value() == ''
    assert 'Push 文京' in page.locator('#templateContext').inner_text()
    assert 'Legs 文京' in page.locator('#templateContext').inner_text()
    page.locator('[data-copy-prev="0"]').click()
    page.locator('[data-copy-prev="1"]').click()
    assert field(0, 0, 'weight').input_value() == '55'
    assert field(1, 0, 'weight').input_value() == '110'
    # Copy a single component from immediately above; leave other values alone.
    field(0, 0, 'weight').fill('0')
    field(0, 0, 'reps').fill('7')
    field(0, 1, 'weight').fill('12')
    field(0, 1, 'reps').fill('3')
    page.locator('[data-copy-weight="0,1"]').click()
    assert field(0, 1, 'weight').input_value() == '0'
    assert field(0, 1, 'reps').input_value() == '3'
    page.locator('[data-copy-reps="0,1"]').click()
    assert field(0, 1, 'reps').input_value() == '7'
    assert field(0, 0, 'reps').input_value() == '7'
    assert page.locator('[data-copy-weight="0,0"]').count() == 0
    # Both IME Enter and sequential Tab follow numeric fields, not the unit select.
    field(0, 0, 'weight').focus()
    page.keyboard.press('Enter')
    assert field(0, 0, 'reps').evaluate('el=>el===document.activeElement')
    page.keyboard.press('Tab')
    assert field(0, 1, 'weight').evaluate('el=>el===document.activeElement')
    page.keyboard.press('Shift+Tab')
    assert field(0, 0, 'reps').evaluate('el=>el===document.activeElement')
    assert field(0, 0, 'weight').get_attribute('enterkeyhint') == 'next'
    # Saving/reloading preserves both menu identities and one daily history.
    page.locator('#save').click()
    record = next(h for h in state()['history'] if h['date'] == '2026-12-05')
    assert {t['id'] for t in record['templates']} == {'P', 'L'}
    assert [e['templateId'] for e in record['exercises']] == ['P', 'L']
    page.reload()
    day('2026-12-05')
    assert page.locator('.exercise').count() == 2
    day('2026-12-06')
    selected_load(['P', 'L'], previous=True)
    assert field(0, 1, 'reps').input_value() == '7'
    assert field(1, 0, 'weight').input_value() == '110'
    # Loading an already-present menu cannot erase numbers or add duplicates.
    tab('settings')
    page.locator('[data-append="P"]').click()
    tab('work')
    assert page.locator('.exercise').count() == 2
    assert field(0, 1, 'reps').input_value() == '7'
    # Add a second menu containing the same exercise and keep its own identity.
    selected_load(['X'])
    assert page.locator('.exercise').count() == 3
    original_weights = [e['sets'][0]['weight'] for e in state()['drafts']['2026-12-06']]
    field(2, 0, 'unit').select_option('lbs')
    draft = state()['drafts']['2026-12-06']
    assert all(s['unit'] == 'lbs' for i in [0, 2] for s in draft[i]['sets'])
    assert all(s['unit'] == 'kg' for s in draft[1]['sets'])
    assert original_weights == [e['sets'][0]['weight'] for e in draft]
    page.locator('[data-add-set="0"]').click()
    assert field(0, 3, 'unit').input_value() == 'lbs'
    page.locator('#add').click()
    page.locator('[data-pick="bench"]').click()
    assert field(3, 0, 'unit').input_value() == 'lbs'
    assert 'templateId' not in state()['drafts']['2026-12-06'][3]
    page.locator('[data-copy-prev="0"]').click()
    assert field(0, 0, 'unit').input_value() == 'lbs'  # Chosen daily unit survives old kg copy.
    field(0, 1, 'unit').select_option('kg')
    assert all(s['unit'] == 'kg' for e in state()['drafts']['2026-12-06'] for s in e['sets'])
    field(0, 0, 'unit').select_option('lbs')
    page.locator('#save').click()
    page.reload()
    day('2026-12-06')
    assert field(0, 0, 'unit').input_value() == 'lbs'
    day('2026-12-07')
    selected_load(['P'])
    assert field(0, 0, 'unit').input_value() == 'kg'  # Unit choices don't leak to other dates.
    assert all(s['unit'] == 'kg' for s in state()['history'][0]['exercises'][0]['sets'])
    # Legacy single-template drafts migrate without changing the saved history.
    legacy = copy.deepcopy(seed)
    legacy['drafts']['2026-12-05'] = [entry('bench', 'ベンチプレス')]
    legacy['draftTemplates'] = {'2026-12-05': {'id': 'P', 'name': 'Push 文京'}}
    install(legacy)
    page.locator('[data-copy-prev="0"]').click()
    assert field(0, 0, 'weight').input_value() == '55'
    assert state()['history'] == seed['history']
    # Backups carry per-entry menus and date-scoped unit decisions.
    field(0, 0, 'unit').select_option('lbs')
    tab('settings')
    with page.expect_download() as info:
        page.locator('#export').click()
    backup = json.loads(Path(info.value.path()).read_text())
    page.locator('#file').set_input_files({'name': 'backup.json', 'mimeType': 'application/json',
                                         'buffer': json.dumps(backup).encode()})
    page.wait_for_timeout(100)
    tab('work')
    assert field(0, 0, 'unit').input_value() == 'lbs'
    assert 'Push 文京' in page.locator('#templateContext').inner_text()
    for width in [320, 360, 412]:
        page.set_viewport_size({'width': width, 'height': 800})
        page.evaluate('document.documentElement.style.setProperty("--safe-area-inset-bottom","24px")')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert field(0, 0, 'unit').bounding_box()['width'] >= 64
        page.locator('#save').scroll_into_view_if_needed()
        page.evaluate('window.scrollTo(0,document.documentElement.scrollHeight)')
        page.wait_for_timeout(100)
        save, dock = page.locator('#save').bounding_box(), page.locator('.timer-dock').bounding_box()
        assert save['y'] + save['height'] <= dock['y']
    assert not errors, errors
    browser.close()
print('PASS: multi-menu history, legacy drafts, independent upper-set copy, numeric focus, daily units, backup and layout')
