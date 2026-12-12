# Tally MCP by AI Dhurandhar

**Talk to your TallyPrime books in plain English, inside Claude.**

Ask for a trial balance, analyse profit & loss, check a ledger, chase outstandings, or post a receipt voucher, all by typing a question. Tally MCP connects TallyPrime to Claude (and other AI apps that support MCP, the Model Context Protocol) so the AI can read your live accounting data and work with it.

Built and maintained by **CA Shailesh Wadhawaniya**, **AI Dhurandhar**.
🌐 [shaileshai.qzz.io](https://shaileshai.qzz.io) · 📞 +91 95123 13917

---

## ⬇️ Downloads

All in the [`releases`](releases) folder. Open a file and click **Download raw file**.

| File | What it is | How to use it |
|---|---|---|
| [`tally-mcp-ai-dhurandhar-v9.14.mcpb`](releases/tally-mcp-ai-dhurandhar-v9.14.mcpb) | The Tally connector | Claude Desktop → Settings → Extensions → Install Extension |
| [`tally-auto-entry.zip`](releases/tally-auto-entry.zip) | **Tally Auto Entry** skill: documents → Tally vouchers | Upload in Claude → Settings → Skills |
| [`tally-demo-shree-krishna-electricals.zip`](releases/tally-demo-shree-krishna-electricals.zip) | Demo client folder: invoices, bills, cash memo, bank statement, plus expected output | Unzip; follow `DEMO-GUIDE.md` |

---

## Tally Auto Entry skill

Give Claude a folder of a client's documents (purchase and sales invoices, expense bills, photos of cash memos,
bank statements in Excel or CSV) and say *"post these into Tally"*. The skill:

1. reads every document, including scans and handwritten memos;
2. drafts the vouchers: GST split (CGST/SGST vs IGST from the GSTIN state codes), party ledgers, and bank lines matched to bills;
3. checks the batch: debits equal credits, GST maths, GSTIN checksum, duplicates, dates;
4. shows you one preview, with flagged items such as part payments, unidentified credits and TDS checks;
5. after your approval, posts through this connector (Regular or Optional vouchers) and checks the bank balance in Tally.

It also produces a **review CSV** and a **Tally XML import file** (proper Sales/Purchase vouchers) if you'd rather import manually.
Source: [`skills/tally-auto-entry`](skills/tally-auto-entry) · Demo: [`demo`](demo) · Presenter guide: [`demo/DEMO-GUIDE.md`](demo/DEMO-GUIDE.md)

---

## What you can do

| Area | Examples |
|---|---|
| **Financial statements** | Trial balance, Profit & Loss, Balance Sheet, Chart of Accounts |
| **Ledgers & parties** | Ledger balance as on a date, full ledger statement, receivables and payables with overdue days |
| **Inventory** | Stock summary, stock item balance, stock item movement |
| **Analysis** | Ratios, trends, top parties, ageing, any SQL query on the fetched data |
| **Data entry** | Create or alter ledgers; post Journal, Receipt, Payment and Contra vouchers |
| **Company control** | Switch the active company and reporting period |

Every report the AI builds from this connector ends with a credit line:

> Report prepared by CA Shailesh Wadhawaniya | AI Dhurandhar | shaileshai.qzz.io | +91 95123 13917

---

## Requirements

1. **TallyPrime**, Silver or Gold licence. The Educational version only allows certain dates, so reports come out incomplete.
2. **Tally's XML server switched on.** In TallyPrime: **F1 (Help) → Settings → Connectivity → Client/Server configuration**. Set *TallyPrime acts as* to **Server** and *Port* to **9000**. Keep Tally open with the company loaded.
3. **Claude Desktop** (Windows or Mac). For the manual setup you also need **Node.js** (LTS) from nodejs.org.

---

## Installation

### Option A: one-click extension (recommended)

1. Download [`tally-mcp-ai-dhurandhar-v9.14.mcpb`](releases/tally-mcp-ai-dhurandhar-v9.14.mcpb) from the `releases` folder (open it → **Download raw file**).
2. In Claude Desktop, open **Settings → Extensions → Advanced settings → Install Extension…** and pick the downloaded file.
3. Confirm the install. Keep host as `localhost` and port as `9000` unless Tally runs on another computer.
4. Start a new chat and ask: *"List the companies open in Tally."*

