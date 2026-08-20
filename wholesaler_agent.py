# -*- coding: utf-8 -*-
import os
import json
import time
import socket
from datetime import datetime
import google.generativeai as genai
import gmail_mcp

socket.setdefaulttimeout(60)

# Local DB files
WAREHOUSE_DB = "wholesaler_warehouse.json"

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

def load_progress(progress_file):
    if os.path.exists(progress_file):
        with open(progress_file, 'r') as f:
            return json.load(f)
    return None

def save_progress(progress_file, state):
    with open(progress_file, 'w') as f:
        json.dump(state, f, indent=2)

def load_warehouse_db():
    if os.path.exists(WAREHOUSE_DB):
        with open(WAREHOUSE_DB, 'r') as f:
            return json.load(f)
    return None

def save_warehouse_db(db):
    with open(WAREHOUSE_DB, 'w') as f:
        json.dump(db, f, indent=2)

def run_inventory_checker(draft_content, required_qty):
    """
    THE CHECKER AGENT:
    Audits the drafts. If the company does not have enough stock in warehouse_db
    and we try to issue a final invoice, it REJECTS it, forcing a shortage delay notice.
    """
    db = load_warehouse_db()
    current_stock = db.get('warehouse_stock', 0)
    
    print(f"Inventory Checker: Current stock in warehouse is {current_stock} (Required: {required_qty})")
    
    # If we try to send an invoice but don't have the stock, reject
    if "receipt" in draft_content.lower() and current_stock < required_qty:
        return False, "REJECT: Shortage in warehouse! Cannot send invoice. Must send stock arrangement notice instead."
        
    return True, "APPROVED: Draft aligns with stock levels."

def generate_seller_offer(progress_file, incoming_body, available_stock=15):
    """
    THE MAKER AGENT:
    Drafts custom priority arrangement notices or final invoices based on stock availability and pricing.
    """
    api_key = os.environ.get('GEMINI_API_KEY')
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    prompt = f"""
    You are Wahiba Kiran, Distribution Manager for Beta Services Group (Wholesaler).
    You received a Purchase Order PO-1001 for 50 units of AlphaPortal Smart Cameras from Zia Khan, CEO of Alpha Tech Retail.
    
    Current Warehouse stock: {available_stock} units.
    Zia's ordered quantity: 50 units.
    Our price per unit: $75 (special discounted rate reflecting recent fuel scenario).
    Total Invoice Amount: $3,750 ($75 * 50).
    
    STRATEGY:
    1. If available_stock < 50 (Turn 2): We have a shortage! 
       Draft a polite, professional email explaining that we currently have only {available_stock} units in stock in our immediate warehouse.
       However, state that since Zia is our PREMIER CLIENT, we have arranged the full 50 units directly from our factory on a PRIORITY BASIS!
       State that tomorrow, DHL will deliver them! 
       Request him to accept this priority status and wait a brief moment for us to process the final invoice.
       Sign as Wahiba Kiran.
    2. If available_stock >= 50 (Turn 4):
       Our factory delivery has arrived! Draft a professional email delivering the structured Sales Receipt REC-1001 for 50 units at $75, totaling exactly $3,750 as follows:
       
       ============================================================
       BETA SERVICES GROUP - OFFICIAL SALES RECEIPT (REC-1001)
       ============================================================
       Receipt Date: {datetime.now().strftime('%Y-%m-%d')}
       Associated PO: PO-1001
       Customer: Alpha Tech Retail (Premier Partner)
       Delivery Method: DHL (Delivering Tomorrow!)
       
       ITEMS DELIVERED & BILLED:
       ------------------------------------------------------------
       Item Description: AlphaPortal Smart Cameras
       Quantity: 50 units
       Unit Cost: $75.00
       Total Billed: $3,750.00
       ------------------------------------------------------------
       Transaction Status: PAID & DISPATCHED via DHL
       ============================================================
       
       Include this complete structured box in your email text. Ensure all numbers (PO-1001, quantity 50, unit price $75, total $3,750) match the original order perfectly.
       Sign as Wahiba Kiran.

    CRITICAL OUTPUT FORMAT:
    Line 1: Either "ARRANGING" or "INVOICING" based on strategy.
    Line 2: [EMAIL_START]
    Line 3 onwards: The complete email draft. Do not write placeholders.
    """
    
    response = model.generate_content(prompt)
    text = response.text.strip()
    lines = text.split('\n')
    
    decision = lines[0].strip().upper()
    
    email_content = ""
    start_found = False
    for line in lines[1:]:
        if '[EMAIL_START]' in line:
            start_found = True
            continue
        if start_found:
            email_content += line + '\n'
            
    if not email_content:
        email_content = '\n'.join(lines[1:])
        
    return decision, email_content.strip()

