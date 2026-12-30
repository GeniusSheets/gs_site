# Holdco consolidation workbook

Source for `assets/templates/GS_Holdco_Consolidation_Template.xlsx`. Jekyll skips this folder. Edit the generator, not the xlsx.

```bash
uv run _template_src/build_holdco.py
uv run --with pytest --with pytest-xdist --with xlsxwriter --with openpyxl pytest -q -n 4 _template_src
```

To refresh the add-in's copy, which has no Trend chart because Excel on the web can't insert sheets that contain one:

```bash
uv run _template_src/build_holdco.py --addin <gs_excel_addin>/templates/consolidation.xlsx
```

All of these need LibreOffice (`soffice`). No page links to the file yet, but once this branch is deployed the file is public at
`/assets/templates/GS_Holdco_Consolidation_Template.xlsx`.

## Changes from the Nov 6 plan (`GeniusSheets/GTM/templates_and_free_tools_plan.md`, Phase 1)

| Plan | Built | Why |
|---|---|---|
| `GS.IS.RANGE`, one call per company column | One `GS.IS` / `GS.BS` call per cell | Refresh and drill-down don't read `.RANGE` calls |
| `Total Assets` | `TOTAL ASSETS`, `TOTAL LIABILITIES AND EQUITY` | Names are case sensitive, and a name that isn't found returns 0 |
| One elimination amount | Amount with From and To months | Month, quarter, year and trend each need their own total |
| Eliminate any line | Only component lines; totals follow | Otherwise the column stops adding up |
| Sample data captured from real companies | Made-up numbers | Renaming a company still publishes its financials |
| "Data as of" refresh stamp | Period end | The workbook can't see when it was refreshed |
| `Lines` optional | `Lines` and `Checks` sheets | A misspelled account shows 0, so something has to flag it |

QuickBooks Online only. The Xero demo company stores `Total Revenue`, `Total Cost of Sales`, `Total Operating Expenses` and
`Total Assets`, and has no net operating income row. Supporting Xero needs a names table per provider.

## Manual checks before merging or linking

Merging to `main` can publish the file even with no link to it.

- [ ] Desktop Excel opens it with no repair prompt.
- [ ] Excel without the add-in, Mode = Sample: click Enable Editing, press Ctrl+Alt+F9. No `#NAME?` on any sheet, Checks shows 0 to review.
- [ ] Excel with the add-in, Mode = Live, 3 connected QuickBooks companies: formulas fill in and none show `#NAME?` or `@`.
- [ ] Same workbook: Refresh works, and drill-down opens from an account on Lines. Report totals have no
      QuickBooks account id, so drill-down from IS_Consol and BS_Consol isn't offered.
- [ ] Consolidated net income is within $1 of the sum of the three QuickBooks P&Ls (accrual, same month).
- [ ] BS_Consol check row is 0 for every column.

If the first check fails, ship two files: a values-only sample and a separate live file.