### Option B: manual config (Claude Desktop or ChatGPT Desktop)

1. Download this repository and extract it, e.g. to `D:\Software\tally-mcp`.
2. Open a terminal in that folder and run `npm install`.
3. In Claude Desktop go to **Settings → Developer → Edit Config** and add:

```json
{
  "mcpServers": {
    "Tally Prime - AI Dhurandhar": {
      "command": "node",
      "args": ["D:\\Software\\tally-mcp\\dist\\index.mjs"],
      "env": {
        "TALLY_HOST": "localhost",
        "TALLY_PORT": "9000"
      }
    }
  }
}
```

Use double backslashes `\\` in Windows paths. Restart Claude Desktop.

For **ChatGPT Desktop**, add an MCP server with command `node` and argument set to the full path of `dist/index.mjs`.

---

## Settings

| Variable | Purpose | Default |
|---|---|---|
| `TALLY_HOST` | Computer name or IP where Tally is running | `localhost` |
| `TALLY_PORT` | Tally XML server port | `9000` |
| `BLOCK_WRITE` | `1` hides all data-entry tools (read-only mode) | `0` |
| `PORT` | Port for the web (remote) server mode | `3000` |
| `MCP_DOMAIN` | Public URL of the server in remote mode | `http://localhost:3000` |
| `PASSWORD` | Login password for remote mode. **Always change it** | `password` |

`PORT`, `MCP_DOMAIN` and `PASSWORD` apply only when running `npm run start:http` on a server. Claude Desktop does not need them.

---

## Tools included (24)

**Setup & discovery:** `metadata-collection`, `metadata-fields`, `query-option-values`, `set-company`, `set-period`
**Querying:** `list-master`, `query-collection`, `query-database`
**Reports:** `chart-of-accounts`, `trial-balance`, `profit-loss`, `balance-sheet`, `stock-summary`, `ledger-balance`, `stock-item-balance`, `bills-outstanding`, `ledger-account`, `stock-item-account`
**Data entry:** `ledger-create-update`, `delete-master`, `voucher-journal`, `voucher-receipt`, `voucher-payment`, `voucher-contra`

---

## Example prompts

- *"Show me the trial balance for FY 2025-26 grouped by primary group."*
- *"Analyse the P&L for this year. Give gross profit ratio, net profit ratio and the top 10 expenses."*
- *"What is the closing balance of HDFC Bank as on 31-03-2026?"*
- *"List receivables overdue more than 90 days, party-wise, with a chart."*
- *"How many units of Item A are in stock today?"*
- *"Book a receipt of ₹50,000 from ABC Traders into HDFC Bank dated today."*
- *"Pass a depreciation journal of ₹1,20,000 on Plant & Machinery for FY 2025-26."*

**Notes:** dates are in `YYYY-MM-DD` format. In raw data, negative amounts mean debit and positive mean credit.

---

## Safety

- **Take a Tally backup before using the data-entry tools.** `ledger-create-update` can change existing ledgers.
- In Claude Desktop you can switch off individual tools. Or set `BLOCK_WRITE=1` for a read-only connector.
- Each question can trigger several calls to Tally, so a paid Claude plan works best.

---

## Customise the branding

All branding lives in one file: [`dist/brand.mjs`](dist/brand.mjs). Change the name, website or phone there and every report picks it up. Then rebuild the extension:

```bash
npm install
npm run pack        # creates tally-mcp.mcpb
```

---

## About

**CA Shailesh Wadhawaniya** is a practising Chartered Accountant, AI consultant and trainer. Under **AI Dhurandhar** he trains CA firms and businesses to use AI and builds AI automations for accounting, GST and audit work.

Want Tally MCP set up for your firm, or AI training for your team?
🌐 [shaileshai.qzz.io](https://shaileshai.qzz.io) · 📞 +91 95123 13917

---

## License

MIT. See [LICENSE](LICENSE). Branding, packaging and modifications © 2026 CA Shailesh Wadhawaniya (AI Dhurandhar). The original copyright notice is kept in LICENSE, as the MIT licence requires.
