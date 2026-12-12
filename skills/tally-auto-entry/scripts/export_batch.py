#!/usr/bin/env python3
"""Turn a validated batch.json into review and posting files.

Usage:  python3 export_batch.py batch.json OUTPUT_FOLDER [--optional]

Writes into OUTPUT_FOLDER:
  review.csv                one row per ledger line, for the person to check (opens in Excel)
  summary.md                counts, totals, new ledgers, flags
  connector_payloads.json   exact arguments for the Tally connector tools, in posting order
  tally_import_masters.xml  new ledgers, for manual import into TallyPrime (fallback route)
  tally_import_vouchers.xml all vouchers with proper Sales/Purchase types (fallback route)

--optional  marks every voucher as Optional in the connector payloads (safe mode:
            nothing affects the books until the user makes them Regular in Tally).
Sign convention: debit NEGATIVE, credit POSITIVE.
"""
import csv, json, os, sys
from xml.sax.saxutils import escape

CHUNK = 10
# voucher type used when posting through the connector (it only offers these four tools)
CONNECTOR_TYPE = {"purchase": "Journal", "sales": "Journal", "expense": "Journal", "journal": "Journal",
                  "receipt": "Receipt", "payment": "Payment", "contra": "Contra"}
# voucher type used in the XML import file (no connector limits there)
XML_TYPE = {"purchase": "Purchase", "sales": "Sales", "expense": "Journal", "journal": "Journal",
            "receipt": "Receipt", "payment": "Payment", "contra": "Contra"}
TXN_TYPES = {"ATM", "Card", "Cash", "Cheque/DD", "ECS", "e-Fund Transfer", "Electronic Cheque",
             "Electronic DD/PO", "UPI", "Others"}


def r2(x):
    return round(float(x) + 0.0, 2)


def bank_alloc(v, amount):
    b = v.get("bank") or {}
    t = b.get("txn_type") or "Others"
    if t not in TXN_TYPES:
        t = "Others"
    a = {"transactionType": t, "amount": amount}
    if t == "UPI":
        if b.get("vpa"):
            a["virtualPaymentAddress"] = b["vpa"]
        else:
            a["transactionType"] = "Others"
    if b.get("instrument"):
        a["instrumentNumber"] = str(b["instrument"])
    if b.get("instrument_date"):
        a["instrumentDate"] = b["instrument_date"]
    return a


def connector_voucher(v, optional):
    kind = v["kind"]
    out = {"date": v["date"], "voucherType": v.get("voucher_type") or CONNECTOR_TYPE[kind]}
    if kind in ("receipt", "payment", "contra") and not v.get("voucher_type"):
        out["voucherType"] = CONNECTOR_TYPE[kind]
    if v.get("number"):
        out["voucherNumber"] = str(v["number"])
    if v.get("narration"):
        out["narration"] = v["narration"]
    if optional:
        out["isoptional"] = True
    lines = [{"ledgerName": l["ledger"], "amount": r2(l["amount"])} for l in v["lines"]]
    if kind in ("receipt", "payment"):
        bl = v["bank"]["ledger"]
        bank_amt = next(l["amount"] for l in lines if l["ledgerName"] == bl)
        others = [l for l in lines if l["ledgerName"] != bl]
        out["ledgerCashBank"] = bl
        out["receiptAmount" if kind == "receipt" else "paymentAmount"] = bank_amt
        out["bankAllocations"] = [bank_alloc(v, bank_amt)]
        out["accountingEntry"] = others
    elif kind == "contra":
        out["accountingEntry"] = sorted(lines, key=lambda l: -l["amount"])  # credit first, then debit
    else:
        out["accountingEntry"] = lines
    return out


