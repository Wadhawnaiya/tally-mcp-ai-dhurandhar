# Importing the XML files into TallyPrime (no connector needed)

Give the user both files from `out/`:
- `tally_import_masters.xml` - the new ledgers (with GSTIN and state for parties)
- `tally_import_vouchers.xml` - all vouchers; bills as proper **Sales / Purchase** vouchers with party name

Steps for the user (TallyPrime 3.0 and later):

1. Take a backup of the company (Alt+Y Data → Backup).
2. Open the company. Press **Alt+O** (Import) → **Masters**. File path: the folder holding the XML; file name:
   `tally_import_masters.xml`. Behaviour for duplicates: *Combine (Modify) existing*. Press Enter to import.
3. **Alt+O** → **Transactions** → file name `tally_import_vouchers.xml` → import.
4. Tally shows how many were created and any errors. Errors usually mean a ledger or voucher type name doesn't exist -
   fix the name in batch.json, re-export, and import only the failed vouchers.
5. Check Day Book for the period and the bank ledger balance.

Older Tally.ERP 9: Gateway of Tally → Import of Data → Masters, then Vouchers.

If the client's voucher types are named differently (e.g. "Sales GST"), set `xml_voucher_type` on those vouchers in
batch.json and re-export.
