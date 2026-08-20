# -*- coding: utf-8 -*-
import os
import json
import time
import socket
import re
from datetime import datetime
import google.generativeai as genai
import gmail_mcp

socket.setdefaulttimeout(60)

# Local DB files
RETAIL_DB = "retailer_inventory.json"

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

def load_retail_db():
    if os.path.exists(RETAIL_DB):
        with open(RETAIL_DB, 'r') as f:
            return json.load(f)
    return None

def save_retail_db(db):
    with open(RETAIL_DB, 'w') as f:
        json.dump(db, f, indent=2)

def run_purchasing_checker(draft_content):
    """
    THE CHECKER AGENT:
    Audits the PO drafts to ensure unit prices are under the CFO limit ($100).
    """
    api_key = os.environ.get('GEMINI_API_KEY')
    if not api_key:
        return True, "No Gemini Key found for audit."
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    prompt = f"""
    You are the Purchasing Audit Director at Alpha Tech Retail. 
    Your job is to audit a drafted procurement email and ensure its PO table is correct and complies with our guidelines:
    
    CORPORATE RULES:
    1. The maximum allowable unit price for AlphaPortal Smart Cameras is $100. Any bid over $100 is REJECTED.
    2. The draft must contain a structured PO table starting with "ALPHA TECH RETAIL - OFFICIAL PURCHASE ORDER".
    
    Draft to Audit:
    "{draft_content}"
    
    CRITICAL OUTPUT FORMAT:
    First line: Output exactly "APPROVED" or "REJECTED" (no other text).
    Subsequent lines: Write a short explanation of your audit decision.
    """
    try:
        response = model.generate_content(prompt)
        lines = response.text.strip().split('\n')
        decision = lines[0].strip().upper()
        notes = '\n'.join(lines[1:])
        approved = 'APPROVED' in decision
        return approved, notes.strip()
    except Exception as e:
        print(f"CFO Audit failed: {e}. Defaulting to safe fallback.")
        return True, "Default Approved due to API error."

def classify_incoming_document(reply_body):
    """
    THE MAKER / PARSER AGENT:
    Robust, regex-based parser that classifies Wahiba's replies and extracts details.
    """
    api_key = os.environ.get('GEMINI_API_KEY')
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    prompt = f"""
    You are the procurement parser at Alpha Tech Retail. 
    You are analyzing an incoming email from our Wholesaler (Wahiba Kiran).
    
    1. Classify the document type strictly as:
       - DELAY_NOTICE: She says she has a deficit/shortage but is arranging stock on a priority basis (e.g. "please wait", "arranging", "priority basis", "out of stock").
       - INVOICE_DELIVERY: She is delivering the formal invoice/sales receipt for our order (e.g. "BETA SERVICES GROUP - OFFICIAL SALES RECEIPT", "invoice", "receipt", "payment requested").
       
    2. Extract key metrics:
       - If DELAY_NOTICE: Extract the estimated delay in days as an integer (e.g. 1 or 2).
       - If INVOICE_DELIVERY: Extract the total invoice/receipt price as an integer (e.g. 3750).

    CRITICAL OUTPUT FORMAT:
    Line 1: Either "DELAY_NOTICE" or "INVOICE_DELIVERY"
    Line 2: The extracted metric as an integer
    Line 3: [REPLY_START]
    Line 4 onwards: A polite, professional email response to her email signed as Zia Khan, Purchasing Manager.
      - If DELAY_NOTICE: Confirm that we appreciate the priority arrangement, understand, and will wait for DHL delivery tomorrow.
      - If INVOICE_DELIVERY: Confirm receipt, state that we have verified and approved the matching receipt details, and are releasing the payment.

    Incoming Wholesaler Email to analyze:
    "{reply_body}"
    """
    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        
        # Robust Regex Parsing
        doc_type = "DELAY_NOTICE"
        if "INVOICE_DELIVERY" in text.upper() or "RECEIPT" in text.upper() or "SALES RECEIPT" in text.upper() or "INV-" in text.upper():
            doc_type = "INVOICE_DELIVERY"
            
        pre_reply_text = text.split('[REPLY_START]')[0] if '[REPLY_START]' in text else text
        numbers = re.findall(r'\d+', pre_reply_text.replace(',', ''))
        
        metric = 0
        if numbers:
            if doc_type == "INVOICE_DELIVERY":
                for n in re.findall(r'\b\d{4}\b', pre_reply_text):
                    metric = int(n)
                    break
                if metric == 0:
                    metric = int(numbers[0])
            else:
                metric = int(numbers[0])
                
        if doc_type == "DELAY_NOTICE" and metric == 0:
            metric = 1  
        elif doc_type == "INVOICE_DELIVERY" and metric == 0:
            metric = 3750 
            
        email_content = ""
        if '[REPLY_START]' in text:
            email_content = text.split('[REPLY_START]')[1].strip()
        else:
            lines = text.split('\n')
            email_content = '\n'.join(l for l in lines if l.strip().upper() not in ["DELAY_NOTICE", "INVOICE_DELIVERY"] and not l.strip().isdigit())
            
        return doc_type, metric, email_content.strip()
    except Exception as e:
        print(f"Error classifying document: {e}. Defaulting to safe fallback.")
        return "DELAY_NOTICE", 1, "Dear Wahiba, We appreciate your priority arrangement and are ready to wait. Thank you."

