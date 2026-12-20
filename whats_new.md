# What's New

A high-level timeline of recent GeniusSheets releases across the web dashboard, Excel add-in, and Google Sheets add-in. Dates reflect when features shipped to production.

<!-- footer
Missing something or want detail on a specific release? Email info@geniussheets.us.
-->

## 2026

### December 2026

#### Start in Excel before connecting your books
Platforms: Excel, Web dashboard

New to GeniusSheets in Excel? The add-in now opens on a short overview with a Start free trial button instead of a bare sign-in form. If you open a workbook someone shared with you that uses GeniusSheets formulas, the add-in explains what it is and how to get access. You can also sign in to the add-in before you've connected a company: it shows a Connect your books step, opens the dashboard so you can connect QuickBooks Online or Xero, and carries on by itself once the connection is done. On the web dashboard, a new account with no companies now sees connecting a company as the first step.

#### 1099 screen across company files
Platforms: Excel, Google Sheets

The 1099 report is now a 1099 screen that checks several QuickBooks company files in one pull. Pick the files and the tax year. Each file is checked on its own, and nothing is added across files. Payments from a credit card account, or from an account you mark as a card, are flagged Likely 1099-K and left out of the reportable total. Inactive vendors are included, and the threshold follows the tax year ($2,000 for 2026 payments, $600 for 2025). Vendors not marked for 1099 tracking in QuickBooks are listed for review when their non-card payments reach the threshold. Results come in three sheets: one row per company file, every vendor with its status and the reasons it needs review, and every payment behind each total. If several of your files report 1099s under one EIN, an "Also paid in" column shows vendors that appear in other files. [How it works](https://app.geniussheets.com/faq#vendor-reports). [1099s across company files](https://geniussheets.us/guides/quickbooks-1099-multiple-company-files/).

### November 2026

#### Xero in Excel, open to every account
Platforms: Web dashboard, Excel

Every GeniusSheets account can now connect Xero organisations from the dashboard, with no request needed. The first sync usually finishes in under 10 minutes, and the dashboard shows its progress. In Excel, GS.IS and GS.BS formulas work for Xero, and so do the Profit and Loss, Balance Sheet, Trial Balance, General Ledger, aged receivables and payables, and unpaid bills reports. Profit and Loss and Balance Sheet reports can be pulled by month. When a formula can't be answered for Xero, it now shows #N/A with the reason, instead of a 0 that looks real: the data is still syncing, or the formula isn't supported for Xero yet. Cash flow, budgets and formula filters such as class or location aren't supported for Xero yet, and Xero data refreshes every 6 hours. [How it works](https://app.geniussheets.com/faq#xero).

#### Portfolio briefing dashboard, streamlined navigation, and account settings
Platforms: Web dashboard

The web dashboard home screen now opens on a portfolio briefing across all of your connected QuickBooks and Xero companies. A top health strip highlights active alerts, connections needing re-authentication, and chart-of-accounts changes from the last 7 days. Below it, you can ask Genie a question directly from the dashboard, review firing alerts across every company (with one-click links to investigate in Genie or Alerts), and scan recent QuickBooks account changes that may affect workbook formulas. The Connected Companies table now shows per-company alert and chart-of-accounts badges with quick filters for companies that need attention. Navigation is streamlined around Dashboard, Alerts, Activity, EBITDA, and Genie, with a new account menu holding Account Settings (update your display name and password), Manage Subscription, Setup & Add-ins, What's New, and FAQ.

#### Adjusted EBITDA: a documented, diligence-ready EBITDA every month
Platforms: Web dashboard, Excel, Google Sheets

The new Adjusted EBITDA add-on keeps reported and adjusted EBITDA up to date for each QuickBooks Online and Xero company and for entity groups you define. Every profit and loss account gets an EBITDA class, such as revenue, operating expense, interest, taxes, depreciation, or amortization, suggested from its QuickBooks or Xero section and name, and you can override any of them. Addbacks and pro forma adjustments live outside your books, each with a category, rationale, and evidence; anyone on the team can draft one and the team owner approves it. Lock the pack you delivered for a period, and the Locked packs tab shows which accounts and adjustments changed its numbers since. Covenants tracks minimum adjusted EBITDA, total leverage, and fixed charge coverage with headroom by month, and emails your team when a covenant moves into warning, breach, or back. In Excel and Google Sheets, the Adjusted EBITDA page builds a bridge from net income to adjusted EBITDA, monthly and trailing twelve months, with live formulas, the new GS.ADJ function (GS_ADJ in Google Sheets) for adjustments, and a tie-out against the server figure. It can also add a Changes since last pack sheet and build a diligence pack: cover, monthly P&L by entity, the EBITDA bridge, the adjustment schedule, class mapping, changes since the last locked pack, and covenant status. Consolidated figures add up entities without intercompany eliminations. Adjusted EBITDA is $150/month for up to 5 connections, then $20/month for each connection after that, added from your team's billing page. [How to try it](https://app.geniussheets.com/faq#adjusted-ebitda).

#### Account activity, date presets, and clearer formula errors in Google Sheets
Platforms: Google Sheets

The Google Sheets add-in now has the Account Activity panel from Excel. A new Account Activity button on the main menu lists chart of accounts changes from QuickBooks, such as accounts added, renamed, moved, merged, or deactivated, for the selected company or for all of your companies. You can also show journal entries, bills, expenses, sales, and transfers, and a badge counts changes you haven't seen yet. Reports now have one-click date ranges (YTD, Last month, Last quarter, Last year, and This month) and open on year to date, through the end of the current month. A new calendar opens on the year first, so earlier periods are a few clicks away. When GeniusSheets formulas can't calculate, the sidebar now says why: you're signed out, your session expired, your plan doesn't include filters, a date in the formula isn't valid, or your accounting data couldn't be reached. Where signing in again fixes it, you can do that right from the message. How to try: [Account Activity](https://app.geniussheets.com/faq#account-activity), [date presets and formula errors](https://app.geniussheets.com/faq#date-presets).

#### Full account names for journal entry imports
Platforms: Excel

Balance Sheet and Profit and Loss reports can now include each account's full QuickBooks name, ready to paste into a journal entry import. Turn on Full Account Names in the Reports pane, and the report gets a column with names in the format QuickBooks' import expects, such as "Investment:Capital Partners Partnership". Accounts with an account number get it in front, once: "5332 Insurance Expense:Homeowners Insurance". Companies that number some accounts and not others come out right, account by account. The rest of the report, including any GeniusSheets formulas, stays where it was. [How to try it](https://app.geniussheets.com/faq#full-account-names).

### October 2026

#### Date presets and clearer formula errors in Excel
Platforms: Excel

Reports now have one-click date ranges: YTD, Last month, Last quarter, Last year, and This month. Reports now open on year to date, from January 1 through the end of the current month. When GeniusSheets formulas can't update, the add-in now says why: you're signed out, your session expired, your plan doesn't include filters, or your accounting data couldn't be reached. Where it helps, you can sign in again right from the message. [How to try it](https://app.geniussheets.com/faq#date-presets).

#### Account activity: see chart of accounts changes as they happen
Platforms: Web dashboard, Excel

When someone adds, renames, moves, merges, or deactivates an account in QuickBooks, GeniusSheets now records it on the new Activity page. That makes it easy to see when a formula report needs a new row or an updated label. Each change shows the company, the account's full name, and what happened, such as "Renamed from Travel" or "Moved under Expenses:Office". The page opens on chart of accounts changes from the last 30 days. You can filter by company, date range, or type of change, and also show journal entries, bills, expenses, sales, and transfers. In Excel, a new Activity button lists the same changes for the selected company or for all of your companies, and a badge counts changes you haven't seen yet. Activity is recorded from QuickBooks starting this month. [How to try it](https://app.geniussheets.com/faq#account-activity).

#### Full alerts for every plan
Platforms: Web dashboard

Full alerts are now available on every plan for $5/month per connection, and Alerts has its own link in the top navigation. On top of the Basic alerts included with every plan, Full alerts watch cash runway for each company and across all of them, expense spikes, unusually large expenses, gross margin drops, receivables growing faster than revenue, and variance against your QuickBooks budgets, with thresholds you can adjust to match how your business runs. Add or remove them anytime from your team's billing page, and the price follows your connection count. Enterprise plans include Full alerts. [How to try it](https://app.geniussheets.com/faq#alerts).

### September 2026

#### Alerts: daily checks on your books (beta)
Platforms: Web dashboard

GeniusSheets now checks each connected company's books every day and flags what needs attention on the new Alerts page. Basic alerts, included with every plan, cover a cash balance dropping below a floor, a bank account going overdrawn, a month closing at a net loss, and a QuickBooks or Xero connection that needs reconnecting. Pick a company to see its alerts, and turn individual alerts on or off for your team. [How to try it](https://app.geniussheets.com/faq#alerts).

#### Budget vs Actual report
Platforms: Excel, Google Sheets

Compare your QuickBooks budget to actuals without leaving your spreadsheet. The new Budget vs Actual report builds a worksheet with Actual, Budget, Variance $, and Variance % for every account, month by month, plus a year-to-date summary. Pick a company, choose one of your QuickBooks budgets, set a date range, and the report fills in with live formulas that recalculate as your data refreshes. In Google Sheets, you can also lay out the whole period in a single column, the date range defaults to the year to date through the last closed month, and the report option only appears for companies that have a budget in QuickBooks. Quarterly and annual QuickBooks budgets are supported too: their amounts are spread evenly across the months they cover, so every budget shows up in your monthly view. [How to try it](https://app.geniussheets.com/faq#budget-vs-actual).

### August 2026

#### Comped seats shown on team billing
Platforms: Web dashboard

The team billing card now shows any complimentary seats on your plan alongside your paid seats, so your available connections and members always add up correctly.

### June 2026

#### AI Analyst: ask your financials in plain English
Platforms: Web dashboard

Ask questions about your finances in plain English and get instant answers, right in the web dashboard. The new AI Analyst tab reads your live QuickBooks data (Profit and Loss, balance sheet, cash flow, invoices, and customers) and answers questions like "What were my expenses last month?" or "Which invoices are overdue?" Pick a company, type a question, and get a clear, formatted answer. Conversations are kept per company so you can pick up where you left off. The AI Analyst is now called Genie in the top navigation. [How to try it](https://app.geniussheets.com/faq#ai-analyst).

#### Spend by Vendor report
Platforms: Excel, Google Sheets

A new Spend by Vendor report totals what you paid each vendor over a period and pulls it straight into a worksheet. Use it to spot your largest payees at a glance or to break spending out by vendor alongside your other GeniusSheets reports. [How to try it](https://app.geniussheets.com/faq#vendor-reports).

#### Searchable company selector
Platforms: Excel, Google Sheets

The company dropdown is now sorted alphabetically and type-to-filter searchable, so teams with many QuickBooks or Xero connections can jump to the right company quickly instead of scrolling a long list.

#### 1099 vendor report
Platforms: Excel, Google Sheets

Pull your 1099-eligible QuickBooks vendors and what you paid each of them for the year straight into a worksheet, with a flag for who crossed the $600 threshold that applies to 2025 payments. It defaults to the prior calendar year on a cash basis. Totals still include payments made by card or through payment apps such as PayPal, which are reported on a 1099-K rather than on your 1099-NEC or 1099-MISC, so take those out and reconcile against QuickBooks' own 1099 list before filing. [How to try it](https://app.geniussheets.com/faq#vendor-reports).

#### Team billing and member management
Platforms: Web dashboard, Backend

Self-serve billing is live: set the number of QuickBooks or Xero company connections and team seats you need, then manage members from the dashboard. Team members share a connection pool, and reconnecting QuickBooks updates every team copy of a company automatically.

#### Xero support in Google Sheets
Platforms: Google Sheets

The Google Sheets add-in now supports Xero companies alongside QuickBooks Online, including P&L, balance sheet, and cash flow reports with the same formula workflow. The classic menu is the default again for a simpler experience.

#### More reliable Refresh Data in Excel
Platforms: Excel

Refresh Data now warms the formula cache before recalculation, which fixes blank cells that sometimes appeared after a refresh. Error reporting is improved for faster troubleshooting.

### May 2026

#### Xero integration (general availability)
Platforms: All platforms

Connect Xero organizations from the dashboard and pull Profit & Loss, Balance Sheet, and Cash Flow data into Excel and Google Sheets with the same GS formulas you already use for QuickBooks. Account names from Xero sync without the internal code prefix for easier formula matching.

#### Auto-refresh when you open a workbook
Platforms: Excel

Excel now refreshes all GeniusSheets formulas automatically when you open a workbook, so numbers are current without an extra click.

### April 2026

#### Reconnect warnings on the dashboard
Platforms: Web dashboard

Companies that need re-authentication are flagged on the dashboard so you can reconnect QuickBooks before formulas start failing in your spreadsheets.

### March 2026

#### Refresh All across every worksheet
Platforms: Excel, Google Sheets

A new **Refresh All** button recalculates every GeniusSheets formula in the workbook, not just the active sheet. Use it when multiple tabs look stale after a sync or reconnect.

#### Better handling of Total column variants
Platforms: Excel, Google Sheets

Reports that label the summary column as either "Total" or "Total for" are now recognized consistently, reducing mismatched numbers on filtered reports.

### January 2026

#### Product analytics and error monitoring
Platforms: Web dashboard, Excel

Anonymous usage and error telemetry help us spot regressions faster. No change to how you use GeniusSheets day to day.

## 2025

### December 2025

#### Xero preview (beta)
Platforms: Web dashboard, Backend

Early Xero OAuth and report sync shipped behind a feature flag while we validated data accuracy against live Xero organizations.

### September 2025

#### Budget formulas
Platforms: Excel, Google Sheets, Backend

New `GS.IS.BUDGET` / `GS_IS_BUDGET` formulas pull budget amounts from QuickBooks Online so you can compare actual vs budget in the same spreadsheet layout. See the [FAQ](https://app.geniussheets.com/faq#income-statement-budget-gs-is-budget) for syntax and examples.

#### Range formulas for batch pulls
Platforms: Excel, Google Sheets

`GS.IS.RANGE`, `GS.BS.RANGE`, and `GS.CF.RANGE` (and underscore variants) let you pass ranges of categories or dates and get a 2D array back in one formula call.

### August 2025

#### FAQ and in-app support chat
Platforms: Web dashboard, Excel, Google Sheets

A searchable [FAQ](https://app.geniussheets.com/faq) covers formulas, troubleshooting stale Excel data, and common errors. Live chat support is available from the website while you work through setup.

#### Faster syncs for active accounts
Platforms: Backend

Nightly QuickBooks data pulls now focus on paying and trial accounts, reducing sync lag for active users.

### January 2025

#### Excel add-in store refresh
Platforms: Excel, Web dashboard

Updated Excel marketplace listing, official Intuit Connect branding, and a modernized web app build for better compatibility with current browsers.