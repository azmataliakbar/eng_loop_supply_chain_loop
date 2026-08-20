# -*- coding: utf-8 -*-
import os
import sys
import time
import json
import socket
import shutil
from datetime import datetime

# Prevent Python from writing compiled bytecode (.pyc) files
sys.dont_write_bytecode = True

# Set socket timeout to 60 seconds to prevent WinError 10060 drops
socket.setdefaulttimeout(60)

# We import after setting dont_write_bytecode
from retailer_agent import run_buyer_beat
from wholesaler_agent import run_seller_beat

# ==========================================
# ANSI COLOR CONSTANTS
# ==========================================
BLUE = "\033[94m"
GREEN = "\033[92m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"

# ==========================================
# CONFIGURATION
# ==========================================
GIRL_EMAIL = "wahibakiran123@gmail.com" 
STATE_FILE = "progress.json"

# Delay configurations
EMAIL_TRANSIT_DELAY = 45  

def clean_state_files():
    """Removes old test states, deletes stale Python caches, and resets inventory databases."""
    # Delete Spine State Tracker
    if os.path.exists(STATE_FILE):
        os.remove(STATE_FILE)
        
    # Delete compiled __pycache__ folders to prevent bytecode cache lag!
    for root, dirs, files in os.walk(".", topdown=False):
        for name in dirs:
            if name == "__pycache__":
                pycache_path = os.path.join(root, name)
                try:
                    shutil.rmtree(pycache_path)
                except Exception:
                    pass
        
    # Reset Zia's Inventory DB back to 7 (shortage trigger)
    retail_db = {
        "product": "AlphaPortal Smart Cameras",
        "retail_stock": 7,
        "reorder_threshold": 10,
        "reorder_quantity": 50,
        "cfo_max_unit_price": 100
    }
    with open("retailer_inventory.json", "w") as f:
        json.dump(retail_db, f, indent=2)
        
    # Reset Wahiba's Warehouse DB back to 15 (shortage deficit)
    warehouse_db = {
        "product": "AlphaPortal Smart Cameras",
        "warehouse_stock": 15,
        "factory_replenish_rate": 35,
        "unit_price": 75
    }
    with open("wholesaler_warehouse.json", "w") as f:
        json.dump(warehouse_db, f, indent=2)

def print_header(title, color=CYAN):
    print(f"\n{color}" + "="*60)
    print(f" {title.center(58)} ")
    print("="*60 + f"{RESET}\n")

def run_countdown(seconds, message):
    print(f"\n{YELLOW}⏳ {message}{RESET}")
    for i in range(seconds, 0, -1):
        sys.stdout.write(f"{YELLOW}\r🕒 Next action in {i} seconds... {RESET}")
        sys.stdout.flush()
        time.sleep(1)
    print(f"\r{GREEN}🚀 Executing action now!                      {RESET}\n")

def execute_turn_with_retries(agent_func, state_file, param, description, max_attempts=3, retry_delay=15):
    """Executes a turn and automatically retries on timeout/index latency."""
    for attempt in range(1, max_attempts + 1):
        try:
            success = agent_func(state_file, param)
            if success:
                return True
            print(f"{RED}⚠️ Turn execution failed or no action taken (Attempt {attempt}/{max_attempts}).{RESET}")
        except Exception as e:
            print(f"{RED}⚠️ Turn exception encountered: {e} (Attempt {attempt}/{max_attempts}).{RESET}")
        
        if attempt < max_attempts:
            print(f"{YELLOW}🔄 Retrying same turn in {retry_delay} seconds...{RESET}")
            time.sleep(retry_delay)
            
    print(f"{RED}❌ Critical Failure: Turn failed completely after {max_attempts} attempts.{RESET}")
    return False