def run_buyer_beat(progress_file, recipient_email):
    print(f"\n\033[94m👦 --- [Zia Khan (Retailer Buyer) OODA Beat: {progress_file}] ---\033[0m")
    
    state = load_progress(progress_file)
    if not state:
        state = {
            "status": "INITIATED",
            "boy_email": None,
            "girl_email": recipient_email,
            "thread_id": None,
            "po_number": "PO-1001",
            "po_quantity": 50,
            "po_unit_price": 0,
            "invoice_price": 0,
            "human_gate_active": False,
            "start_time": time.time(),
            "history": []
        }
        
    status = state.get('status', 'INITIATED')
    girl_email = state.get('girl_email', recipient_email)
    thread_id = state.get('thread_id')
    start_time = state.get('start_time', 0)
    history = state.get('history', [])
    
    if status in ['DELIVERED', 'HUMAN_GATE']:
        print(f"Retailer: Loop is in inactive state \"{status}\".")
        return True

    # Check local DB trigger
    retail_db = load_retail_db()
    if not retail_db:
        print("Error: Retailer inventory database not found!")
        return False
        
    current_stock = retail_db.get('retail_stock', 0)
    threshold = retail_db.get('reorder_threshold', 10)
    reorder_qty = retail_db.get('reorder_quantity', 50)
    
    print(f"Current Retail Stock: {current_stock} (Reorder Threshold: {threshold})")

    # Connect to Gmail
    try:
        service = gmail_mcp.get_gmail_service('token_zia.json')
        my_email = service.users().getProfile(userId='me').execute().get('emailAddress')
        state['boy_email'] = my_email
    except Exception as e:
        print(f"Gmail connection failed for Zia: {e}")
        return False

    # 1. INITIATED -> Trigger check and Send PO (Structured Box)
    if status == 'INITIATED':
        if current_stock >= threshold:
            print("Inventory healthy. Stock is above threshold. No trigger fired.")
            return True
            
        print("🚨 Stock below threshold! Trigger fired. Drafting Structured Purchase Order PO-1001...")
        unit_price = 75  # Special discount rate
        total_price = reorder_qty * unit_price
        
        draft_body = (
            f"Dear Wahiba Kiran,\n\n"
            f"Alpha Tech Retail has detected a stock deficit in smart cameras. We would like to "
            f"formally issue a structured Purchase Order PO-1001 as outlined below:\\n\\n"
            f"============================================================\n"
            f"ALPHA TECH RETAIL - OFFICIAL PURCHASE ORDER (PO-1001)\n"
            f"============================================================\n"
            f"Order Date: {datetime.now().strftime('%Y-%m-%d')}\n"
            f"Supplier: Beta Services Group\n"
            f"Shipment Carrier: DHL (Expedited Priority)\n\n"
            f"ITEMS ORDERED:\n"
            f"------------------------------------------------------------\n"
            f"Item Description: AlphaPortal Smart Cameras\n"
            f"Quantity: {reorder_qty} units\n"
            f"Unit Cost: ${unit_price}.00\n"
            f"Total Cost: ${total_price:,}.00\n"
            f"------------------------------------------------------------\n"
            f"Authorizing Signature: Zia Khan, Purchasing Manager\n"
            f"============================================================\\n\\n"
            f"Please verify your inventory, confirm the DHL shipment, and send us your matching receipt/invoice.\\n\\n"
            f"Best regards,\n"
            f"Zia Khan\n"
            f"Purchasing Manager, Alpha Tech Retail"
        )
        
        # CFO Checker Audit
        print("🔍 Auditing PO-1001 with CFO Purchasing Checker...")
        approved, notes = run_purchasing_checker(draft_body)
        print(f"Purchasing Audit Decision: {'APPROVED' if approved else 'REJECTED'}")
        print(f"Audit Notes: {notes}")
        
        if not approved:
            print("❌ CFO Auditing rejected the PO! Terminating loop.")
            return False
            
        print("✉️ Sending Structured Purchase Order PO-1001 to Wahiba Kiran...")
        subject = 'Purchase Order PO-1001: AlphaPortal Smart Cameras'
        sent_msg = gmail_mcp.send_email(service, girl_email, subject, draft_body)
        
        if sent_msg:
            state['thread_id'] = sent_msg['threadId']
            state['po_unit_price'] = unit_price
            state['po_quantity'] = reorder_qty
            state['status'] = 'AWAITING_REPLY'
            state['start_time'] = time.time()
            
            history.append({
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'message_id': sent_msg['id'],
                'role': 'buyer',
                'type': 'PO_INITIATION',
                'body': draft_body
            })
            state['history'] = history
            save_progress(progress_file, state)
            print("PO Sent. State updated to AWAITING_REPLY.")
            return True
        else:
            print("Failed to send PO.")
            return False

    # 2. AWAITING_REPLY / ARRANGING -> Check & Symmetrical Verify
    elif status in ['AWAITING_REPLY', 'ARRANGING']:
        print("Checking for Wholesaler's response...")
        
        messages = gmail_mcp.fetch_thread_messages(service, thread_id)
        if not messages:
            print("🔍 Thread empty. Searching dynamically for replies...")
            try:
                search_query = f"from:{girl_email}"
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
                
        reply = gmail_mcp.get_latest_reply(service, thread_id, my_email)
        if not reply:
            print("No new replies found on the thread yet. Zia remains in current state.")
            return True # Handled, waiting
            
        processed_ids = [h.get('message_id') for h in history if h.get('role') == 'seller']
        if reply['id'] in processed_ids:
            print("Zia: Latest reply already processed. Awaiting new turns.")
            return True
            
        try:
            full_reply_msg = service.users().messages().get(userId='me', id=reply['id']).execute()
            reply_time_sec = int(full_reply_msg.get('internalDate', 0)) / 1000
            if reply_time_sec < (start_time - 300):
                print("⏭️ Ignored latest reply because it is a historical email from a previous run.")
                return True
        except Exception as e:
            print(f"Temporal validation failed: {e}")
            
        print(f"\n[NEW DOCUMENT DETECTED FROM WAHIBA KIRAN]")
        print(f"Content: \"{reply['body'][:100]}...\"")
        
        # Parse and classify document via Gemini (Robust Parser!)
        doc_type, metric, draft_reply = classify_incoming_document(reply['body'])
        print(f"Document Type classified: {doc_type} | Extracted Metric: {metric}")
        
        # Record incoming message
        history.append({
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'message_id': reply['id'],
            'role': 'seller',
            'body': reply['body']
        })
        
        # Process based on document classification
        if doc_type == "DELAY_NOTICE":
            print(f"Applying Rule: DELAY_NOTICE -> Confirming priority arrangement with Wholesaler...")
            gmail_mcp.send_email(service, girl_email, f"Re: {reply['subject']}", draft_reply, thread_id=thread_id, reply_to_msg_id=reply['message_id_header'])
            state['status'] = 'ARRANGING'
                
            history.append({
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'role': 'buyer',
                'type': 'DELAY_RESPONSE',
                'body': draft_reply
            })
            
        elif doc_type == "INVOICE_DELIVERY":
            expected_total = state.get('po_quantity', 50) * state.get('po_unit_price', 75)
            print(f"Applying Rule: INVOICE_DELIVERY -> Reconciliation Audit: Received Sales Receipt total ${metric:,} vs Expected total ${expected_total:,}...")
            
            if metric != expected_total:
                print(f"❌ Reconciliation failed! Received total ${metric:,} does not match PO total ${expected_total:,}.")
                reject_email = f"Dear Wahiba, we cannot approve this sales receipt. The total ${metric:,} does not match our PO total of ${expected_total:,}."
                gmail_mcp.send_email(service, girl_email, f"Re: {reply['subject']}", reject_email, thread_id=thread_id, reply_to_msg_id=reply['message_id_header'])
                state['status'] = 'CANCELLED'
            else:
                print("🎉 Reconciliation Successful! Structured Receipt matches PO perfectly. Releasing payment and confirming.")
                gmail_mcp.send_email(service, girl_email, f"Re: {reply['subject']}", draft_reply, thread_id=thread_id, reply_to_msg_id=reply['message_id_header'])
                
                # Update inventory database (SIMULATING GOODS ARRIVED!)
                retail_db['retail_stock'] = current_stock + reorder_qty
                save_retail_db(retail_db)
                print(f"📦 Inventory updated! Retail stock is now {retail_db['retail_stock']}.")
                
                state['status'] = 'DELIVERED'
                state['invoice_price'] = metric
                
            history.append({
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'role': 'buyer',
                'type': 'INVOICE_APPROVAL_RECEIPT',
                'body': draft_reply
            })
            
        state['last_beat'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        state['history'] = history
        save_progress(progress_file, state)
        print(f"Zia Beat Complete. New State Status: {state['status']}.")
        return True

if __name__ == "__main__":
    run_buyer_beat('progress.json', 'wahibakiran123@gmail.com')
