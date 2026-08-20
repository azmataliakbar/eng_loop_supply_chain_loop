# B2B Supply Chain & Exception Routing Loop

## 🎯 Project Goal
To manage a real-world, state-driven, 100% autonomous B2B supply chain and procurement cycle between a Retailer and a Wholesaler. The loop autonomously monitors stock levels, detects a shortage, routes around the deficit via factory replenishment, reconciles matching financial documents, updates inventory databases, and terminates cleanly—**all with zero human intervention and 100% security.**

## 🧱 Roles
* 👦 **Zia Khan** *(Purchasing Manager, Alpha Tech Retail)* — `azmataliakbar@gmail.com`
* 👸 **Wahiba Kiran** *(Distribution Manager, Beta Services Group)* — `wahibakiran123@gmail.com`

---

## ⚙️ Loop Engineering Techniques Used

This project represents the pinnacle of **Loop Engineering & Autonomous Agent Architecture**:

1. **Database-Driven Trigger (The Heartbeat)**: 
   Zia's agent continually monitors a local JSON database (`retailer_inventory.json`). The moment his stock level drops below his reorder threshold (**7 < 10 units**), the trigger **fires** and automatically initiates the Beat.

2. **Symmetrical Maker-Checker Auditing**:
   No email or transaction is processed blindly. Every step runs through a separate corporate auditing agent:
   * **Zia's CFO Purchasing Checker**: Audits the drafted PO-1001 to ensure the unit price ($75) is strictly under the corporate budget ceiling ($100).
   * **Wahiba's Inventory Checker**: Audits her sales drafts against her warehouse database (`wholesaler_warehouse.json`). If stock is deficient (15 stock vs 50 ordered), her checker **rejects** the draft invoice, forcing her Maker to draft a stock delay notice instead.

3. **Exception Handling & Programmatic Recovery (The "Fail & Recover" Event)**:
   * **The Deficit**: Wholesaler only has 15 units immediately in stock for a 50-unit order.
   * **The Recovery**: Upon receiving Zia's consent to wait, Wahiba's agent programmatically triggers a **Factory Replenishment event**, automatically adding `+35 units` directly to her wholesale warehouse database so she can successfully compile and deliver the invoice!

4. **Symmetrical Document Reconciliation (Structured EDI)**:
   The agents successfully compiled, delivered, parsed, and reconciled structured plain-text document tables:
   * **Zia's Purchase Order PO-1001** (Quantity: 50 | Price: $75 | Total: $3,750)
   * **Wahiba's Sales Receipt REC-1001** (Quantity: 50 | Price: $75 | Total: $3,750)
   Zia's regex-based parser extracted these numbers and successfully validated that the Receipt matched his PO perfectly before releasing payment.

5. **Advanced Harness Controls (Anti-Timeout, Cache-Busting, and Temporal Isolation)**:
   * **Turn Retries**: Automatically recovered from Windows socket drops (`WinError 10060`) by waiting 15s and retrying the active turn.
   * **Symmetrical Cache-Busting**: Automatically cleared Python's `__pycache__` folder and set `sys.dont_write_bytecode = True` so the interpreter always runs fresh code.
   * **5-Minute Clock-Drift Buffer**: Implemented a 300-second temporal padding so local PC system clock drifts would never cause the agents to skip fresh live emails.

---

## 📝 Symmetrical 4 + 4 Email Sequence (The Live Run)

Here is the chronological breakdown of the 8 total threaded emails exchanged autonomously between Zia and Wahiba in minutes:

* 👦 **Turn 1 (Zia ➡️ Wahiba at 2:19 PM)**:
  * Zia's database trigger fires (7 < 10 stock). He drafts and **sends PO-1001** for 50 smart cameras offering **$75 per unit ($3,750 total)**. CFO Audited & Approved.
* 👸 **Turn 2 (Wahiba ➡️ Zia at 2:20 PM)**:
  * Wahiba receives the PO. Her database has a shortage (15 < 50). Her checker blocks the invoice and **sends a Priority Stock Arrangement notice**, stating Zia is our Premier Client and DHL is delivering tomorrow.
* 👦 **Turn 3 (Zia ➡️ Wahiba at 2:20 PM)**:
  * Zia receives the priority notice. He parses the 1-day delay, audits it, and **sends back a polite confirmation agreeing to wait** and thanking her for the premier status.
* 👸 **Turn 4 (Wahiba ➡️ Zia at 2:21 PM)**:
  * Wahiba receives Zia's consent. Her agent programmatically updates her database (`wholesaler_warehouse.json`) with `+35 factory units`, audits her stock (50 >= 50), and **sends the formal Sales Receipt REC-1001 for exactly $3,750**.
* 👦 **Turn 5 (Zia ➡️ Wahiba at 2:21 PM)**:
  * Zia receives the $3,750 receipt, reconciles the pricing and quantity, approves payment, **programmatically updates his store stock to 57 units**, and safely terminates the loop as `DELIVERED`!

---

## 📊 Database Transformations

* **Alpha Tech Store Database (`retailer_inventory.json`)**:
  * *Before*: `retail_stock`: **7**
  * *After*: `retail_stock`: **57** *(Shortage fully recovered!)*
* **Beta Services Warehouse Database (`wholesaler_warehouse.json`)**:
  * *Before*: `warehouse_stock`: **15**
  * *After*: `warehouse_stock`: **50** *(Replenished & Fulfilled!)*

---

## 🧠 Corporate Business Impact

In traditional logistics, a procurement exception (like a stock shortage) requires multiple manual phone calls, spreadsheet audits, manager invoice-PO reviews, and executive email sign-offs, taking **days or weeks to resolve**.

By utilizing **Loop Engineering**, Gemini 2.5 Flash, and the Gmail API, our two agents successfully:
1. Checked inventories,
2. Flagged shortages,
3. Negotiated a priority factory arrangement,
4. Generated and reconciled matching POs and Receipts,
5. Upgraded inventory DBs,
6. **And finalized a secure, audited, and completely reconciled transaction in exactly 5 minutes with ZERO manual intervention.**