def run_seller_beat(progress_file, recipient_email):
    print(f"\n\033[92m👸 --- [Wahiba Kiran (Seller Wholesaler) OODA Beat: {progress_file}] ---\033[0m")
    
    state = load_progress(progress_file)
    if not state:
        print("Error: Spine file progress.json not found!")
        return False
        
    status = state.get('status')
    thread_id = state.get('thread_id')
    boy_email = state.get('boy_email', recipient_email)
    start_time = state.get('start_time', 0)
    history = state.get('history', [])
    
    if status in ['DELIVERED', 'HUMAN_GATE', 'CANCELLED']:
        print(f"Seller: Loop is in inactive state \"{status}\".")
        return True

    if status not in ['AWAITING_REPLY', 'ARRANGING']:
        print(f"Seller: Status is '{status}', not matching active seller turns. Zia's turn.")
        return True

    # Connect to Gmail
    try:
        service = gmail_mcp.get_gmail_service('token_wahiba.json')
        my_email = service.users().getProfile(userId='me').execute().get('emailAddress')
        state['girl_email'] = my_email
    except Exception as e:
        print(f"Gmail connection failed for Wahiba: {e}")
        return False

    # Check local warehouse stock
    warehouse_db = load_warehouse_db()
    if not warehouse_db:
        print("Error: Warehouse DB not found!")
        return False
        
    current_stock = warehouse_db.get('warehouse_stock', 15)
    unit_price = warehouse_db.get('unit_price', 75)
    
    print(f"Checking for Zia's response...")
    
    # Symmetrical Fallback Search with Temporal Isolation
    messages = gmail_mcp.fetch_thread_messages(service, thread_id)
    if not messages:
        print("🔍 Thread empty. Searching dynamically for emails...")
        try:
            search_query = f"from:{boy_email}"
            search_results = service.users().messages().list(userId='me', q=search_query).execute()
            found = search_results.get('messages', [])
            
            for fm in found:
                full_msg = service.users().messages().get(userId='me', id=fm['id']).execute()
                msg_time_sec = int(full_msg.get('internalDate', 0)) / 1000
                if msg_time_sec >= (start_time - 300):
                    thread_id = full_msg.get('threadId')
                    state['thread_id'] = thread_id
                    print(f"🎯 Fallback success! Resolved Thread ID: {thread_id}")
                    messages = gmail_mcp.fetch_thread_messages(service, thread_id)
                    break
                else:
                    print(f"⏭️ Skipping historical email (ID: {fm['id']}) received before simulation start.")
        except Exception as search_err:
            print(f"Error searching: {search_err}")

    # Find Zia's latest email in the thread
    latest_zia_msg = None
    for msg in reversed(messages):
        payload = msg.get('payload', {})
        headers = payload.get('headers', [])
        sender = ""
        msg_id = ""
        for h in headers:
            if h['name'].lower() == 'from':
                sender = h['value']
            if h['name'].lower() == 'message-id':
                msg_id = h['value']
                
        if my_email.lower() not in sender.lower():
            body = ""
            parts = [payload]
            while parts:
                part = parts.pop()
                if 'parts' in part:
                    parts.extend(part['parts'])
                else:
                    mime_type = part.get('mimeType', '')
                    if mime_type == 'text/plain':
                        data = part.get('body', {}).get('data', '')
                        if data:
                            import base64
                            body = base64.urlsafe_b64decode(data).decode('utf-8')
                            break
            latest_zia_msg = {
                'id': msg['id'],
                'message_id_header': msg_id,
                'sender': sender,
                'body': body.strip()
            }
            break
            
    if not latest_zia_msg:
        print("Zia has not sent any message yet.")
        return True 

    processed_ids = [h.get('message_id') for h in history if h.get('role') == 'buyer']
    if latest_zia_msg['id'] in processed_ids:
        print("Wahiba: Latest proposal already processed. Awaiting Zia's next turn.")
        return True

    # Temporal Safety check on received proposal
    try:
        full_zia_msg = service.users().messages().get(userId='me', id=latest_zia_msg['id']).execute()
        proposal_time_sec = int(full_zia_msg.get('internalDate', 0)) / 1000
        if proposal_time_sec < (start_time - 300):
            print("⏭️ Ignored latest proposal because it is a historical email from a previous run.")
            return True
    except Exception as e:
        print(f"Temporal validation failed: {e}")

    print(f"\n[NEW PROPOSAL DETECTED FROM ZIA KHAN]")
    print(f"Content: \"{latest_zia_msg['body'][:100]}...\"")

    # ----------------------------------------------------
    # RUN LOGIC RULES
    # ----------------------------------------------------
    
    # CASE A: Shortage and Awaiting Reply -> Trigger Stock Delay Notice (Priority Basis)
    if status == 'AWAITING_REPLY' and current_stock < 50:
        print("⚠️ Shortage detected in warehouse DB! Maker drafting Priority Stock Arrangement notice...")
        decision, draft_email = generate_seller_offer(progress_file, latest_zia_msg['body'], available_stock=current_stock)
        
        # Symmetrical Checker Audit
        print("🔍 Auditing notice with Warehouse Inventory Checker...")
        approved, notes = run_inventory_checker("Stock arrangement priority notice.", 50)
        print(f"Inventory Checker Decision: {'APPROVED' if approved else 'REJECTED'}")
        
        # Send Delay Notice
        sent_msg = gmail_mcp.send_email(
            service, 
            boy_email, 
            "Re: Purchase Order PO-1001", 
            draft_email, 
            thread_id=thread_id, 
            reply_to_msg_id=latest_zia_msg['message_id_header']
        )
        
        if sent_msg:
            state['status'] = 'ARRANGING' 
            history.append({
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'message_id': latest_zia_msg['id'],
                'role': 'seller',
                'type': 'DELAY_NOTICE',
                'body': draft_email
            })
            state['history'] = history
            save_progress(progress_file, state)
            print("Priority Arrangement Notice Sent. State updated to ARRANGING.")
            return True
        else:
            print("Failed to send notice.")
            return False

    # CASE B: Zia agreed to wait -> RECOVER & Send Final Invoice
    elif status == 'ARRANGING':
        print("Zia Khan accepted the arrangement. Recovering stock from factory on priority...")
        
        # Programmatic Deficit Recovery (Replenishing stock to 50)
        replenish = warehouse_db.get('factory_replenish_rate', 35)
        new_stock = current_stock + replenish
        warehouse_db['warehouse_stock'] = new_stock
        save_warehouse_db(warehouse_db)
        print(f"📦 Factory Deliveries arrived! Wholesaler stock successfully replenished to {new_stock} units.")
        
        # Maker drafts Final Invoice of $3,750 ($75 * 50)
        print("✍️ Maker: Drafting formal Invoice/Receipt REC-1001...")
        decision, draft_email = generate_seller_offer(progress_file, "The stock is ready. Please deliver the sales receipt.", available_stock=new_stock)
        
        # Checker audits
        print("🔍 Auditing Sales Receipt REC-1001 with Warehouse Inventory Checker...")
        approved, notes = run_inventory_checker("Formal Sales Receipt REC-1001 delivery of $3,750.", 50)
        print(f"Inventory Checker Decision: {'APPROVED' if approved else 'REJECTED'}")
        
        if not approved:
            print(f"❌ Checker rejected sales receipt draft: {notes}")
            return False
            
        subject = "Re: Purchase Order PO-1001"
        sent_msg = gmail_mcp.send_email(
            service, 
            boy_email, 
            subject, 
            draft_email, 
            thread_id=thread_id, 
            reply_to_msg_id=latest_zia_msg['message_id_header']
        )
        
        if sent_msg:
            history.append({
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'message_id': latest_zia_msg['id'],
                'role': 'seller',
                'type': 'INVOICE_DELIVERY',
                'body': draft_email
            })
            state['history'] = history
            save_progress(progress_file, state)
            print("Sales Receipt REC-1001 delivered successfully.")
            return True
        else:
            print("Failed to send sales receipt.")
            return False

    # CASE C: Normal Direct invoicing if stock was already available
    elif status == 'AWAITING_REPLY' and current_stock >= 50:
        print("Wholesaler has full stock immediately! Maker drafting Invoice...")
        decision, draft_email = generate_seller_offer(progress_file, latest_zia_msg['body'], available_stock=current_stock)
        
        # Symmetrical Checker Audit
        print("🔍 Auditing Invoice with Warehouse Inventory Checker...")
        approved, notes = run_inventory_checker("Invoice delivery.", 50)
        print(f"Inventory Checker Decision: {'APPROVED' if approved else 'REJECTED'}")
        
        subject = "Re: Purchase Order PO-1001"
        sent_msg = gmail_mcp.send_email(
            service, 
            boy_email, 
            subject, 
            draft_email, 
            thread_id=thread_id, 
            reply_to_msg_id=latest_zia_msg['message_id_header']
        )
        
        if sent_msg:
            history.append({
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'message_id': latest_zia_msg['id'],
                'role': 'seller',
                'type': 'INVOICE_DELIVERY',
                'body': draft_email
            })
            state['history'] = history
            save_progress(progress_file, state)
            print("Invoice delivered successfully.")
            return True
        else:
            print("Failed to send invoice.")
            return False

    return True

if __name__ == "__main__":
    run_seller_beat('progress.json', 'azmataliakbar@gmail.com')