def xml_vouchers(b):
    comp = escape(b.get("company", {}).get("name", ""))
    parts = ['<ENVELOPE><HEADER><TALLYREQUEST>Import Data</TALLYREQUEST></HEADER><BODY><IMPORTDATA><REQUESTDESC>'
             f'<REPORTNAME>Vouchers</REPORTNAME><STATICVARIABLES><SVCURRENTCOMPANY>{comp}</SVCURRENTCOMPANY>'
             '</STATICVARIABLES></REQUESTDESC><REQUESTDATA>']
    for v in b["vouchers"]:
        vt = escape(v.get("xml_voucher_type") or XML_TYPE[v["kind"]])
        parts.append(f'<TALLYMESSAGE xmlns:UDF="TallyUDF"><VOUCHER VCHTYPE="{vt}" ACTION="Create" OBJVIEW="Accounting Voucher View">')
        parts.append(f'<DATE>{v["date"].replace("-", "")}</DATE><VOUCHERTYPENAME>{vt}</VOUCHERTYPENAME>')
        if v.get("number"):
            parts.append(f'<VOUCHERNUMBER>{escape(str(v["number"]))}</VOUCHERNUMBER>')
            if v["kind"] in ("purchase", "expense"):
                parts.append(f'<REFERENCE>{escape(str(v["number"]))}</REFERENCE>')
        if v.get("party") and v["kind"] in ("purchase", "sales"):
            parts.append(f'<PARTYLEDGERNAME>{escape(v["party"])}</PARTYLEDGERNAME>')
        if v.get("narration"):
            parts.append(f'<NARRATION>{escape(v["narration"])}</NARRATION>')
        bl = (v.get("bank") or {}).get("ledger")
        for l in v["lines"]:
            amt = r2(l["amount"])
            parts.append(f'<ALLLEDGERENTRIES.LIST><LEDGERNAME>{escape(l["ledger"])}</LEDGERNAME>'
                         f'<ISDEEMEDPOSITIVE>{"Yes" if amt < 0 else "No"}</ISDEEMEDPOSITIVE><AMOUNT>{amt:.2f}</AMOUNT>')
            if bl and l["ledger"] == bl and v["kind"] in ("receipt", "payment") and bl.lower() != "cash":
                a = bank_alloc(v, amt)
                parts.append(f'<BANKALLOCATIONS.LIST><DATE>{v["date"].replace("-", "")}</DATE>'
                             f'<INSTRUMENTDATE>{(a.get("instrumentDate") or v["date"]).replace("-", "")}</INSTRUMENTDATE>'
                             f'<TRANSACTIONTYPE>{escape(a["transactionType"])}</TRANSACTIONTYPE>'
                             + (f'<INSTRUMENTNUMBER>{escape(a["instrumentNumber"])}</INSTRUMENTNUMBER>' if a.get("instrumentNumber") else "")
                             + f'<AMOUNT>{amt:.2f}</AMOUNT></BANKALLOCATIONS.LIST>')
            parts.append('</ALLLEDGERENTRIES.LIST>')
        parts.append('</VOUCHER></TALLYMESSAGE>')
    parts.append('</REQUESTDATA></IMPORTDATA></BODY></ENVELOPE>')
    return "".join(parts)


def xml_masters(b):
    comp = escape(b.get("company", {}).get("name", ""))
    start = b.get("period", {}).get("from", "2026-04-01").replace("-", "")
    parts = ['<ENVELOPE><HEADER><TALLYREQUEST>Import Data</TALLYREQUEST></HEADER><BODY><IMPORTDATA><REQUESTDESC>'
             f'<REPORTNAME>All Masters</REPORTNAME><STATICVARIABLES><SVCURRENTCOMPANY>{comp}</SVCURRENTCOMPANY>'
             '</STATICVARIABLES></REQUESTDESC><REQUESTDATA>']
    for l in b.get("new_ledgers", []):
        n = escape(l["name"])
        parts.append(f'<TALLYMESSAGE xmlns:UDF="TallyUDF"><LEDGER NAME="{n}" ACTION="Create"><LANGUAGENAME.LIST><NAME.LIST>'
                     f'<NAME>{n}</NAME></NAME.LIST></LANGUAGENAME.LIST><PARENT>{escape(l["parent"])}</PARENT>')
        if l.get("opening_balance") is not None:
            parts.append(f'<OPENINGBALANCE>{r2(l["opening_balance"]):.2f}</OPENINGBALANCE>')
        if l.get("state"):
            parts.append(f'<LEDMAILINGDETAILS.LIST><APPLICABLEFROM>{start}</APPLICABLEFROM><MAILINGNAME>{n}</MAILINGNAME>'
                         f'<COUNTRY>India</COUNTRY><STATE>{escape(l["state"])}</STATE></LEDMAILINGDETAILS.LIST>')
        if l.get("gstin"):
            parts.append(f'<LEDGSTREGDETAILS.LIST><APPLICABLEFROM>{start}</APPLICABLEFROM><GSTREGISTRATIONTYPE>Regular'
                         f'</GSTREGISTRATIONTYPE>' + (f'<PLACEOFSUPPLY>{escape(l["state"])}</PLACEOFSUPPLY>' if l.get("state") else "")
                         + f'<GSTIN>{escape(l["gstin"])}</GSTIN></LEDGSTREGDETAILS.LIST>')
        parts.append('</LEDGER></TALLYMESSAGE>')
    parts.append('</REQUESTDATA></IMPORTDATA></BODY></ENVELOPE>')
    return "".join(parts)


def inr(x):
    whole, dec = f"{abs(x):.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:]); head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups) + "," + tail
    return whole + "." + dec


