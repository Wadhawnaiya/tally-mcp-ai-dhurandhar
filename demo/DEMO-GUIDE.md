# Live demo: documents → TallyPrime in one prompt

**Tally Auto Entry skill + Tally MCP by AI Dhurandhar**
Presenter guide by CA Shailesh Wadhawaniya | AI Dhurandhar | shaileshai.qzz.io | +91 95123 13917

All names, GSTINs and figures in this pack are fictional (GSTINs are made up but pass the checksum).

---

## What the audience sees (about 5 minutes)

1. A folder of a client's month: 5 GST invoices, 3 expense bills, a handwritten cash memo, and a bank statement.
2. One prompt in Claude.
3. Claude reads everything, drafts 21 vouchers, flags 6 items, and asks one approval question.
4. You approve, and the entries appear in TallyPrime's Day Book. The bank balance in Tally matches the bank statement.

## The demo client

**Shree Krishna Electricals**, Ahmedabad, Gujarat (electrical goods trader), November 2026.

| File | What it is | What it becomes |
|---|---|---|
| purchase-invoice-patel-wires.pdf | Gujarat supplier, CGST+SGST | Purchase entry ₹1,03,840 |
| purchase-invoice-mumbai-switchgear.pdf | Maharashtra supplier, IGST | Purchase entry ₹1,12,100 |
| sales-invoice-0211 / 0213-om-builders.pdf | Local sales | Sales ₹77,644 and ₹34,456 |
| sales-invoice-0212-rajasthan-infra.pdf | Inter-state sale, IGST | Sales ₹1,06,200 |
| rent-bill-kirit-shah-nov-2026.pdf | Landlord, no GST | Rent ₹25,000 (flags TDS check) |
| internet-bill-speedlink-nov-2026.pdf | Service with GST | Internet ₹2,500 + GST |
| electricity-bill-sabarmati-power-nov-2026.pdf | No GST | Electricity ₹6,840 |
| cash-memo-navrang-stationers.jpg | Handwritten photo | Cash payment ₹1,180 |
| bank-statement-gmb-nov-2026.xlsx | 12 bank lines | Receipts, payments, contra, charges, interest |

Things the skill should catch (your talking points):
- **IGST vs CGST/SGST** decided from the GSTIN state codes.
- **Part payment** to Mumbai Switchgear (₹60,000 of ₹1,12,100) and **part receipt** from Om Builders (₹20,000 of ₹34,456).
- **Unidentified UPI credit** of ₹5,000 from "Ramesh Kumar". It is held back and Claude asks who it is.
- **ATM withdrawal** booked as Contra, not as an expense.
- **Bank charges incl. GST** go to expense, with a note about claiming ITC.
- **Rent**: a reminder to check TDS u/s 194-I.

---

## One-time setup (do this the day before)

1. **Install the connector.** In Claude Desktop, open Settings → Extensions and install `tally-mcp-ai-dhurandhar-v7.14.mcpb`.
   Make sure the voucher tools (journal, receipt, payment, contra) and ledger-create-update are switched **on**.
2. **Install the skill.** In Claude, upload `tally-auto-entry.zip` in the Skills section of Settings.
3. **Create the demo company in TallyPrime.** Press Alt+K → Company → Create:
   - Name: **Shree Krishna Electricals** (exactly this spelling)
   - State: Gujarat, Country: India
   - Financial year beginning: 1-Apr-2026, Books beginning: 1-Apr-2026
   - GST can be enabled (F11), but it is not required for the demo.
4. **Turn on the XML server.** F1 Help → Settings → Connectivity → Client/Server: TallyPrime acts as **Server**, port **9000**.
5. Copy the `documents` folder to your laptop and connect it to Claude (Claude Desktop → + → Add folder).
6. **Dry run** once with **Optional** mode, then delete the company and re-create it fresh for the real show.
   You can also restore a backup you took right after step 3.

## The prompt to type

> Use the tally auto entry skill. Post all documents in the documents folder into Tally company Shree Krishna
> Electricals for November 2026. The bank opening balance is ₹2,50,000 as per the statement. Create it with
> a matching Partners Capital opening balance.

When Claude shows the preview and asks:
- Choose **Post all as Regular**. Use Optional if you are nervous.
- For Ramesh Kumar, say: **"Park it in Suspense, I'll check with the client."**

## What should be in Tally afterwards

21 vouchers: 8 Journal (bills), 5 Receipt, 7 Payment (6 bank + 1 cash), 1 Contra. 26 new ledgers.

| Ledger | Balance on 30-11-2026 |
|---|---:|
| Gujarat Mercantile Bank | ₹2,50,331.00 Dr (matches the statement's closing balance) |
| Cash | ₹8,820.00 Dr |
| Mumbai Switchgear Pvt Ltd | ₹52,100.00 Cr (outstanding) |
| Om Builders | ₹14,456.00 Dr (outstanding) |
| Patel Wires & Cables, Rajasthan Infra, Speedlink, Kirit Shah, Sabarmati Power | Nil |
| Sales @18% (Local + Interstate) | ₹1,85,000.00 Cr |
| Purchase @18% (Local + Interstate) | ₹1,83,000.00 Dr |
| Input GST (CGST 8,145 + SGST 8,145 + IGST 17,100) | ₹33,390.00 Dr |
| Output GST (CGST 8,550 + SGST 8,550 + IGST 16,200) | ₹33,300.00 Cr |
| Suspense A/c | ₹5,000.00 Cr |

Show the audience: **Day Book** (Alt+G → Day Book, period 1-30 Nov), then **Trial Balance**, then **Bank ledger closing**.

## If something goes wrong on stage

- **"Unable to connect to Tally"**: Tally is closed or the XML server is off. Check step 4 and say "continue posting".
- **Receipt/Payment/Contra tools missing**: Claude will offer the XML file. Import it with Alt+O → Import → Masters
  (`tally_import_masters.xml`) and then Transactions (`tally_import_vouchers.xml`). This route even gives proper
  Sales/Purchase vouchers.
- **Backup slides**: `expected-output/` has everything the skill produces for this folder:
  `summary.md` (preview), `review.csv` (open it in Excel), `connector_payloads.json` (exactly what is sent to Tally),
  and the two XML files.

## Honest limits to mention if asked

- Through the connector, bills post as **Journal** vouchers. The books are correct, but for GSTR-1/3B-grade Sales/Purchase
  vouchers, use the XML route or a custom voucher type.
- Party GSTINs aren't saved on ledgers through the connector yet. They are in the XML masters file.
- No bill-by-bill allocation yet, so outstanding shows "On Account" per party. The amounts are right.
- Always take a Tally backup before posting live client data.
