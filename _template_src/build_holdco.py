#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["xlsxwriter", "openpyxl"]
# ///
"""Builds assets/templates/GS_Holdco_Consolidation_Template.xlsx.

    uv run _template_src/build_holdco.py            # writes the shipped file

Needs LibreOffice (soffice). Two passes: LibreOffice calculates a copy in which
every GeniusSheets call is a constant, then XlsxWriter writes the real formulas
with those results as cached values. Protected View doesn't recalculate, so
without cached values a fresh download would open empty.

Rules the GeniusSheets add-in puts on the formulas (gs_excel_addin):
- One call per cell, label / dates / company in cells on the same sheet, so
  Refresh can batch them. No "." before "GS." in the formula: drill-down takes
  the first one as the start of the call.
- A blank company argument means the ACTIVE company. Every call is guarded by its
  company cell, or an unused column would add that company in again.
- Unknown account names come back as 0, not an error, and names are case
  sensitive ("TOTAL ASSETS"). The Checks sheet exists to catch that.
"""
from __future__ import annotations

import datetime as dt
import subprocess
import sys
import tempfile
from pathlib import Path

import openpyxl
import xlsxwriter
from xlsxwriter.utility import xl_col_to_name as col

OUT = Path(__file__).resolve().parent.parent / 'assets' / 'templates' / 'GS_Holdco_Consolidation_Template.xlsx'

N = 10                       # company slots
VISIBLE = 3                  # company columns shown; the rest are grouped and collapsed
E0 = 2                       # first company column (C) on the report sheets
CE, CC, CP = E0 + N, E0 + N + 1, E0 + N + 2   # Eliminations, Consolidated, % of income
MONTHS = 36                  # months of sample history
FOOT = 'Built with GeniusSheets, geniussheets.us'

# (line shown, QuickBooks total name, derived from) - names checked against the synced
# data of the four internal QuickBooks test companies, 2026-12-22.
IS_LINES = [
    ('Total income', 'Total Income', None),
    ('Cost of goods sold', 'Total Cost of Goods Sold', None),
    ('Gross profit', 'Gross Profit', [(0, 1), (1, -1)]),
    ('Operating expenses', 'Total Expenses', None),
    ('Net operating income', 'Net Operating Income', [(2, 1), (3, -1)]),
    ('Net other income', 'Net Other Income', None),
    ('Net income', 'Net Income', [(4, 1), (5, 1)]),
]
BS_LINES = [
    ('Bank accounts', 'Total Bank Accounts', None),
    ('Accounts receivable', 'Total Accounts Receivable', None),
    ('Other current assets', 'Total Other Current Assets', None),
    ('Total current assets', 'Total Current Assets', [(0, 1), (1, 1), (2, 1)]),
    ('Fixed assets', 'Total Fixed Assets', None),
    ('Other assets', 'Total Other Assets', None),
    ('Total assets', 'TOTAL ASSETS', [(3, 1), (4, 1), (5, 1)]),
    ('Accounts payable', 'Total Accounts Payable', None),
    ('Credit cards', 'Total Credit Cards', None),
    ('Other current liabilities', 'Total Other Current Liabilities', None),
    ('Total current liabilities', 'Total Current Liabilities', [(7, 1), (8, 1), (9, 1)]),
    ('Long-term liabilities', 'Total Long-Term Liabilities', None),
    ('Total liabilities', 'Total Liabilities', [(10, 1), (11, 1)]),
    ('Equity', 'Total Equity', None),
    ('Total liabilities and equity', 'TOTAL LIABILITIES AND EQUITY', [(12, 1), (13, 1)]),
]
A_, LE_ = 6, 14

SAMPLE = ['Sample OpCo A', 'Sample OpCo B', 'Sample HoldCo']
SHORT = ['OpCo A', 'OpCo B', 'HoldCo']
FEE = {'Sample OpCo A': 12000, 'Sample OpCo B': 8000}
LOAN = 150000
# Your account lines: (line, sample account name per company)
IS_MAP = [('Rent', ['Rent Expense', 'Rent & Lease', '']),
          ('Payroll', ['Payroll Expenses', 'Salaries & Wages', 'Officer Salaries'])]
BS_MAP = [('Operating cash', ['Checking', 'Business Checking', 'Main Checking'])]
N_ISMAP, N_BSMAP = 6, 4

# --- sample data: made-up companies, monthly, offset 0 = the period-end month ----------


def sample_rows():
    """[(company, 'IS'|'BS', QuickBooks name, [value at offset 0..MONTHS-1])]"""
    season = [0.93, 0.95, 1.02, 1.0, 1.03, 1.05, 0.97, 0.96, 1.02, 1.04, 1.06, 1.1]
    spec = {
        # base income, monthly growth, cogs %, rent, payroll, other opex, other income
        'Sample OpCo A': (182000, .009, .41, 9500, 38000, 21000, -1400),
        'Sample OpCo B': (124000, .006, .47, 7200, 29000, 13500, -600),
        'Sample HoldCo': (0, 0, 0, 0, 11000, 4200, -650),
    }
    out = []
    for name, (base, g, cg, rent, pay, opex, oth) in spec.items():
        series = {}

        def put(st, label, v):
            series.setdefault((st, label), []).append(v)
        equity = {'Sample OpCo A': 410000, 'Sample OpCo B': 265000, 'Sample HoldCo': 520000}[name]
        loan = {'Sample OpCo A': 240000, 'Sample OpCo B': 95000, 'Sample HoldCo': 0}[name]
        for t in range(MONTHS):                     # oldest to newest
            inc = round(base * (1 + g) ** t * season[t % 12]) if base else sum(FEE.values())
            cogs = round(inc * cg)
            p = round(pay * (1 + .003 * t))
            exp = rent + p + round(opex * (1 + .004 * t)) + FEE.get(name, 0)
            gp, noi = inc - cogs, inc - cogs - exp
            ni = noi + oth
            equity += ni
            vals = [inc, cogs, gp, exp, noi, oth, ni]
            for (_, label, _d), v in zip(IS_LINES, vals):
                put('IS', label, v)
            i = SAMPLE.index(name)
            put('IS', IS_MAP[1][1][i], p)
            if rent:
                put('IS', IS_MAP[0][1][i], rent)
            loan = max(0, loan - 2500)
            dist = round(max(ni, 0) * .6)          # paid out to owners
            equity -= dist
            op = name != 'Sample HoldCo'
            ar = round(inc * 1.15) if op else 0
            oca = round(inc * .3) if op else LOAN + 6000   # HoldCo's loan to OpCo B
            fixed = max(20000, (310000 if op else 40000) - 1500 * t)
            other = 12000 if op else 260000
            ap = round(cogs * .8) + (0 if op else 5200)
            cc = 7400 if op else 1900
            ocl = 18500 + (LOAN if name == 'Sample OpCo B' else 0)
            liab = ap + cc + ocl + loan
            bank = liab + equity - ar - oca - fixed - other   # cash is what's left, so it balances
            ca, cl = bank + ar + oca, ap + cc + ocl
            for (_, label, _d), v in zip(BS_LINES, [bank, ar, oca, ca, fixed, other, ca + fixed + other,
                                                    ap, cc, ocl, cl, loan, liab, equity, liab + equity]):
                put('BS', label, v)
            put('BS', BS_MAP[0][1][i], round(bank * .8))
        out += [(name, st, label, vals[::-1]) for (st, label), vals in series.items()]
    return out


