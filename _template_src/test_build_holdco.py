# /// script
# requires-python = ">=3.10"
# dependencies = ["xlsxwriter", "openpyxl", "pytest"]
# ///
"""uv run --with pytest --with xlsxwriter --with openpyxl pytest -q _template_src

Live mode is tested by standing in for the add-in: each GeniusSheets call is
worked out from the label, dates and company in the cells it points at, with the
add-in's rules (names are case sensitive, an unknown account is 0, an unknown
company is #N/A), then LibreOffice calculates the rest of the workbook.
"""
import datetime as dt
import re
import sys
import zipfile
from pathlib import Path

import openpyxl
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import build_holdco as bh  # noqa: E402

PE = dt.date(2026, 11, 30)
NAMES = ['Alpha LLC', "O'Brien & Sons, Inc.", 'Gamma Holdings']
LIVE_ELIMS = [('Live', t, '', '', line, amt, dt.date(2020, 1, 1), None) for t, line, amt in [
    ('fee', 'Total income', -20000), ('fee', 'Operating expenses', -20000),
    ('loan', 'Other current assets', -150000), ('loan', 'Other current liabilities', -150000)]]


def serial(d):
    return (d - dt.date(1899, 12, 30)).days


def ledger():
    """{(company, IS|BS, label): [(month-end serial, value)]} from the sample numbers, as real books."""
    out = {}
    for name, st, label, vals in bh.SROWS:
        rows = []
        for off, v in enumerate(vals):
            m = PE.year * 12 + PE.month - 1 - off + 1
            rows.append((serial(dt.date(m // 12, m % 12 + 1, 1)) - 1, v))
        out[(NAMES[bh.SAMPLE.index(name)], st, label)] = rows
    return out


def live(tmp_path, books=None, **setup):
    books = ledger() if books is None else books
    setup = {'mode': 'Live', 'elims': LIVE_ELIMS,
             'companies': [(n, f'Co {i}', 'Y') for i, n in enumerate(NAMES)], 'period_end': PE, **setup}
    p = tmp_path / 'live.xlsx'
    calls = bh.build(p, setup=setup).gs_calls
    v = bh.recalc(p)
    known = {k[0].lower() for k in books}
    got = {}
    for (sheet, cell), (st, *refs) in calls.items():
        label, start, end, company = (v[sheet].get(r.replace('$', ''), '') for r in refs)
        if company == '' or label == '':
            continue        # guarded in the cell: the add-in would read the active company
        if company.lower() not in known:
            got[(sheet, cell)] = 'NA()'
            continue
        rows = next((r for k, r in books.items() if (k[0].lower(), k[1], k[2]) == (company.lower(), st, label)), [])
        got[(sheet, cell)] = sum(x for d, x in rows if start <= d <= end) if st == 'IS' else \
            next((x for d, x in sorted(rows, reverse=True) if d <= end), 0)
    bh.build(p, setup=setup, resolve=got)
    return bh.recalc(p), got


def test_shipped_file(tmp_path):
    p = tmp_path / 't.xlsx'
    b, v = bh.ship(p)
    wb = openpyxl.load_workbook(p, data_only=True)
    assert {'Start', 'Setup', 'Sample_Data', 'IS_Consol', 'BS_Consol', 'Trend', 'Eliminations'} <= set(wb.sheetnames)
    assert v['Checks']['C5'] == 0
    errors = [(s, c, x) for s, cells in v.items() for c, x in cells.items() if isinstance(x, str) and x.startswith('#') and x != '#']
    assert not errors
    assert wb['IS_Consol']['N9'].value > 0                 # values are stored, so Protected View shows them
    wf = openpyxl.load_workbook(p)
    for sheet, cell in b.gs_calls:
        f = wf[sheet][cell].value.text
        call = f.index('_xldudf_GS_')
        assert f.count('_xldudf_GS_') == 1
        assert '.' not in f[:call]                         # drill-down reads from the first "."
        args = re.search(r'_xldudf_GS_(?:IS|BS)\(([^)]*)\)', f).group(1).split(',')
        assert len(args) == 4 and all(re.fullmatch(r'\$?[A-Z]{1,2}\$?\d+', a) for a in args)   # same sheet
        assert f'{args[3]}=""' in f[:call]                 # blank company guarded
    text = ' '.join(str(c.value) for w in wf for row in w.iter_rows() for c in row if isinstance(c.value, str))
    assert '—' not in text and 'Genius Sheets' not in text


def test_formulas_stored_the_way_excel_stores_them(tmp_path):
    p = tmp_path / 't.xlsx'
    b, _ = bh.ship(p)
    with zipfile.ZipFile(p) as z:
        assert 'xl/metadata.xml' in z.namelist()
        xml = ''.join(z.read(n).decode() for n in z.namelist() if n.startswith('xl/worksheets/sheet'))
    assert len(re.findall(r'<c [^>]*cm="1"[^>]*><f t="array"[^>]*>[^<]*_xldudf_GS_', xml)) == len(b.gs_calls)


def test_live_matches_the_books(tmp_path):
    v, _ = live(tmp_path)
    assert v['Checks']['C5'] == 0
    books = ledger()
    for cell, start in (('N15', dt.date(2026, 11, 1)), ('N26', dt.date(2026, 10, 1)), ('N37', dt.date(2026, 1, 1))):
        want = sum(x for n in NAMES for d, x in books[(n, 'IS', 'Net Income')] if serial(start) <= d <= serial(PE))
        assert v['IS_Consol'][cell] == pytest.approx(want, abs=1)
    assert v['BS_Consol']['N24'] == 0


def test_sample_entries_do_not_reach_live(tmp_path):
    v, _ = live(tmp_path, elims=bh_default())
    assert v['IS_Consol']['M9'] == 0 and v['BS_Consol']['M10'] == 0


def bh_default():
    return [('Sample', 'x', '', '', 'Total income', -5, dt.date(2020, 1, 1), None)]


def test_blank_and_excluded_companies_make_no_calls(tmp_path):
    comps = [(NAMES[0], '', 'Y'), (NAMES[1], '', 'N'), ('  ', '', 'Y'), (NAMES[2], '', 'Y')]
    v, got = live(tmp_path, companies=comps)
    assert {c[0] for s, c in got if s == 'IS_Consol'} == {'C', 'F'}
    assert v['IS_Consol'].get('D9', '') == '' and v['IS_Consol'].get('E9', '') == ''
    want = sum(ledger()[(n, 'IS', 'Total Income')][0][1] for n in (NAMES[0], NAMES[2])) - 20000
    assert v['IS_Consol']['N9'] == want
    assert v['Setup']['G19'] == 'Left out'
    assert 'More than 3' not in v['IS_Consol'].get('A4', '')


def test_unknown_company_is_an_error_not_a_zero(tmp_path):
    v, _ = live(tmp_path, companies=[(NAMES[0], '', 'Y'), ('Typo LLC', '', 'Y')])
    assert v['IS_Consol']['N9'] == '#N/A'
    assert v['Checks']['D8'] == 'Error' and v['Checks']['C5'] > 0


def test_duplicate_company_is_flagged(tmp_path):
    v, _ = live(tmp_path, companies=[(NAMES[0], '', 'Y'), (NAMES[0].upper(), '', 'Y')])
    assert v['Checks']['C18'] == v['Checks']['D18'] == 'Duplicate'


@pytest.mark.parametrize('st,label,cell', [('IS', 'Total Cost of Goods Sold', 'C8'), ('IS', 'Total Expenses', 'C9'),
                                           ('BS', 'TOTAL ASSETS', 'C12'), ('BS', 'Total Fixed Assets', 'C12')])
def test_total_with_a_different_name_is_flagged(tmp_path, st, label, cell):
    books = ledger()
    books[(NAMES[0], st, label + ' x')] = books.pop((NAMES[0], st, label))
    v, _ = live(tmp_path, books=books)
    assert v['Checks'][cell] == 'Review'
    assert 'to review' in v['IS_Consol']['A3']


def test_company_with_no_data_is_flagged(tmp_path):
    books = {k: (r if k[0] != NAMES[2] else []) for k, r in ledger().items()}
    v, _ = live(tmp_path, books=books)
    assert v['Checks']['E17'] == 'No data'


def test_misspelled_account_line_is_flagged(tmp_path):
    ok = [('Rent', ['Rent Expense', 'Rent & Lease', ''])]
    v, _ = live(tmp_path, is_map=ok)
    assert v['Lines']['C67'] == 'OK' and v['Checks']['C5'] == 0
    v, _ = live(tmp_path, is_map=[('Rent', ['Rent Expnse', 'Rent & Lease', ''])])
    assert v['Lines']['C67'] == 'Check name' and v['Lines']['D67'] == 'OK'
    assert v['Checks']['C27'] == 'Review'


def test_july_fiscal_year(tmp_path):
    v, _ = live(tmp_path, fy_month=7, period_end=dt.date(2026, 2, 10))
    assert [v['Setup'][c] for c in ('C10', 'C11', 'C12', 'C13')] == \
        [serial(dt.date(2026, 2, 28)), serial(dt.date(2026, 2, 1)), serial(dt.date(2026, 1, 1)), serial(dt.date(2025, 7, 1))]
    assert v['IS_Consol']['M31'] == -20000 * 8
    assert v['Checks']['C5'] == 0


def test_elimination_dates_and_one_sided_entry(tmp_path):
    e = [('Live', 'ended', '', '', 'Total income', -100, dt.date(2026, 3, 1), dt.date(2026, 10, 31)),
         ('Live', 'ended', '', '', 'Operating expenses', -100, dt.date(2026, 3, 1), dt.date(2026, 10, 31)),
         ('Live', 'one-sided', '', '', 'Other current assets', -50, dt.date(2026, 11, 1), None)]
    v, _ = live(tmp_path, elims=e)
    x = v['IS_Consol']
    assert (x['M9'], x['M20'], x['M31']) == (0, -100, -800)
    assert v['Trend']['M40'] == -100 and v['Trend']['N40'] == 0
    assert v['BS_Consol']['M10'] == -50 and v['BS_Consol']['M14'] == -50
    assert v['Checks']['C23'] == 'Review'


def test_fourth_company_is_counted_and_not_hidden_silently(tmp_path):
    books = ledger()
    for (n, st, label), rows in list(books.items()):
        if n == NAMES[0]:
            books[('Delta Inc', st, label if label != 'Total Expenses' else 'Total Costs')] = rows
    comps = [(n, '', 'Y') for n in NAMES + ['Delta Inc']]
    v, _ = live(tmp_path, books=books, companies=comps)
    assert v['Checks']['F9'] == 'Review' and v['Checks']['C5'] >= 1
    x = v['IS_Consol']
    assert x['N9'] == sum(x[c + '9'] for c in 'CDEFM') and x['F9'] == x['C9']
    for sheet in ('IS_Consol', 'BS_Consol', 'Trend', 'Lines', 'Checks'):
        assert 'More than 3 companies' in v[sheet]['A4']


def test_addin_copy_has_no_chart_and_the_same_cells(tmp_path):
    """Excel on the web refuses to insert sheets that contain a chart."""
    full, addin = tmp_path / 'full.xlsx', tmp_path / 'addin.xlsx'
    bh.ship(full)
    bh.ship(addin, {'chart': False})
    with zipfile.ZipFile(full) as z:
        assert any('chart' in n for n in z.namelist())
    with zipfile.ZipFile(addin) as z:
        assert not any(k in n for n in z.namelist() for k in ('chart', 'drawing', 'comment', 'pivot', 'slicer'))

    def cells(p):
        return {(w.title, c.coordinate): getattr(c.value, 'text', c.value)
                for w in openpyxl.load_workbook(p) for row in w.iter_rows() for c in row}
    assert cells(full) == cells(addin)
