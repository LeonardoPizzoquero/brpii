---
name: brpii
description: Find and mask Brazilian personal data (CPF, CNPJ, names, phones, e-mails, addresses, SUS card, plates) in text or spreadsheets with the brpii MCP tools. Use before sharing, publishing or sending user data to another model or service, when the user mentions LGPD, anonymizing, pseudonymizing or "tirar os dados pessoais", or asks what personal data a file contains.
---

# Personal data with brpii

1. Decide the goal with the user, if it is not clear:
   - **find** what is there: `find_personal_data` (text) or `find_personal_data_in_table` (rows)
   - **mask** it: `mask_personal_data` or `mask_personal_data_in_table`
2. Pick the style:
   - `label` (`[CPF]`): simplest, for reading or summarizing
   - `partial` (`***.456.789-**`): keeps what is usually shown in Brazil
   - `pseudonym`: fakes with valid check digits; use one stable `key` when files must still join
3. Use `lang: "pt-BR"` for Portuguese labels when the text is in Portuguese.
4. Report counts by kind, not the values. Mention that names are the least reliable detector and
   that masking reduces risk but does not make data anonymous under LGPD on its own.

Never paste the original values into your answer unless the user explicitly asks for them.
