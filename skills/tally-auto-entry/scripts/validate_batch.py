#!/usr/bin/env python3
"""Validate a Tally Auto Entry batch.json before anything is shown or posted.

Usage:  python3 validate_batch.py batch.json
Exit code 0 = no blocking errors, 1 = errors found (fix them before posting).
Sign convention everywhere: debit is NEGATIVE, credit is POSITIVE (same as the Tally connector).
"""
import json, re, sys
from datetime import date

KINDS = {"purchase", "sales", "expense", "journal", "receipt", "payment", "contra"}
STD_GROUPS = {
    "Bank Accounts", "Bank OCC A/c", "Bank OD A/c", "Branch / Divisions", "Capital Account", "Cash-in-Hand",
    "Current Assets", "Current Liabilities", "Deposits (Asset)", "Direct Expenses", "Direct Incomes",
    "Duties & Taxes", "Fixed Assets", "Indirect Expenses", "Indirect Incomes", "Investments",
    "Loans & Advances (Asset)", "Loans (Liability)", "Misc. Expenses (ASSET)", "Provisions",
    "Purchase Accounts", "Reserves & Surplus", "Sales Accounts", "Secured Loans", "Stock-in-Hand",
    "Sundry Creditors", "Sundry Debtors", "Suspense A/c", "Unsecured Loans",
}
GSTIN_RE = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
STATE_CODES = {
    "01": "Jammu and Kashmir", "02": "Himachal Pradesh", "03": "Punjab", "04": "Chandigarh", "05": "Uttarakhand",
    "06": "Haryana", "07": "Delhi", "08": "Rajasthan", "09": "Uttar Pradesh", "10": "Bihar", "11": "Sikkim",
    "12": "Arunachal Pradesh", "13": "Nagaland", "14": "Manipur", "15": "Mizoram", "16": "Tripura",
    "17": "Meghalaya", "18": "Assam", "19": "West Bengal", "20": "Jharkhand", "21": "Odisha", "22": "Chhattisgarh",
    "23": "Madhya Pradesh", "24": "Gujarat", "26": "Dadra and Nagar Haveli and Daman and Diu", "27": "Maharashtra",
    "29": "Karnataka", "30": "Goa", "31": "Lakshadweep", "32": "Kerala", "33": "Tamil Nadu", "34": "Puducherry",
    "35": "Andaman and Nicobar Islands", "36": "Telangana", "37": "Andhra Pradesh", "38": "Ladakh",
}


def gstin_ok(g):
    if not g or not GSTIN_RE.match(g):
        return False
    chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    total = 0
    for i, ch in enumerate(g[:14]):
        p = chars.index(ch) * (1 if i % 2 == 0 else 2)
        total += p // 36 + p % 36
    return chars[(36 - total % 36) % 36] == g[14]


def parse_date(s):
    try:
        y, m, d = map(int, s.split("-"))
        return date(y, m, d)
    except Exception:
        return None


