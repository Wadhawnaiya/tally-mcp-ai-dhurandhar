# batch.json format

One file describes the whole batch. Both scripts read it. **Debit = negative, credit = positive.**

```json
{
  "company": { "name": "Shree Krishna Electricals", "state": "Gujarat", "gstin": "24AAQFS4821K1ZU" },
  "period": { "from": "2026-11-01", "to": "2026-11-30" },
  "ledgers_existing": ["Cash", "Profit & Loss A/c"],
  "new_ledgers": [
    { "name": "Patel Wires & Cables", "parent": "Sundry Creditors", "gstin": "24AAKFP7310M1Z1", "state": "Gujarat" },
    { "name": "Gujarat Mercantile Bank", "parent": "Bank Accounts", "opening_balance": -250000 }
  ],
  "vouchers": [
    {
      "id": "B01",
      "kind": "purchase",
      "date": "2026-11-03",
      "number": "PWC/26-27/418",
      "party": "Patel Wires & Cables",
      "party_gstin": "24AAKFP7310M1Z1",
      "party_state": "Gujarat",
      "narration": "Purchase inv PWC/26-27/418 dt 03-11-2026 - copper wire",
      "source": "purchase-invoice-patel-wires.pdf",
      "gst": { "taxable": 88000, "rate": 18, "cgst": 7920, "sgst": 7920, "igst": 0 },
      "lines": [
        { "ledger": "Purchase @18% - Local", "amount": -88000 },
        { "ledger": "Input CGST", "amount": -7920 },
        { "ledger": "Input SGST", "amount": -7920 },
        { "ledger": "Patel Wires & Cables", "amount": 103840 }
      ],
      "confidence": "high",
      "flags": []
    },
    {
      "id": "K03",
      "kind": "payment",
      "date": "2026-11-08",
      "party": "Patel Wires & Cables",
      "narration": "NEFT to Patel Wires & Cables against PWC/26-27/418",
      "source": "bank-statement-gmb-nov-2026.xlsx row 3",
      "bank": { "ledger": "Gujarat Mercantile Bank", "txn_type": "e-Fund Transfer", "instrument": "N312261298765" },
      "matches": "B01",
      "lines": [
        { "ledger": "Patel Wires & Cables", "amount": -103840 },
        { "ledger": "Gujarat Mercantile Bank", "amount": 103840 }
      ],
      "confidence": "high",
      "flags": []
    }
  ]
}
```

## Fields

| Field | Required | Notes |
|---|---|---|
| `company.name` | yes | Exactly as in Tally (used as `targetCompany`). |
| `company.state` | yes | Used to decide CGST+SGST vs IGST. |
| `period.from/to` | yes | Every voucher date must fall inside. |
| `ledgers_existing` | recommended | Names from `list-master ledger`. When present, every ledger used must be here or in `new_ledgers`. |
| `new_ledgers[]` | if any | `name`, `parent` (Tally group), optional `gstin`, `state`, `opening_balance` (debit negative). |
| `vouchers[].id` | yes | Unique. Use B01.. for bills, K01.. for bank lines, C01.. for cash. |
| `kind` | yes | `purchase`, `sales`, `expense`, `journal`, `receipt`, `payment`, `contra`. |
| `voucher_type` | no | Voucher type for **connector posting** (must sit under Journal/Receipt/Payment/Contra, e.g. "Purchase JV"). |
| `xml_voucher_type` | no | Voucher type for the **XML import file** (e.g. "Sales GST"). Defaults: Purchase, Sales, Journal, Receipt, Payment, Contra. |
| `date` | yes | `YYYY-MM-DD`. |
| `number` | bills | The document's own number. Becomes the voucher number. |
| `party`, `party_gstin`, `party_state` | bills | GSTIN is checked with the official checksum. |
| `gst` | GST bills | `taxable`, `rate`, `cgst`, `sgst`, `igst`. One voucher can only carry one rate here; for mixed rates leave `gst` out and check the math in the lines yourself. |
| `bank` | receipt/payment/contra | `ledger` (the bank or cash ledger), `txn_type` (one of ATM, Card, Cash, Cheque/DD, ECS, e-Fund Transfer, Electronic Cheque, Electronic DD/PO, UPI, Others), `instrument` (UTR/cheque no), `vpa` (UPI ID, needed for UPI). |
| `matches` | no | Id of the bill this bank line settles. |
| `lines[]` | yes | `ledger`, `amount`. Must sum to zero. |
| `confidence` | yes | `high`, `medium` (shown in preview), `low` (held back until the user decides). |
| `flags[]` | no | Short plain-English notes shown in the preview. |