def main(path, out, optional):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import validate_batch
    if validate_batch.main(path) != 0:
        print("Export stopped: fix the errors above first.")
        sys.exit(1)
    b = json.load(open(path, encoding="utf-8"))
    os.makedirs(out, exist_ok=True)
    comp_name = b.get("company", {}).get("name")
    vs = b["vouchers"]

    # review.csv
    with open(os.path.join(out, "review.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ID", "Date", "Kind", "Tally Voucher Type", "Voucher No", "Party", "Ledger", "Debit", "Credit",
                    "Narration", "Source Document", "Confidence", "Flags"])
        for v in vs:
            for i, l in enumerate(v["lines"]):
                a = r2(l["amount"])
                w.writerow([v["id"], v["date"], v["kind"], v.get("voucher_type") or CONNECTOR_TYPE[v["kind"]],
                            v.get("number", ""), v.get("party", ""), l["ledger"],
                            f"{-a:.2f}" if a < 0 else "", f"{a:.2f}" if a > 0 else "",
                            v.get("narration", "") if i == 0 else "", v.get("source", "") if i == 0 else "",
                            v.get("confidence", "") if i == 0 else "", "; ".join(v.get("flags", [])) if i == 0 else ""])

    # connector payloads, in posting order: ledgers first, then vouchers by tool
    steps = []
    nl = b.get("new_ledgers", [])
    if nl:
        masters = []
        for l in nl:
            m = {"name": l["name"], "parent": l["parent"]}
            if l.get("opening_balance") is not None:
                m["openingBalance"] = r2(l["opening_balance"])
            masters.append(m)
        steps.append({"tool": "ledger-create-update", "args": {"masters": masters}})
    order = [("voucher-journal", {"purchase", "sales", "expense", "journal"}), ("voucher-receipt", {"receipt"}),
             ("voucher-payment", {"payment"}), ("voucher-contra", {"contra"})]
    for tool, kinds in order:
        group = [v for v in vs if v["kind"] in kinds and v.get("confidence") != "low"]
        for i in range(0, len(group), CHUNK):
            chunk = group[i:i + CHUNK]
            steps.append({"tool": tool, "voucher_ids": [v["id"] for v in chunk],
                          "args": {"vouchers": [connector_voucher(v, optional) for v in chunk]}})
    if comp_name:
        for s in steps:
            s["args"]["targetCompany"] = comp_name
    held = [v["id"] for v in vs if v.get("confidence") == "low"]
    json.dump({"company": comp_name, "optional": optional, "held_back_low_confidence": held, "steps": steps},
              open(os.path.join(out, "connector_payloads.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    open(os.path.join(out, "tally_import_masters.xml"), "w", encoding="utf-8").write(xml_masters(b))
    open(os.path.join(out, "tally_import_vouchers.xml"), "w", encoding="utf-8").write(xml_vouchers(b))

    # summary.md
    by_kind = {}
    for v in vs:
        k = by_kind.setdefault(v["kind"], [0, 0.0])
        k[0] += 1
        k[1] += sum(-l["amount"] for l in v["lines"] if l["amount"] < 0)
    md = [f"# Tally entry batch - {comp_name or ''}", "",
          f"Period: {b.get('period', {}).get('from', '')} to {b.get('period', {}).get('to', '')}  ",
          f"Vouchers: {len(vs)}   New ledgers: {len(nl)}   Mode: {'OPTIONAL (safe mode)' if optional else 'Regular'}", "",
          "| Kind | Count | Total (Dr side) |", "|---|---:|---:|"]
    for k, (c, t) in sorted(by_kind.items()):
        md.append(f"| {k} | {c} | {inr(t)} |")
    if nl:
        md += ["", "## New ledgers to create", "", "| Ledger | Under group |", "|---|---|"]
        md += [f"| {l['name']} | {l['parent']} |" for l in nl]
    fl = [v for v in vs if v.get("flags") or v.get("confidence") in ("low", "medium")]
    if fl:
        md += ["", "## Needs your attention", ""]
        md += [f"- **{v['id']}** {v['date']} {v.get('party', '')}: {'; '.join(v.get('flags', [])) or v.get('confidence')}"
               + (" (HELD BACK - will not post until decided)" if v.get("confidence") == "low" else "") for v in fl]
    md += ["", "## Vouchers", "", "| ID | Date | Kind | No | Party | Amount | Source |", "|---|---|---|---|---|---:|---|"]
    for v in vs:
        amt = sum(-l["amount"] for l in v["lines"] if l["amount"] < 0)
        md.append(f"| {v['id']} | {v['date']} | {v['kind']} | {v.get('number', '')} | {v.get('party', '')} | {inr(amt)} | {v.get('source', '')} |")
    open(os.path.join(out, "summary.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"Wrote review.csv, summary.md, connector_payloads.json ({len(steps)} tool calls), "
          f"tally_import_masters.xml, tally_import_vouchers.xml to {out}")
    if held:
        print("Held back (low confidence, not in payloads):", ", ".join(held))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        print(__doc__); sys.exit(2)
    main(args[0], args[1], "--optional" in sys.argv)
