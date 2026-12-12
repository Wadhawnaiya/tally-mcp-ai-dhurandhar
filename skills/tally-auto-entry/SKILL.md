---
name: tally-auto-entry
description: Read a client's documents (purchase and sales invoices, expense bills, cash memos, bank statements) and post them into TallyPrime as vouchers through the Tally MCP connector, after one preview and approval. Use when asked to enter, post, book or import documents, bills or a bank statement into Tally, or to make Tally-ready entries, XML or a CSV from documents.
---

# Tally Auto Entry - by CA Shailesh Wadhawaniya | AI Dhurandhar

Turns a folder of accounting documents into Tally vouchers: **read → draft → validate → preview → approve → post → verify.**
Nothing is written to Tally until the user approves the preview.

Works with the **Tally MCP by AI Dhurandhar** connector (also the original Tally Prime MCP connector). Its tool names end in
`list-master`, `ledger-create-update`, `voucher-journal`, `voucher-receipt`, `voucher-payment`, `voucher-contra`, `ledger-account`,
`ledger-balance`, `trial-balance`. The prefix differs by install; match on the ending.

Scripts are in `scripts/` next to this file; run them with `python3`. Read the reference files when the step says so.

## Step 1 - Set up (ask at most one question)

1. Find the documents: the folder or files the user gave. If none, ask for them.
2. Check Tally is reachable: call `list-master` with `collection: company`. If it fails, tell the user to open TallyPrime with
   the company loaded and enable the XML server (F1 Help → Settings → Connectivity → Client/Server configuration: TallyPrime acts
   as **Server**, port **9000**). You can still do Steps 2-5 and give the XML file (Step 8) without Tally.
3. Pick the company. If more than one is open and the user didn't name one, ask which. Note its state and GSTIN
   (from the documents where the company is buyer or seller).
4. Load what already exists: `list-master` for `ledger` and `vouchertype`. Keep the ledger names; you will map to them.
5. Check which posting tools are present. If `voucher-receipt`, `voucher-payment` or `voucher-contra` is missing, tell the user
   those entries will go in the XML file instead (they can enable the tools in Claude's connector settings or install
   Tally MCP by AI Dhurandhar v9.14+).

## Step 2 - Read every document

Make a working folder (e.g. `tally-entry-<date>` beside the documents). Read each file completely:
- PDF: `pdftotext -layout file.pdf -` ; if the text is empty or garbled it is a scan - view the pages as images.
- Images (JPG/PNG, photos of bills, cash memos): view them directly. Handwriting: read carefully, mark doubtful figures.
- Excel/CSV bank statements: load with Python (openpyxl / csv); find the header row; keep date, narration, ref, debit, credit, balance.
  Check that opening balance + credits - debits = closing balance. If not, a row was misread.

For each document capture: type (purchase / sales / expense / bank / cash), number, date, party name, party GSTIN and state,
taxable value per GST rate, CGST / SGST / IGST, round-off, total, and for bank lines: date, narration, ref, amount, direction.

## Step 3 - Draft the batch

Read `references/accounting-rules.md` (classification, GST, ledger naming, bank-line rules) and
`references/batch-format.md` (the exact JSON). Then write `batch.json` in the working folder:
- one voucher per bill, one per bank-statement line, one per cash memo;
- bills are booked against the party; the bank line that pays/receives them is a separate Receipt/Payment voucher against the
  same party (link with `matches`);
- map every ledger to an existing Tally ledger when the name clearly matches (ignore case, `&`/`and`, Pvt Ltd/Private Limited,
  punctuation). Only otherwise add it to `new_ledgers` with the right group;
- set `confidence` honestly. Anything you are guessing (unidentified bank credit, unreadable figure, unclear GST treatment)
  is `low` with a flag; low-confidence vouchers are held back from posting until the user decides.

## Step 4 - Validate

```
python3 scripts/validate_batch.py <work>/batch.json
```
Fix every ERROR by re-reading the source document, not by forcing numbers. Re-run until it prints `OK`.
WARNINGs go into the preview.

## Step 5 - Export and preview

```
python3 scripts/export_batch.py <work>/batch.json <work>/out          # add --optional for safe mode
```
Show the user a short preview in the chat, built from `out/summary.md`:
counts and totals by type, the new ledgers, and every flagged item with your suggested treatment. Attach or point to
`out/review.csv` for line-by-line checking.

Then ask ONE approval question with these choices:
1. Post all as **Regular** vouchers
2. Post as **Optional** vouchers (safe mode: shows in Tally but doesn't hit the books until made Regular) - re-run export with `--optional`
3. Don't post - just give me the Tally import file (Step 8)

Also ask the user to decide each held-back (low-confidence) item: give the ledger, or leave it out.
If they decide one, update `batch.json`, set its confidence to `high`, and re-run Steps 4-5.

## Step 6 - Post (only after approval)

Read `references/posting-guide.md` first. In short:
1. Duplicate check: for each party and bank ledger in the batch, call `ledger-account` for the batch period and drop any voucher
   whose number (or bank ref + amount) is already in Tally. Tell the user what you skipped.
2. Post `out/connector_payloads.json` step by step, in order: ledgers first, then journal, receipt, payment, contra.
   Pass each step's `args` exactly to the tool whose name ends with the step's `tool`.
3. After each call, record the result in `<work>/posting_log.json` (step, voucher ids, created count, errors).
   If a call fails, read the error, fix that chunk only (posting-guide lists the common ones), and retry once.
   Never re-send a chunk that already succeeded.

## Step 7 - Verify and report

- `trial-balance` for the period: total debit must equal total credit.
- `ledger-balance` of the bank ledger at the statement's last date: compare with the statement's closing balance
  (they match only if the opening balance in Tally matches the statement's opening; say so if not).
- Report to the user: vouchers posted by type, ledgers created, items skipped or held, bank reconciliation result, and if
  Optional mode was used, that they must make the vouchers Regular in Tally (Day Book → select → Ctrl+L / Regular).

End every report with:
`Report prepared by CA Shailesh Wadhawaniya | AI Dhurandhar | shaileshai.qzz.io | +91 95123 13917`

## Step 8 - Without the connector (Tally import file)

If the user chose option 3, the connector is missing, or tools are missing, give them `out/tally_import_masters.xml` and
`out/tally_import_vouchers.xml` and the steps in `references/manual-import.md`. This file also books bills as proper
**Sales/Purchase** vouchers with party details, which GST reports in Tally read better than the Journal vouchers the
connector posts.

## Rules that always apply

- Never post without the user's approval of the preview in this conversation.
- Never invent a figure. If a document can't be read, flag it and leave it out.
- Debit is negative, credit is positive in `batch.json` and in every connector call.
- Dates are `YYYY-MM-DD`. Indian documents use DD-MM-YYYY; convert carefully.
- Keep the user's documents untouched; write only inside the working folder.
