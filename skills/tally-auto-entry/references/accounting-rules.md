# Accounting rules for drafting entries

These are defaults. If the client's Tally already has its own ledger names or voucher types, follow theirs.

## 1. What kind of document is it?

| Clue | Kind | Entry |
|---|---|---|
| Seller GSTIN/name is the company | `sales` | Party Dr / Sales Cr / Output GST Cr |
| Buyer is the company; goods it trades in (same HSN as its sales, stock items, "purchase" ledgers already used) | `purchase` | Purchase Dr / Input GST Dr / Party Cr |
| Buyer is the company; a service, utility, rent, repairs, fees, stationery | `expense` | Expense Dr / Input GST Dr / Party Cr |
| Paid on the spot (cash memo marked PAID, POS slip) and no running account with the vendor | `payment` from Cash | Expense Dr / Cash Cr (no party ledger) |
| Bank statement line | `receipt` / `payment` / `contra` / `journal` | see section 4 |
| Credit note / debit note | `journal` | reverse the original entry's lines; flag `medium` |

Book bills on their **invoice date**, not the payment date. The bank line that settles a bill is a separate voucher.

## 2. GST

- Intra-state (supplier state = place of supply): CGST + SGST, half the rate each. Inter-state: IGST at full rate.
  Supplier state = first two digits of the supplier GSTIN. For sales, the place of supply is the buyer's state.
- Check: tax ≈ taxable × rate (±₹1). If the document's own figures differ, use the document's figures and flag `medium`.
- Round-off on the bill → `Round Off` ledger (Indirect Expenses), debit or credit as needed so the voucher balances.
- One taxable ledger per rate: `Purchase @5% - Local`, `Purchase @18% - Interstate`, `Sales @12% - Local`, etc.
  Expense bills use the expense ledger (e.g. `Internet Charges`) for the taxable value.
- Tax ledgers (Duties & Taxes): `Input CGST`, `Input SGST`, `Input IGST`, `Output CGST`, `Output SGST`, `Output IGST`.
- Blocked credit (Sec 17(5): food & beverages, motor vehicles, club membership, personal use, etc.): add the GST to the
  expense instead of Input GST, and flag it.
- Reverse charge marked "Yes", unregistered supplier of notified services, or imports: do not guess - flag `low` for the CA.
- Supplier is unregistered or the bill shows no GST (rent from an individual, electricity, bank interest): no GST lines.
- Bank service charges with GST shown only as "incl GST" on the statement: book the full amount to `Bank Charges`
  and flag `medium` (input credit needs the bank's GST invoice).

## 3. TDS

Don't deduct TDS on your own. Flag `medium` when a bill looks TDS-able (rent, professional/technical fees, contractor
payments, commission) and the amount may cross the current threshold, so the CA can decide. If the user says to deduct,
add a `TDS Payable - 194X` line (Duties & Taxes) that reduces the party credit.

## 4. Bank-statement lines

Match each line to a bill first: same party name in the narration, invoice number in the narration, or exact amount within
a few days. Then:

| Line | Kind | Lines |
|---|---|---|
| Money in from a customer | `receipt` | Bank Dr / Customer Cr |
| Money out to a supplier / expense party | `payment` | Party Dr / Bank Cr |
| Partial payment | `payment`/`receipt` | for the amount actually paid; note the bill number in narration |
| ATM / cash withdrawal | `contra` | Cash Dr / Bank Cr |
| Cash deposit | `contra` | Bank Dr / Cash Cr |
| Transfer between own bank accounts | `contra` | To-bank Dr / From-bank Cr |
| Bank charges, SMS charges, card fees | `payment` | Bank Charges Dr / Bank Cr |
| Interest credited | `receipt` | Bank Dr / Bank Interest Received Cr (Indirect Incomes) |
| GST challan, TDS challan, advance tax | `payment` | the tax ledger (e.g. `GST Payable`, `TDS Payable`, `Advance Tax`) Dr / Bank Cr - flag `medium` |
| Salary / wages | `payment` | Salary Dr / Bank Cr |
| Loan EMI | `payment` | Loan ledger Dr (+ Interest on Loan Dr if split known) / Bank Cr - flag `medium` if no split |
| Can't identify the party or purpose | any | `Suspense A/c` on the other side, confidence `low`, flag "unidentified - who is this?" |

`txn_type`: NEFT/RTGS/IMPS → `e-Fund Transfer`; UPI → `UPI` (put the UPI ID in `vpa`); cheque → `Cheque/DD`;
ATM → `ATM`; card → `Card`; standing instruction/NACH → `ECS`; bank's own charges or interest → `Others`.
Put the UTR / cheque number in `instrument`.

## 5. Ledgers and groups

| Ledger | Group |
|---|---|
| Customers | Sundry Debtors |
| Suppliers, landlords, utility and service vendors you book bills for | Sundry Creditors |
| Purchase @x% - Local / Interstate | Purchase Accounts |
| Sales @x% - Local / Interstate | Sales Accounts |
| Input/Output CGST/SGST/IGST, TDS Payable, GST Payable | Duties & Taxes |
| Rent, electricity, internet, stationery, bank charges, repairs, freight outward | Indirect Expenses |
| Freight inward, wages, power for manufacturing | Direct Expenses |
| Interest received, discount received | Indirect Incomes |
| Bank account | Bank Accounts (add `opening_balance` from the statement only if the user confirms) |
| Cash | Cash-in-Hand (Tally creates `Cash` by default) |
| Unidentified items | Suspense A/c |

Party ledger names: use the name as printed, trimmed (e.g. `Mumbai Switchgear Pvt Ltd`). Keep GSTIN and state on the
ledger in `new_ledgers` - the XML file uses them. (The connector can't send GSTIN on ledgers yet; see posting guide.)

## 6. Narration

`<Doc type> <number> dt <DD-MM-YYYY> - <short description>` for bills;
`<mode> <to/from> <party> - <bill no if known> - <UTR>` for bank lines. Keep under 200 characters.