def main(path):
    b = json.load(open(path, encoding="utf-8"))
    errors, warnings = [], []
    comp = b.get("company", {})
    comp_state = comp.get("state")
    if comp.get("gstin") and not gstin_ok(comp["gstin"]):
        warnings.append(f"Company GSTIN {comp['gstin']} fails the checksum")
    pf, pt = (parse_date(b.get("period", {}).get(k, "")) for k in ("from", "to"))

    existing = set(b.get("ledgers_existing") or [])
    new = {l["name"]: l for l in b.get("new_ledgers", [])}
    for n, l in new.items():
        if l.get("parent") not in STD_GROUPS and l.get("parent") not in existing:
            warnings.append(f"New ledger '{n}': parent '{l.get('parent')}' is not a standard Tally group - check it exists")
        if n in existing:
            warnings.append(f"New ledger '{n}' already exists in Tally - remove it from new_ledgers")
        if l.get("gstin") and not gstin_ok(l["gstin"]):
            errors.append(f"New ledger '{n}': GSTIN {l['gstin']} is invalid (format/checksum)")

    seen_numbers, seen_refs, ids = {}, {}, set()
    for v in b.get("vouchers", []):
        vid = v.get("id", "?")
        tag = f"{vid} ({v.get('source', '')})"
        if vid in ids:
            errors.append(f"{tag}: duplicate voucher id")
        ids.add(vid)
        kind = v.get("kind")
        if kind not in KINDS:
            errors.append(f"{tag}: kind '{kind}' must be one of {sorted(KINDS)}")
        d = parse_date(v.get("date", ""))
        if not d:
            errors.append(f"{tag}: date '{v.get('date')}' must be YYYY-MM-DD")
        elif pf and pt and not (pf <= d <= pt):
            errors.append(f"{tag}: date {d} is outside the period {pf} to {pt}")
        lines = v.get("lines", [])
        if len(lines) < 2:
            errors.append(f"{tag}: needs at least two ledger lines")
        total = round(sum(float(l.get("amount", 0)) for l in lines), 2)
        if abs(total) > 0.005:
            errors.append(f"{tag}: debits and credits differ by {total:.2f} (debit negative, credit positive)")
        for l in lines:
            if not l.get("ledger"):
                errors.append(f"{tag}: a line has no ledger name")
            elif existing and l["ledger"] not in existing and l["ledger"] not in new:
                errors.append(f"{tag}: ledger '{l['ledger']}' is neither in Tally nor in new_ledgers")
            if float(l.get("amount", 0)) == 0:
                warnings.append(f"{tag}: ledger '{l.get('ledger')}' has a zero amount")

        bank = v.get("bank") or {}
        if kind in {"receipt", "payment", "contra"}:
            bl = bank.get("ledger")
            if not bl:
                errors.append(f"{tag}: {kind} needs bank.ledger (the cash or bank ledger)")
            else:
                amts = [float(l["amount"]) for l in lines if l.get("ledger") == bl]
                if kind == "receipt" and not (len(amts) == 1 and amts[0] < 0):
                    errors.append(f"{tag}: receipt must debit (negative) the bank/cash ledger '{bl}' exactly once")
                if kind == "payment" and not (len(amts) == 1 and amts[0] > 0):
                    errors.append(f"{tag}: payment must credit (positive) the bank/cash ledger '{bl}' exactly once")
            if kind == "contra" and len(lines) != 2:
                errors.append(f"{tag}: contra must have exactly two lines")
            ref = bank.get("instrument")
            if ref:
                if ref in seen_refs:
                    errors.append(f"{tag}: bank reference {ref} also used by {seen_refs[ref]} - possible duplicate")
                seen_refs[ref] = vid

        num, party = v.get("number"), v.get("party")
        if kind in {"purchase", "sales", "expense"} and num:
            key = (party, num)
            if key in seen_numbers:
                errors.append(f"{tag}: bill {num} of {party} already in batch as {seen_numbers[key]} - duplicate")
            seen_numbers[key] = vid

        g = v.get("gst")
        if g:
            pg = v.get("party_gstin")
            if pg and not gstin_ok(pg):
                errors.append(f"{tag}: party GSTIN {pg} is invalid (format/checksum) - re-read the document")
            taxable, rate = float(g.get("taxable", 0)), float(g.get("rate", 0))
            c, s, i = (float(g.get(k, 0) or 0) for k in ("cgst", "sgst", "igst"))
            if abs(c - s) > 0.01:
                errors.append(f"{tag}: CGST {c} and SGST {s} must be equal")
            if (c or s) and i:
                errors.append(f"{tag}: has both CGST/SGST and IGST")
            expected = round(taxable * rate / 100, 2)
            if abs((c + s + i) - expected) > 1.0:
                warnings.append(f"{tag}: GST {c + s + i:.2f} differs from {rate}% of {taxable:.2f} = {expected:.2f}")
            supplier_state = None
            if kind == "sales":
                supplier_state = comp_state
                pos = v.get("party_state") or (STATE_CODES.get(pg[:2]) if pg else None)
            else:
                supplier_state = v.get("party_state") or (STATE_CODES.get(pg[:2]) if pg else None)
                pos = comp_state
            if supplier_state and pos:
                intra = supplier_state == pos
                if intra and i:
                    errors.append(f"{tag}: {supplier_state} to {pos} is intra-state, expected CGST+SGST not IGST")
                if not intra and (c or s):
                    errors.append(f"{tag}: {supplier_state} to {pos} is inter-state, expected IGST not CGST+SGST")
        if v.get("confidence") == "low":
            warnings.append(f"{tag}: low confidence - needs a human decision: {'; '.join(v.get('flags', []))}")

    n = len(b.get("vouchers", []))
    print(f"Checked {n} vouchers and {len(new)} new ledgers")
    for e in errors:
        print("ERROR   ", e)
    for w in warnings:
        print("WARNING ", w)
    print("RESULT: " + ("FAILED - fix errors before preview or posting" if errors else "OK - ready for preview"))
    return 1 if errors else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__); sys.exit(2)
    sys.exit(main(sys.argv[1]))
