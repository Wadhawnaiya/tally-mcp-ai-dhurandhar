# Posting through the Tally connector

`scripts/export_batch.py` writes `connector_payloads.json` with the exact arguments. Post its `steps` in order.
Each step = one tool call: tool whose name ends with `step.tool`, arguments = `step.args`.

## What each tool expects (already handled by the export script)

| Tool | Used for | Shape |
|---|---|---|
| `ledger-create-update` | new ledgers | `masters: [{name, parent, openingBalance?}]` |
| `voucher-journal` | purchase, sales, expense, journal | `vouchers: [{date, voucherType:"Journal", voucherNumber, narration, accountingEntry:[{ledgerName, amount}]}]` |
| `voucher-receipt` | money in | `ledgerCashBank`, `receiptAmount` (negative), `bankAllocations:[{transactionType, instrumentNumber, amount}]` (same negative amount), `accountingEntry` = the other lines (credits, positive) |
| `voucher-payment` | money out | `ledgerCashBank`, `paymentAmount` (positive), `bankAllocations` (same positive amount), `accountingEntry` = the other lines (debits, negative) |
| `voucher-contra` | cash ↔ bank | `voucherType:"Contra"` (must be sent; the tool's default is wrong), exactly 2 lines, **credit line first** |

Every step carries `targetCompany`. Optional mode adds `isoptional: true` to each voucher.

## Connector limits to know

- **No Sales/Purchase voucher tool.** Bills go in as Journal vouchers. The books (ledgers, P&L, balance sheet, party
  balances) are right, but Tally's GSTR-1/3B reports read Sales/Purchase vouchers best. For GST-return-grade entries,
  use the XML import file instead (manual-import.md), or create voucher types under Journal (e.g. "Purchase JV") and set
  `voucher_type` in the batch.
- **GSTIN can't be sent on ledgers** - the tool's GSTIN format check is broken and rejects real GSTINs. Create ledgers
  without GST details; GSTINs stay in the XML masters file and in narration.
- The tools check that every ledger and voucher type exists **before** posting, so create ledgers first.
- Amounts are compared exactly: bank allocation must equal the receipt/payment amount to the paisa (the script ensures this).
- Cash payments still need one bank allocation with `transactionType: "Cash"`. If Tally rejects it, re-post that voucher
  with `voucher-journal` instead.
- Bills are not linked bill-by-bill (no bill allocations). Outstanding shows "On Account" per party; the amounts are right.

## Duplicate check before posting

For each party ledger and the bank ledger in the batch that already existed in Tally:
call `ledger-account` with that ledger and the batch period, then `query-database` on the returned table to list
`voucher_number`, `date`, `amount`. Skip a batch voucher if Tally already has the same voucher number for that party,
or (for bank lines) the same date and amount on the bank ledger. New ledgers can't have duplicates - skip the check for them.
If anything is skipped, rebuild `connector_payloads.json` without it (remove it from batch.json → re-run export).

## Reading the result

The tools return Tally's response with counts such as `CREATED`, `ALTERED`, `ERRORS`, and sometimes `LINEERROR`.
- `CREATED` = number of vouchers in the call, `ERRORS` 0 → step done.
- Any `ERRORS` > 0 or a `LINEERROR` → read the message, fix the cause in batch.json, re-export, and post **only the failed
  vouchers** (create a one-off call with just those). Never repeat a whole step that partly succeeded - that duplicates entries.

Common errors:

| Message | Fix |
|---|---|
| `Invalid Ledger(s): X` | Ledger missing - create it (ledger-create-update) or fix the name in batch.json. |
| `Invalid Voucher Type(s)` | The type isn't under the right parent - use Journal/Receipt/Payment/Contra or the client's own type. |
| `Debit and Credit do not balance` | Lines don't sum to zero - re-check the document. |
| `cash bank ledger ... is not under the primary group` | `bank.ledger` must be under Bank Accounts / Cash-in-Hand / Bank OD / Bank OCC. |
| `Unable to connect to Tally` | TallyPrime closed or XML server off - ask the user to open it, then resume from the next unposted step. |
| Voucher date before books beginning / outside period | Ask the user; Tally rejects dates before Books Beginning From. |

## posting_log.json

```json
{ "company": "...", "started": "2026-12-12T10:30:00+05:30", "mode": "Regular",
  "steps": [ { "tool": "voucher-journal", "voucher_ids": ["B01","B02"], "created": 2, "errors": 0, "response": "..." } ] }
```
If the run is interrupted, read this log and continue with the first step not marked done.