SROWS = sample_rows()
S0, S1 = 6, 6 + len(SROWS) - 1                 # 1-based rows on Sample_Data
D0, D1 = col(4), col(4 + MONTHS - 1)
SKEY = f'Sample_Data!$A${S0}:$A${S1}'
SOFF = f'Sample_Data!${D0}$5:${D1}$5'
SVAL = f'Sample_Data!${D0}${S0}:${D1}${S1}'


class Book:
    """Writes formulas with cached values, and GeniusSheets calls as constants when resolving."""

    def __init__(self, path, cached=None, resolve=None):
        self.wb = xlsxwriter.Workbook(str(path))
        self.cached, self.resolve = cached, resolve
        self.gs_calls = {}          # (sheet, cell) -> (IS|BS, label ref, start ref, end ref, company ref)
        self.fm = {}

    def fmt(self, **kw):
        kw = {'font_name': 'Arial', 'font_size': 10, 'valign': 'vcenter', **kw}
        key = tuple(sorted(kw.items()))
        if key not in self.fm:
            self.fm[key] = self.wb.add_format(kw)
        return self.fm[key]

    def f(self, ws, cell, formula, **kw):
        value = 0
        if self.cached is not None:
            value = self.cached[ws.name].get(cell, '')
        ws.write_formula(cell, formula, self.fmt(**kw), value)

    def gs(self, ws, cell, st, label, start, end, company, **kw):
        """=IF(company blank,"",IF(sample, sample value, GS call)); blank label gives ""."""
        self.gs_calls[(ws.name, cell)] = (st, label, start, end, company)
        a = f'(YEAR(PeriodEnd)-YEAR({end}))*12+MONTH(PeriodEnd)-MONTH({end})'
        b = f'(YEAR(PeriodEnd)-YEAR({start}))*12+MONTH(PeriodEnd)-MONTH({start})'
        sample = (f'SUMPRODUCT(({SKEY}={company}&"|{st}|"&{label})*({SOFF}>={a})*({SOFF}<={b})*{SVAL})')
        call = f'_xldudf_GS_{st}({label},{start},{end},{company})'
        guard = f'OR({company}="",{label}="")'
        if self.cached is None:                     # LibreOffice pass
            v = self.resolve.get((ws.name, cell), 0) if self.resolve else 0
            # A company the add-in can't find is an error in the cell, never a 0.
            ws.write_formula(cell, f'=IF({guard},"",IF(Mode="Sample",{sample},{v}))', self.fmt(**kw))
            return
        # Same storage Excel uses for these calls (cm="1", t="array"), so no "@" appears.
        ws.write_dynamic_array_formula(f'{cell}:{cell}', f'=IF({guard},"",IF(Mode="Sample",{sample},{call}))',
                                       self.fmt(**kw), self.cached[ws.name].get(cell, ''))


GREEN, LIME, PALE, LINE, MUTED = '#083c2f', '#c9f269', '#f0f5f4', '#c1cac8', '#4b5852'
NUM = '#,##0;(#,##0);"-"'
INPUT = dict(bg_color='#FFFFCC', font_color='#0000FF', border=1, border_color=LINE)
HEAD = dict(bold=True, bg_color=GREEN, font_color='#FFFFFF')
DATE = 'mmm d, yyyy'


