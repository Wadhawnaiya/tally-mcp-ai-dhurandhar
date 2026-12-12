# Changelog

## December 2026 - Tally Auto Entry skill
- New skill `tally-auto-entry`: reads invoices, bills, cash memos and bank statements, drafts vouchers, validates,
  previews, and posts to TallyPrime through this connector after approval. Also exports a review CSV and Tally XML.
- Demo client pack (Shree Krishna Electricals, Nov 2026) with presenter guide and expected output.
- Ready-to-download files in `releases/`: connector `.mcpb`, skill `.zip`, demo `.zip`.

## 7.14.0 - AI Dhurandhar edition (December 2026)
- Rebranded as **Tally MCP by AI Dhurandhar** (CA Shailesh Wadhawaniya).
- Every tool result now asks the AI to end reports with the AI Dhurandhar credit line.
- Server sends branding instructions to the AI client when it connects.
- All branding is in one file: `dist/brand.mjs`.
- Corrected the tool list in the manifest (`voucher-journal`, `delete-master`).
- Added `npm start`, `npm run start:http` and `npm run pack` scripts.