def main():
    # Force PowerShell to support ANSI colors
    os.system("") 
    
    print_header("📦 B2B SUPPLY CHAIN & EXCEPTION ROUTING LOOP 📦", CYAN)
    print(f"{BLUE}{BOLD}Retailer (Buyer): Zia Khan (Alpha Tech Retail) -> azmataliakbar@gmail.com{RESET}")
    print(f"{GREEN}{BOLD}Wholesaler (Seller): Wahiba Kiran (Beta Services Group) -> {GIRL_EMAIL}{RESET}")
    
    print("\nInitializing fresh databases and cleaning old logs & caches...")
    clean_state_files()
    
    # ----------------------------------------------------
    # SUPPLY CHAIN EXCEPTION ROUTING RUN
    # ----------------------------------------------------
    
    # Turn 1: Zia Khan (Retailer) detects shortage, triggers reorder, audits, and sends Purchase Order
    print(f"\n{BLUE}--- Turn 1: Zia Khan Detects Low Stock & Sends PO-1001 (50 Units) ---{RESET}")
    if not execute_turn_with_retries(run_buyer_beat, STATE_FILE, GIRL_EMAIL, "Zia's PO Initiation"):
        print(f"{RED}Loop aborted due to critical turn failure.{RESET}")
        return
    
    # Wait for email transit and indexing
    run_countdown(EMAIL_TRANSIT_DELAY, "Waiting for Zia's PO to arrive and index in Wahiba's mailbox...")
    
    # Turn 2: Wahiba Kiran (Wholesaler) receives PO, audits stock, detects deficit, triggers Shortage Delay Notice
    print(f"\n{GREEN}--- Turn 2: Wahiba Kiran Detects Deficit & Triggers Stock Arrangement Notice (DHL Tomorrow) ---{RESET}")
    if not execute_turn_with_retries(run_seller_beat, STATE_FILE, "REJECT", "Wahiba's stock arrangement notice"):
        print(f"{RED}Loop aborted due to critical turn failure.{RESET}")
        return
    
    # Wait for email transit and indexing
    run_countdown(EMAIL_TRANSIT_DELAY, "Waiting for Wahiba's delay notice to arrive and index in Zia's mailbox...")
    
    # Turn 3: Zia Khan receives delay notice, Purchasing Manager audits and accepts, sends confirmation
    print(f"\n{BLUE}--- Turn 3: Zia Khan Audits Delay & Agrees to Wait ---{RESET}")
    if not execute_turn_with_retries(run_buyer_beat, STATE_FILE, GIRL_EMAIL, "Zia's delay acceptance"):
        print(f"{RED}Loop aborted due to critical turn failure.{RESET}")
        return
    
    # Wait for email transit and indexing
    run_countdown(EMAIL_TRANSIT_DELAY, "Waiting for Zia's confirmation to arrive and index in Wahiba's mailbox...")
    
    # Turn 4: Wahiba Kiran receives Zia's consent, triggers Factory Replenishment (+35), audits and sends Final Invoice ($3,750)
    print(f"\n{GREEN}--- Turn 4: Wholesaler Stock Replenished from Factory & Wahiba Sends Final Invoice ---{RESET}")
    if not execute_turn_with_retries(run_seller_beat, STATE_FILE, "ACCEPT", "Wahiba's final invoice delivery"):
        print(f"{RED}Loop aborted due to critical turn failure.{RESET}")
        return
    
    # Wait for email transit and indexing
    run_countdown(EMAIL_TRANSIT_DELAY, "Waiting for Wahiba's final invoice to arrive in Zia's mailbox...")
    
    # Turn 5: Zia Khan receives invoice, CFO reconciles pricing, approves payment, updates retail stock to 57 units, and stops loop!
    print(f"\n{BLUE}--- Turn 5: Zia Khan Reconciles Pricing, Releases Payment & Updates Retail Stock ---{RESET}")
    if not execute_turn_with_retries(run_buyer_beat, STATE_FILE, GIRL_EMAIL, "Zia's final reconciliation"):
        print(f"{RED}Loop aborted due to critical turn failure.{RESET}")
        return

    # Load final state for summary
    with open(STATE_FILE, "r") as f:
        final_state = json.load(f)
        
    with open("retailer_inventory.json", "r") as f:
        final_retail_db = json.load(f)
        
    print_header("🎉 SUPPLY CHAIN EXCEPTION LOOP SUCCEEDED! 🎉", GREEN)
    print("Execution Results Summary:")
    print("----------------------------------------------------")
    print(f"Spine State Status: {final_state.get('status')}")
    print(f"Final Agreed Invoice Total: ${final_state.get('invoice_price', 0):,}")
    print(f"Zia's Final Store Stock Level: {final_retail_db.get('retail_stock')} units (Shortage fully recovered!)")
    print("----------------------------------------------------")
    print("Both the CFO, VP of Sales, and Inventory Checker verified all transactions!")
    print("====================================================================\n")

if __name__ == "__main__":
    main()