def build(path, cached=None, resolve=None, setup=None):
    """setup (tests only): mode, period_end, fy_month, companies [(name, label, Y/N)], elims, is_map, bs_map."""
    s = setup or {}
    b = Book(path, cached, resolve)
    wb = b.wb
    wb.set_calc_mode('auto')
    wb.set_properties({'title': 'Holdco consolidation workbook', 'company': 'GeniusSheets',
                       'comments': 'Customizable starting workbook. Opens with sample data.'})
    ws = {n: wb.add_worksheet(n) for n in
          ['Start', 'Setup', 'IS_Consol', 'BS_Consol', 'Trend', 'Eliminations', 'Lines', 'Checks', 'Sample_Data']}
    for w in ws.values():
        w.hide_gridlines(2)
    for name, ref in {'Mode': 'Setup!$C$5', 'PeriodEnd': 'Setup!$C$10', 'MonthStart': 'Setup!$C$11',
                      'QtrStart': 'Setup!$C$12', 'YtdStart': 'Setup!$C$13', 'Tolerance': 'Setup!$C$8',
                      'IssueCount': 'Checks!$C$5'}.items():
        wb.define_name(name, '=' + ref)
    comp = [col(E0 + i) for i in range(N)]

    def title(w, text, last_col=CP):
        w.set_row(0, 26)
        for c in range(last_col + 1):
            w.write_blank(0, c, None, b.fmt(bg_color=GREEN))
        w.write('A1', text, b.fmt(bold=True, font_size=15, font_color='#FFFFFF', bg_color=GREEN))

    def banner(w):
        b.f(w, 'A2', '=IF(Mode="Sample","Sample data, not a real company","Live data for the companies on Setup")'
                     '&" | Period ending "&TEXT(PeriodEnd,"mmm d, yyyy")', bold=True, font_color=GREEN)
        b.f(w, 'A3', '=IF(IssueCount=0,"Checks: all OK","Checks: "&IssueCount&" to review, see the Checks sheet")',
            font_color=MUTED)
        w.conditional_format('A3', {'type': 'formula', 'criteria': '=IssueCount>0',
                                    'format': wb.add_format({'font_color': '#B42318', 'bold': True})})

    def more(w, where):
        b.f(w, 'A4', f'=IF(COUNTIF(Setup!$E$18:$E${17 + N},"?*")>{VISIBLE},"More than {VISIBLE} companies in use: '
                     f'click the + {where} to show every company","")', font_color='#B42318', bold=True)

    def entity_cols(w):
        w.set_column(0, 0, 30)
        w.set_column(1, 1, 30)
        w.set_column(E0, E0 + VISIBLE - 1, 14)
        w.set_column(E0 + VISIBLE, E0 + N - 1, 14, None, {'level': 1, 'hidden': True})
        w.set_column(CE, CE, 14, None, {'collapsed': True})
        w.set_column(CC, CC, 15)
        w.set_column(CP, CP, 11)
        more(w, f'above column {col(CE)}')
        w.write('A5', 'Company name used', b.fmt(font_color=MUTED, font_size=8))
        for i, c in enumerate(comp):
            b.f(w, f'{c}5', f'=Setup!$E${18 + i}', font_color=MUTED, font_size=8, align='right')

    def page(w, landscape=True):
        if landscape:
            w.set_landscape()
        w.fit_to_pages(1, 0)
        w.set_footer(f'&L&8{FOOT}&R&8Page &P of &N')

    def heads(w, row, extra):
        """Company labels and the total columns on 1-based row."""
        for i, c in enumerate(comp):
            b.f(w, f'{c}{row}', f'=Setup!$F${18 + i}', **HEAD, align='right')
        for c, t in extra:
            w.write(f'{col(c)}{row}', t, b.fmt(**HEAD, align='right'))

    # ---- Setup ----------------------------------------------------------------------
    w = ws['Setup']
    title(w, 'Setup', 6)
    w.write('A2', 'Edit the yellow cells only. Everything else calculates.', b.fmt(font_color=MUTED))
    w.set_column('A:A', 24)
    w.set_column('B:B', 42)
    w.set_column('C:C', 22)
    w.set_column('D:D', 12)
    w.set_column('E:F', 26)
    w.set_column('G:G', 30)
    w.merge_range('A4:C4', 'Report settings', b.fmt(**HEAD))
    pe = s.get('period_end', dt.date(2026, 11, 30))
    for r, (lab, note, val, kw) in enumerate([
        ('Mode', 'Sample = example data. Live = your books.', s.get('mode', 'Sample'), {}),
        ('Period end', 'Any date in the month to report', pe, {'num_format': DATE}),
        ('Fiscal year starts in month', '1 = January, 7 = July', s.get('fy_month', 1), {}),
        ('Check tolerance ($)', 'Differences up to this are ignored', 1, {}),
    ], start=5):
        w.write(f'A{r}', lab, b.fmt())
        w.write(f'B{r}', note, b.fmt(font_color=MUTED))
        fm = b.fmt(**INPUT, align='right', **kw)
        w.write_datetime(f'C{r}', dt.datetime(val.year, val.month, val.day), fm) if isinstance(val, dt.date) \
            else w.write(f'C{r}', val, fm)
    w.data_validation('C5', {'validate': 'list', 'source': ['Sample', 'Live']})
    w.data_validation('C6', {'validate': 'date', 'criteria': '>', 'value': dt.date(2000, 1, 1)})
    w.data_validation('C7', {'validate': 'integer', 'criteria': 'between', 'minimum': 1, 'maximum': 12})
    w.write('A9', 'Dates used in the reports', b.fmt(bold=True, font_color=GREEN))
    for r, lab, fx in [
        (10, 'Period end', '=EOMONTH(C6,0)'),
        (11, 'Month from', '=DATE(YEAR(C10),MONTH(C10),1)'),
        (12, 'Quarter from', '=EDATE(C13,3*INT(((YEAR(C10)-YEAR(C13))*12+MONTH(C10)-MONTH(C13))/3))'),
        (13, 'Year to date from', '=DATE(YEAR(C10)-IF(MONTH(C10)<C7,1,0),C7,1)'),
    ]:
        w.write(f'A{r}', lab, b.fmt())
        b.f(w, f'C{r}', fx, num_format=DATE, align='right')
    w.write('A15', 'Companies (up to 10)', b.fmt(bold=True, font_color=GREEN))
    w.write('A16', 'Type each company name, or its nickname, exactly as GeniusSheets lists it. '
                   'Example: Sample OpCo A | OpCo A | Y. This table is used when Mode is Live.', b.fmt(font_color=MUTED))
    for c, t in enumerate(['#', 'Company name in GeniusSheets', 'Short label', 'Include Y/N',
                           'Used in reports', 'Column heading', 'Status']):
        w.write(16, c, t, b.fmt(**HEAD))
    comps = s.get('companies', [])
    for i in range(N):
        r = 18 + i
        nm, lb, inc = comps[i] if i < len(comps) else ('', '', 'Y')
        w.write(f'A{r}', i + 1, b.fmt(align='left'))
        w.write(f'B{r}', nm, b.fmt(**INPUT))
        w.write(f'C{r}', lb, b.fmt(**INPUT))
        w.write(f'D{r}', inc, b.fmt(**INPUT, align='center'))
        sn, sl = (SAMPLE[i], SHORT[i]) if i < 3 else ('', '')
        # Returns "", never 0: a blank company makes a call read the active company.
        b.f(w, f'E{r}', f'=IF(Mode="Sample","{sn}",IF(AND(TRIM(B{r})<>"",UPPER(TRIM(D{r}))="Y"),TRIM(B{r}),""))')
        b.f(w, f'F{r}', f'=IF(E{r}="","",IF(Mode="Sample","{sl}",IF(TRIM(C{r})="",E{r},C{r})))')
        b.f(w, f'G{r}', f'=IF(E{r}="",IF(AND(Mode<>"Sample",TRIM(B{r})<>""),"Left out",""),'
                        f'IF(COUNTIF($E$18:$E${17 + N},E{r})>1,"Duplicate, counted twice","In the reports"))')
    w.data_validation(f'D18:D{17 + N}', {'validate': 'list', 'source': ['Y', 'N']})
    page(w)

    # ---- Eliminations ---------------------------------------------------------------
    w = ws['Eliminations']
    title(w, 'Eliminations', 13)
    banner(w)
    w.write('A4', 'One row per line affected. Enter the monthly amount for P&L lines, or the balance for balance sheet lines, '
                  'signed the way it should change the report (usually negative).', b.fmt(font_color=MUTED))
    w.write('A5', 'From and To are months. Leave To blank if it is still running. Rows marked Sample are ignored in Live mode. '
                  'Totals such as gross profit follow from the lines you enter.', b.fmt(font_color=MUTED))
    EL0, EL1 = 8, 57
    for c, (t, wd) in enumerate([('Used in', 10), ('Description', 34), ('Company from', 18), ('Company to', 18),
                                 ('Report line', 24), ('Amount', 13), ('From', 13), ('To', 13),
                                 ('Month', 13), ('Quarter to date', 14), ('Year to date', 14), ('Balance at period end', 19),
                                 ('Check', 18)]):
        w.set_column(c, c, wd)
        w.write(6, c, t, b.fmt(**HEAD, **({'align': 'right'} if c in (5, 8, 9, 10, 11) else {'align': 'left', 'indent': int(c > 5)})))
    first = dt.date(2020, 1, 1)
    fee = sum(FEE.values())
    default = [
        ('Sample', 'Management fee income', 'OpCo A, OpCo B', 'HoldCo', 'Total income', -fee, first, None),
        ('Sample', 'Management fee expense', 'OpCo A, OpCo B', 'HoldCo', 'Operating expenses', -fee, first, None),
        ('Sample', 'Loan due from OpCo B', 'HoldCo', 'OpCo B', 'Other current assets', -LOAN, first, None),
        ('Sample', 'Loan due to HoldCo', 'OpCo B', 'HoldCo', 'Other current liabilities', -LOAN, first, None),
    ]
    rows = s.get('elims', default)
    leaf_is = [l for l, _, d in IS_LINES if d is None]
    leaf_bs = [l for l, _, d in BS_LINES if d is None]
    idx = lambda x: f'(YEAR({x})*12+MONTH({x}))'  # noqa: E731
    for r in range(EL0, EL1 + 1):
        row = rows[r - EL0] if r - EL0 < len(rows) else ('Live', '', '', '', '', None, None, None)
        for c, v in enumerate(row):
            fm = b.fmt(**INPUT, **({'num_format': NUM} if c == 5 else {'num_format': 'mmm yyyy', 'align': 'left', 'indent': 1} if c > 5 else {}))
            if v is None or v == '':
                w.write_blank(r - 1, c, None, fm)
            elif isinstance(v, dt.date):
                w.write_datetime(r - 1, c, dt.datetime(v.year, v.month, v.day), fm)
            else:
                w.write(r - 1, c, v, fm)
        is_line = 'OR(' + ','.join(f'$E{r}="{l}"' for l in leaf_is) + ')'
        bs_line = 'OR(' + ','.join(f'$E{r}="{l}"' for l in leaf_bs) + ')'
        on = f'OR($A{r}="",$A{r}<>Mode,$F{r}="",$G{r}="")'
        to = f'IF($H{r}="",999999,{idx(f"$H{r}")})'
        for c, st in (('I', 'MonthStart'), ('J', 'QtrStart'), ('K', 'YtdStart')):
            b.f(w, f'{c}{r}', f'=IF({on},0,IF({is_line},$F{r}*MAX(0,MIN({to},{idx("PeriodEnd")})'
                              f'-MAX({idx(f"$G{r}")},{idx(st)})+1),0))', num_format=NUM)
        b.f(w, f'L{r}', f'=IF({on},0,IF({bs_line},IF(AND({idx(f"$G{r}")}<={idx("PeriodEnd")},{to}>={idx("PeriodEnd")}),'
                        f'$F{r},0),0))', num_format=NUM)
        b.f(w, f'M{r}', f'=IF($F{r}="","",IF(NOT(OR({is_line},{bs_line})),"Pick a line",IF($G{r}="","Add a From month",'
                        f'IF(AND($A{r}<>"Sample",$A{r}<>"Live"),"Pick Sample or Live","OK"))))', font_color=MUTED, align='left', indent=1)
    w.data_validation(f'A{EL0}:A{EL1}', {'validate': 'list', 'source': ['Live', 'Sample']})
    # Subtotals aren't offered: eliminating one directly would stop the column adding up.
    w.data_validation(f'E{EL0}:E{EL1}', {'validate': 'list', 'source': '=Checks!$R$6:$R$%d' % (5 + len(leaf_is + leaf_bs)),
                                         'error_message': 'Pick a line from the list. Totals are worked out for you.'})
    w.freeze_panes(7, 0)
    page(w)
    er = lambda c: f'Eliminations!${c}${EL0}:${c}${EL1}'  # noqa: E731

    def derived(lines, k, c, top):
        return '=' + ''.join(('+' if sg > 0 else '-') + f'{c}{top + i}' for i, sg in lines[k][2]).lstrip('+')

    def money(k, lines):
        kw = {'num_format': NUM}
        if lines[k][2]:
            kw.update(bold=True, top=1, top_color=LINE, bg_color=PALE)
        return kw

    # ---- IS_Consol ------------------------------------------------------------------
    w = ws['IS_Consol']
    title(w, 'Consolidated income statement')
    banner(w)
    entity_cols(w)
    IST = {}
    for bi, (name, st, ecol) in enumerate([('Month', 'MonthStart', 'I'), ('Quarter to date', 'QtrStart', 'J'),
                                           ('Year to date', 'YtdStart', 'K')]):
        h = 7 + bi * 11
        w.write(f'A{h}', name + ', from', b.fmt(bold=True, font_color=GREEN))
        b.f(w, f'B{h}', f'={st}', num_format=DATE, align='left')
        w.write(f'A{h + 1}', 'Through', b.fmt(**HEAD))
        b.f(w, f'B{h + 1}', '=PeriodEnd', num_format=DATE, **HEAD, align='left')
        heads(w, h + 1, [(CE, 'Eliminations'), (CC, 'Consolidated'), (CP, '% of income')])
        top = IST[name] = h + 2
        for k, (lab, qb, d) in enumerate(IS_LINES):
            r = top + k
            kw = money(k, IS_LINES)
            tx = {x: v for x, v in kw.items() if x != 'num_format'}
            w.write(f'A{r}', lab, b.fmt(**tx))
            w.write(f'B{r}', qb, b.fmt(**{**tx, 'bold': False}, font_color=MUTED, font_size=8))
            for c in comp:
                b.gs(w, f'{c}{r}', 'IS', f'$B{r}', f'$B${h}', f'$B${h + 1}', f'{c}$5', **kw)
            ce, cc = col(CE), col(CC)
            b.f(w, f'{ce}{r}', derived(IS_LINES, k, ce, top) if d else f'=SUMIFS({er(ecol)},{er("E")},$A{r})', **kw)
            b.f(w, f'{cc}{r}', f'=SUM({comp[0]}{r}:{ce}{r})', **{**kw, 'bold': True})
            b.f(w, f'{col(CP)}{r}', f'=IF(N({cc}${top})=0,"",{cc}{r}/{cc}${top})', **{**kw, 'num_format': '0.0%;(0.0%);"-"'})
    w.write('A40', 'Company columns are read from QuickBooks report totals. To see transactions, add the account on Lines and drill down from there.',
            b.fmt(font_color=MUTED, font_size=8))
    w.freeze_panes(5, 2)
    page(w)

    # ---- BS_Consol ------------------------------------------------------------------
    w = ws['BS_Consol']
    title(w, 'Consolidated balance sheet')
    banner(w)
    entity_cols(w)
    # The balance is as of the end date; the start date only sets how far back drill-down looks.
    w.write('A6', 'Month from', b.fmt(font_color=MUTED, font_size=8))
    b.f(w, 'B6', '=MonthStart', num_format=DATE, align='left', font_color=MUTED, font_size=8)
    w.write('A7', 'As of', b.fmt(**HEAD))
    b.f(w, 'B7', '=PeriodEnd', num_format=DATE, **HEAD, align='left')
    heads(w, 7, [(CE, 'Eliminations'), (CC, 'Consolidated')])
    BT = 8
    for k, (lab, qb, d) in enumerate(BS_LINES):
        r = BT + k
        kw = money(k, BS_LINES)
        tx = {x: v for x, v in kw.items() if x != 'num_format'}
        w.write(f'A{r}', lab, b.fmt(**tx))
        w.write(f'B{r}', qb, b.fmt(**{**tx, 'bold': False}, font_color=MUTED, font_size=8))
        for c in comp:
            b.gs(w, f'{c}{r}', 'BS', f'$B{r}', '$B$6', '$B$7', f'{c}$5', **kw)
        ce, cc = col(CE), col(CC)
        b.f(w, f'{ce}{r}', derived(BS_LINES, k, ce, BT) if d else f'=SUMIFS({er("L")},{er("E")},$A{r})', **kw)
        b.f(w, f'{cc}{r}', f'=SUM({comp[0]}{r}:{ce}{r})', **{**kw, 'bold': True})
    BC = BT + len(BS_LINES) + 1
    w.write(f'A{BC}', 'Check: assets less liabilities and equity', b.fmt(italic=True, font_color=MUTED, font_size=9))
    for c in comp + [col(CE), col(CC)]:
        test = f'{c}5=""' if c in comp else 'FALSE'
        b.f(w, f'{c}{BC}', f'=IF({test},"",ROUND({c}{BT + A_}-{c}{BT + LE_},2))', num_format='#,##0.00;(#,##0.00);0',
            italic=True, font_color=MUTED)
    w.conditional_format(f'{comp[0]}{BC}:{col(CC)}{BC}', {
        'type': 'formula', 'criteria': f'=AND(ISNUMBER({comp[0]}{BC}),ABS(N({comp[0]}{BC}))>Tolerance)',
        'format': wb.add_format({'bg_color': '#FEE4E2', 'font_color': '#B42318', 'bold': True})})
    w.set_column(0, 0, 38)
    w.freeze_panes(7, 2)
    page(w)

    # ---- Trend ----------------------------------------------------------------------
    w = ws['Trend']
    title(w, 'Consolidated 12-month trend', 14)
    banner(w)
    w.set_column(0, 0, 30)
    w.set_column(1, 1, 16)
    w.set_column(2, 14, 11.5)
    more(w, 'signs left of the Eliminations rows')
    mc = [col(2 + m) for m in range(12)]
    w.write('A5', 'Month from', b.fmt(font_color=MUTED, font_size=8))
    w.write('A6', 'Consolidated', b.fmt(**HEAD))
    w.write('B6', '', b.fmt(**HEAD))
    for m, c in enumerate(mc):
        b.f(w, f'{c}5', f'=EDATE(MonthStart,{m - 11})', num_format='m/d/yy', font_color=MUTED, font_size=8, align='right')
        b.f(w, f'{c}6', f'=EOMONTH({c}5,0)', num_format='mmm yy', **HEAD, align='right')
    w.write('O6', '12 months', b.fmt(**HEAD, align='right'))
    TB = {}
    trend = [('Total income', 'Total Income', 'Total income'),
             ('Gross profit', 'Gross Profit', None), ('Net income', 'Net Income', None)]
    sign = {'Total income': {'Total income': 1}, 'Gross profit': {'Total income': 1, 'Cost of goods sold': -1},
            'Net income': {'Total income': 1, 'Cost of goods sold': -1, 'Operating expenses': -1, 'Net other income': 1}}
    for j, (lab, qb, _) in enumerate(trend):
        h = 29 + j * (N + 3)
        TB[lab] = h
        w.write(f'A{h}', lab + ' by company', b.fmt(**HEAD))
        w.write(f'B{h}', qb, b.fmt(**HEAD))
        for c in mc:
            b.f(w, f'{c}{h}', f'={c}$6', num_format='mmm yy', **HEAD, align='right')
        for i in range(N):
            r = h + 1 + i
            b.f(w, f'A{r}', f'=Setup!$E${18 + i}')
            b.f(w, f'B{r}', f'=Setup!$F${18 + i}', font_color=MUTED)
            for c in mc:
                b.gs(w, f'{c}{r}', 'IS', f'$B${h}', f'{c}$5', f'{c}$6', f'$A{r}', num_format=NUM)
            if i >= VISIBLE:
                w.set_row(r - 1, None, None, {'level': 1, 'hidden': True})
        r = h + N + 1
        w.set_row(r - 1, None, None, {'collapsed': True})
        w.write(f'A{r}', 'Eliminations', b.fmt(italic=True))
        for c in mc:
            parts = '+'.join(
                f'{sg}*SUMPRODUCT(({er("E")}="{line}")*({er("A")}=Mode)*({er("G")}<>"")*({er("G")}<={c}$6)'
                f'*(({er("H")}="")+({er("H")}>={c}$5)>0)*{er("F")})' for line, sg in sign[lab].items())
            b.f(w, f'{c}{r}', '=' + parts.replace('+-', '-'), num_format=NUM, italic=True)
        o = 7 + j
        w.write(f'A{o}', lab, b.fmt(bold=True))
        for c in mc:
            b.f(w, f'{c}{o}', f'=SUM({c}{h + 1}:{c}{r})', num_format=NUM, bold=True)
        b.f(w, f'O{o}', f'=SUM(C{o}:N{o})', num_format=NUM, bold=True)
    if s.get('chart', True):    # Excel on the web can't insert sheets that hold a chart, so the add-in draws its own
        ch = wb.add_chart({'type': 'line'})
        for j, colr in enumerate([GREEN, '#5B9A3C', '#D97706']):
            ch.add_series({'name': f'=Trend!$A${7 + j}', 'categories': '=Trend!$C$6:$N$6', 'values': f'=Trend!$C${7 + j}:$N${7 + j}',
                           'line': {'color': colr, 'width': 2.25}})
        ch.set_title({'name': 'Consolidated, by month', 'name_font': {'name': 'Arial', 'size': 12}, 'overlay': False})
        ch.set_x_axis({'num_format': 'mmm yy', 'text_axis': True, 'num_font': {'name': 'Arial'}, 'label_position': 'low'})
        ch.set_y_axis({'num_format': '#,##0', 'major_gridlines': {'visible': True, 'line': {'color': LINE}}, 'num_font': {'name': 'Arial'}})
        ch.set_legend({'position': 'bottom'})
        ch.set_size({'width': 1120, 'height': 330})
        w.insert_chart('A11', ch, {'x_offset': 5, 'y_offset': 5})
    w.freeze_panes(6, 2)
    page(w)

    # ---- Lines ----------------------------------------------------------------------
    w = ws['Lines']
    title(w, 'Your account lines (optional)', E0 + N)
    banner(w)
    entity_cols(w)
    w.set_column(CE, CE, 15, None, {'collapsed': True})
    w.write('A6', 'Compare one line across companies whose account names differ. For each company, type the account name exactly '
                  'as QuickBooks shows it.', b.fmt(font_color=MUTED))
    w.write('A7', 'These lines are extra detail before eliminations. They are not added into the income statement or balance sheet.',
            b.fmt(font_color=MUTED))
    ML = N_ISMAP + N_BSMAP
    kinds = ['IS'] * N_ISMAP + ['BS'] * N_BSMAP
    user = s.get('is_map', []) + [('', [])] * (N_ISMAP - len(s.get('is_map', []))) + \
        s.get('bs_map', []) + [('', [])] * (N_BSMAP - len(s.get('bs_map', [])))
    smp = IS_MAP + [('', [])] * (N_ISMAP - len(IS_MAP)) + BS_MAP + [('', [])] * (N_BSMAP - len(BS_MAP))

    def grid(h, name, sub):
        w.write(f'A{h}', name, b.fmt(**HEAD))
        w.write(f'B{h}', sub, b.fmt(**HEAD))
        heads(w, h, [])
        return h + 1
    M0 = grid(9, 'Your entries (Live mode)', 'Statement')
    U0 = grid(M0 + ML + 1, 'Account names in use', 'Statement')
    tops = {}
    row = U0 + ML + 1
    for name, st in (('Month', 'MonthStart'), ('Year to date', 'YtdStart'), ('Last 24 months', None)):
        w.write(f'A{row}', name + ', from', b.fmt(bold=True, font_color=GREEN))
        b.f(w, f'B{row}', f'={st}' if st else '=EDATE(MonthStart,-23)', num_format=DATE, align='left')
        t = grid(row + 1, name + ', P&L lines', '')
        b.f(w, f'B{row + 1}', '=PeriodEnd', num_format=DATE, **HEAD, align='left')
        w.write(f'{col(CE)}{row + 1}', 'Total', b.fmt(**HEAD, align='right'))
        tops[name] = (row, t)
        row = t + N_ISMAP + 1
    bs_h = row
    bs_t = grid(bs_h, 'Balance sheet lines, as of', '')
    w.write(f'A{bs_h - 1}', 'Month from', b.fmt(font_color=MUTED, font_size=8))
    b.f(w, f'B{bs_h - 1}', '=MonthStart', num_format=DATE, align='left', font_color=MUTED, font_size=8)
    b.f(w, f'B{bs_h}', '=PeriodEnd', num_format=DATE, **HEAD, align='left')
    w.write(f'{col(CE)}{bs_h}', 'Total', b.fmt(**HEAD, align='right'))
    st_t = grid(bs_t + N_BSMAP + 1, 'Account name check', '')
    for i in range(ML):
        lab, names = user[i]
        w.write(f'A{M0 + i}', lab, b.fmt(**INPUT))
        w.write(f'B{M0 + i}', 'P&L' if kinds[i] == 'IS' else 'Balance sheet', b.fmt(font_color=MUTED))
        b.f(w, f'A{U0 + i}', f'=IF(Mode="Sample","{smp[i][0]}",TRIM(A{M0 + i}))')
        w.write(f'B{U0 + i}', 'P&L' if kinds[i] == 'IS' else 'Balance sheet', b.fmt(font_color=MUTED))
        b.f(w, f'A{st_t + i}', f'=A{U0 + i}')
        for j, c in enumerate(comp):
            w.write(f'{c}{M0 + i}', names[j] if j < len(names) else '', b.fmt(**INPUT, font_size=9))
            sv = smp[i][1][j] if j < len(smp[i][1]) else ''
            b.f(w, f'{c}{U0 + i}', f'=IF({c}$5="","",IF(Mode="Sample","{sv}",TRIM({c}{M0 + i})))', font_size=9, align='right')
    for name, (h, t) in tops.items():
        for i in range(N_ISMAP):
            b.f(w, f'A{t + i}', f'=A{U0 + i}')
            for c in comp:
                b.gs(w, f'{c}{t + i}', 'IS', f'{c}${U0 + i}', f'$B${h}', f'$B${h + 1}', f'{c}$5', num_format=NUM)
            b.f(w, f'{col(CE)}{t + i}', f'=IF(A{t + i}="","",SUM({comp[0]}{t + i}:{comp[-1]}{t + i}))', num_format=NUM, bold=True)
    for i in range(N_BSMAP):
        u = U0 + N_ISMAP + i
        b.f(w, f'A{bs_t + i}', f'=A{u}')
        for c in comp:
            b.gs(w, f'{c}{bs_t + i}', 'BS', f'{c}${u}', f'$B${bs_h - 1}', f'$B${bs_h}', f'{c}$5', num_format=NUM)
        b.f(w, f'{col(CE)}{bs_t + i}', f'=IF(A{bs_t + i}="","",SUM({comp[0]}{bs_t + i}:{comp[-1]}{bs_t + i}))', num_format=NUM, bold=True)
    for i in range(ML):
        for c in comp:
            src = f'{c}{tops["Last 24 months"][1] + i}' if i < N_ISMAP else f'{c}{bs_t + i - N_ISMAP}'
            b.f(w, f'{c}{st_t + i}', f'=IF({c}{U0 + i}="","",IF(ISERROR({src}),"Error",IF({src}=0,"Check name","OK")))',
                font_size=9, align='right')
    bad = wb.add_format({'bg_color': '#FEE4E2', 'font_color': '#B42318', 'bold': True})
    lines_stat = f'{comp[0]}{st_t}:{comp[-1]}{st_t + ML - 1}'
    for t in ('Check name', 'Error'):
        w.conditional_format(lines_stat, {'type': 'cell', 'criteria': '==', 'value': f'"{t}"', 'format': bad})
    w.write(f'A{st_t + ML}', 'Check name means nothing was found: no P&L activity in 24 months, or a zero balance. '
                             'A misspelled account shows 0, so compare the spelling with QuickBooks.', b.fmt(font_color=MUTED, font_size=8))
    w.freeze_panes(5, 1)
    page(w)

    # ---- Checks ---------------------------------------------------------------------
    w = ws['Checks']
    title(w, 'Checks', CC)
    w.set_column(0, 0, 58)
    w.set_column(1, 1, 24)
    w.set_column(E0, E0 + VISIBLE - 1, 14)
    w.set_column(E0 + VISIBLE, E0 + N - 1, 14, None, {'level': 1, 'hidden': True})
    w.set_column(CE, CE, 14, None, {'collapsed': True})
    w.set_column(17, 17, 24, None, {'hidden': True})
    b.f(w, 'A2', '=IF(Mode="Sample","Sample data, not a real company","Live data")&" | Period ending "&TEXT(PeriodEnd,"mmm d, yyyy")',
        bold=True, font_color=GREEN)
    w.write('A3', 'QuickBooks totals are added up and compared with each other. A Review usually means a total has a different '
                  'name in that company.', b.fmt(font_color=MUTED))
    more(w, f'above column {col(CE)}')
    w.write('A5', 'Items to review', b.fmt(bold=True))
    for i, l in enumerate(leaf_is + leaf_bs):
        w.write(5 + i, 17, l, b.fmt())
    w.write('A7', 'By company', b.fmt(**HEAD))
    w.write('B7', '', b.fmt(**HEAD))
    heads(w, 7, [])
    tests = []

    def tie(lines, k, tops_, sheet, c):
        return '+'.join('ABS(' + ''.join(('+' if sg > 0 else '-') + f'{sheet}!{c}{t + i}' for i, sg in lines[k][2]).lstrip('+')
                        + f'-{sheet}!{c}{t + k})' for t in tops_)
    for k, text in ((2, 'Income less cost of goods sold = gross profit'), (4, 'Gross profit less expenses = net operating income'),
                    (6, 'Net operating income plus other = net income')):
        tests.append((text, lambda c, k=k: tie(IS_LINES, k, IST.values(), 'IS_Consol', c)))
    for k, text in ((3, 'Current asset lines = total current assets'), (6, 'Asset lines = total assets'),
                    (10, 'Current liability lines = total current liabilities'), (12, 'Liability lines = total liabilities'),
                    (14, 'Liabilities plus equity = total liabilities and equity')):
        tests.append((text, lambda c, k=k: tie(BS_LINES, k, [BT], 'BS_Consol', c)))
    tests.append(('Assets = liabilities and equity', lambda c: f'ABS(BS_Consol!{c}{BT + A_}-BS_Consol!{c}{BT + LE_})'))
    r = 8
    for text, fx in tests:
        w.write(f'A{r}', text, b.fmt())
        for c in comp:
            x = fx(c)
            b.f(w, f'{c}{r}', f'=IF({c}$7="","",IF(ISERROR({x}),"Error",IF({x}<=Tolerance,"OK","Review")))', align='right')
        r += 1
    w.write(f'A{r}', 'Data found for this company', b.fmt())
    for c in comp:
        x = f'ABS(IS_Consol!{c}{IST["Year to date"]})+ABS(IS_Consol!{c}{IST["Year to date"] + 3})+ABS(BS_Consol!{c}{BT + A_})'
        b.f(w, f'{c}{r}', f'=IF({c}$7="","",IF(ISERROR({x}),"Error",IF({x}=0,"No data","OK")))', align='right')
    r += 1
    w.write(f'A{r}', 'Company listed once', b.fmt())
    for i, c in enumerate(comp):
        b.f(w, f'{c}{r}', f'=IF({c}$7="","",IF(COUNTIF(Setup!$E$18:$E${17 + N},Setup!$E${18 + i})>1,"Duplicate","OK"))', align='right')
    ent_last = r
    r += 2
    w.write(f'A{r}', 'Whole workbook', b.fmt(**HEAD))
    w.write(f'B{r}', '', b.fmt(**HEAD))
    w.write(f'C{r}', 'Result', b.fmt(**HEAD, align='right'))
    g0 = r + 1
    ce, cc = col(CE), col(CC)
    glob = [
        ('At least one company is in use', f'IF(COUNTIF(Setup!$E$18:$E${17 + N},"?*")=0,"Review","OK")'),
        ('P&L eliminations net to zero in every period', 'IF(' + '+'.join(f'ABS(IS_Consol!{ce}{t + 6})' for t in IST.values()) + '<=Tolerance,"OK","Review")'),
        ('Balance sheet eliminations balance', f'IF(ABS(BS_Consol!{ce}{BC})<=Tolerance,"OK","Review")'),
        ('Consolidated balance sheet balances', f'IF(ISERROR(BS_Consol!{cc}{BC}),"Error",IF(ABS(BS_Consol!{cc}{BC})<=Tolerance,"OK","Review"))'),
        ('Trend matches the income statement for the month',
         'IF(ISERROR(Trend!N9),"Error",IF(' + '+'.join(f'ABS(Trend!N{7 + j}-IS_Consol!{cc}{IST["Month"] + k})' for j, k in enumerate((0, 2, 6)))
         + '<=Tolerance,"OK","Review"))'),
        ('Every elimination row is complete', f'IF(COUNTA({er("F")})=COUNTIF({er("M")},"OK"),"OK","Review")'),
        ('Account names on Lines were found', f'IF(COUNTIF(Lines!{lines_stat},"Check name")+COUNTIF(Lines!{lines_stat},"Error")=0,"OK","Review")'),
        ('Period has started', 'IF(MonthStart>TODAY(),"Review","OK")'),
    ]
    for i, (text, fx) in enumerate(glob):
        w.write(f'A{g0 + i}', text, b.fmt())
        b.f(w, f'C{g0 + i}', '=' + fx, align='right')
    g1 = g0 + len(glob) - 1
    zones = [f'${comp[0]}$8:${comp[-1]}${ent_last}', f'$C${g0}:$C${g1}']
    b.f(w, 'C5', '=' + '+'.join(f'COUNTIF({z},"?*")-COUNTIF({z},"OK")' for z in zones), bold=True, align='right')
    for z in zones:
        z = z.replace('$', '')
        w.conditional_format(z, {'type': 'cell', 'criteria': '==', 'value': '"OK"',
                                 'format': wb.add_format({'font_color': '#067647'})})
        tl = z.split(':')[0]
        w.conditional_format(z, {'type': 'formula', 'criteria': f'=AND({tl}<>"",{tl}<>"OK")', 'format': bad})
    w.freeze_panes(7, 1)
    page(w)

    # ---- Sample_Data ----------------------------------------------------------------
    w = ws['Sample_Data']
    title(w, 'Sample data, not a real company', 14)
    w.write('A2', 'Made-up numbers used when Mode is Sample. Column E is the period-end month, F the month before, and so on.', b.fmt(font_color=MUTED))
    w.write('A3', 'HoldCo charges the OpCos a management fee and has a loan to OpCo B. The Eliminations sheet removes both.', b.fmt(font_color=MUTED))
    for c, t in enumerate(['Key', 'Company', 'Statement', 'QuickBooks name']):
        w.write(4, c, t, b.fmt(**HEAD))
    for m in range(MONTHS):
        w.write(4, 4 + m, m, b.fmt(**HEAD, align='right'))
    for i, (n, st, lab, vals) in enumerate(SROWS):
        r = S0 - 1 + i
        for c, v in enumerate([f'{n}|{st}|{lab}', n, st, lab]):
            w.write(r, c, v, b.fmt())
        for m, v in enumerate(vals):
            w.write(r, 4 + m, v, b.fmt(num_format=NUM))
    w.set_column(0, 0, 46)
    w.set_column(1, 1, 16)
    w.set_column(2, 2, 10)
    w.set_column(3, 3, 32)
    w.set_column(4, 4 + MONTHS - 1, 10)
    w.freeze_panes(5, 4)

    # ---- Start ----------------------------------------------------------------------
    w = ws['Start']
    title(w, 'Holdco consolidation workbook', 2)
    w.set_column(0, 0, 26)
    w.set_column(1, 1, 92)
    w.set_column(2, 2, 4)
    txt = b.fmt(text_wrap=True, valign='top')
    b.f(w, 'A2', '=IF(Mode="Sample","You are looking at sample data, not a real company","Live mode is on")', bold=True, font_color=GREEN)
    b.f(w, 'A3', '=IF(IssueCount=0,"Checks: all OK","Checks: "&IssueCount&" to review, see the Checks sheet")', font_color=MUTED)

    def section(r, name, items):
        w.write(f'A{r}', name, b.fmt(**HEAD))
        w.write(f'B{r}', '', b.fmt(**HEAD))
        for i, (a, t) in enumerate(items, 1):
            if a in ws and a != 'Start':
                w.write_url(f'A{r + i}', f"internal:'{a}'!A1", b.fmt(font_color=GREEN, underline=1, valign='top'), a)
            else:
                w.write(f'A{r + i}', a, b.fmt(bold=True, valign='top'))
            w.write(f'B{r + i}', t, txt)
            w.set_row(r + i - 1, 15 * (1 + len(t) // 98) + 3)
        return r + len(items) + 2
    r = section(5, 'What this is', [
        ('Purpose', 'A customizable starting workbook that adds up to 10 QuickBooks Online companies into one income statement and balance '
                    'sheet, with a column for intercompany eliminations. Change the layout, add tabs, keep your own format.'),
        ('Books supported', 'QuickBooks Online. Xero uses different names for its report totals, so it is not supported in this version.'),
    ])
    r = section(r, 'Use it with your own books', [
        ('1. Connect', 'Install GeniusSheets for Excel from geniussheets.us, sign in, and connect each QuickBooks company.'),
        ('2. List companies', 'On Setup, type each company name as GeniusSheets lists it, set the period end, then change Mode to Live.'),
        ('3. Check', 'Open Checks. Every item should say OK. Then add your own intercompany entries on Eliminations.'),
        ('Trial limit', 'A free trial includes 2 connected companies. For more, ask at geniussheets.us/#setup.'),
    ])
    r = section(r, 'Sheets', [
        ('Setup', 'Mode, period, fiscal year and company list. Yellow cells are yours to edit.'),
        ('IS_Consol', 'Income statement for the month, quarter to date and year to date.'),
        ('BS_Consol', 'Balance sheet at the period end, with a balance check under each column.'),
        ('Trend', 'Income, gross profit and net income for 12 months.'),
        ('Eliminations', 'Intercompany entries. You enter these; nothing is eliminated automatically.'),
        ('Lines', 'Optional. Compare one account line across companies that name it differently.'),
        ('Checks', 'Shows where totals do not add up or an account name was not found.'),
        ('Sample_Data', 'The made-up numbers behind Sample mode.'),
    ])
    r = section(r, 'Good to know', [
        ('Numbers', 'Company columns read QuickBooks report totals on the accrual basis, kept near real-time. Consolidated = companies plus eliminations.'),
        ('Investment in subsidiaries', 'If a holding company carries its subsidiaries as an asset, eliminate that yourself: Other assets against Equity.'),
        ('Currency', 'Amounts are added as they are. Companies that report in different currencies are not converted.'),
        ('If cells show #NAME?', 'GeniusSheets is not installed or not loaded yet. Open it from the Home tab, sign in, then recalculate.'),
        ('Want help?', 'We set up your first report for free in your own format: geniussheets.us/#setup'),
    ])
    w.write(f'A{r}', FOOT, b.fmt(font_color=MUTED, font_size=8))
    page(w, False)

    ws['Start'].activate()
    wb.close()
    return b


def recalc(path):
    """{sheet: {cell: value}} as LibreOffice calculates path. Dates come back as serials, errors as text."""
    with tempfile.TemporaryDirectory() as d:
        # LibreOffice trusts the values stored in files that look Excel-made; make it calculate.
        user = Path(d) / 'profile' / 'user'
        user.mkdir(parents=True)
        (user / 'registrymodifications.xcu').write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n<oor:items xmlns:oor="http://openoffice.org/2001/registry" '
            'xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            '<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="OOXMLRecalcMode" oor:op="fuse">'
            '<value>0</value></prop></item></oor:items>')
        subprocess.run(['soffice', '--headless', f'-env:UserInstallation=file://{d}/profile', '--convert-to', 'xlsx:Calc MS Excel 2007 XML',
                        '--outdir', d, str(path)], check=True, capture_output=True, timeout=240)
        wb = openpyxl.load_workbook(Path(d) / Path(path).name, data_only=True)
    out = {}
    for w in wb:
        vals = out[w.title] = {}
        for row in w.iter_rows():
            for c in row:
                v = c.value
                if isinstance(v, dt.datetime):
                    v = (v - dt.datetime(1899, 12, 30)).days
                if v is not None:
                    vals[c.coordinate] = v
    return out


def ship(path=OUT, setup=None):
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d) / 'calc.xlsx'
        build(tmp, setup=setup)
        values = recalc(tmp)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return build(path, cached=values, setup=setup), values


if __name__ == '__main__':
    # --addin PATH writes the same workbook without the Trend chart, for the Excel add-in to insert.
    addin = Path(sys.argv[sys.argv.index('--addin') + 1]) if '--addin' in sys.argv else None
    out = addin or OUT
    _, vals = ship(out, {'chart': False} if addin else None)
    print(out)
    print('items to review:', vals['Checks']['C5'])
    sys.exit(0 if vals['Checks']['C5'] == 0 else 1)
