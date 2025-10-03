

import asyncio
import json
import logging
import signal
import sys
import time
import os
from datetime import datetime
from typing import Optional

import requests
import websockets
from websockets.server import serve

# RFID Library for RC522 - Use raw MFRC522 instead of SimpleMFRC522
try:
    import RPi.GPIO as GPIO
    from mfrc522 import MFRC522
    RFID_AVAILABLE = True
except ImportError:
    print("Warning: RFID libraries not available. Running in demo mode.")
    RFID_AVAILABLE = False

API_KEY = "b825571844decde2ef8cb66c0a5ab62837bdfcdb1392567b4ebb0f0b56806123"

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Local cashier data file
CASHIERS_FILE = "cashiers.json"
CREDIT_LOG_FILE = "credit_loads.json"

DEFAULT_CASHIERS = {
    "4832": {"name": "admin", "id": 0},
    "1253": {"name": "Althea", "id": 1},
    "9384": {"name": "Kobindi", "id": 2},
    "2049": {"name": "Hayden", "id": 3},
    "6701": {"name": "Aditi", "id": 4},
    "5530": {"name": "Nirmeen", "id": 5},
    "3127": {"name": "Tijuana", "id": 6},
    "8864": {"name": "Munezero", "id": 7},
    "4091": {"name": "Haley", "id": 8},
    "7610": {"name": "Kashish", "id": 9},
    "8342": {"name": "Spencer", "id": 10},
}

class ArcadeDashboard:
    def __init__(self, api_base_url="http://192.168.50.175:8000"):
        self.api_base_url = api_base_url
        self.connected_clients = set()
        self.rfid_reader = None
        self.running = True
        self.cashiers = {}
        self.credit_logs = []
        
        # Card detection variables for debouncing
        self.last_card = None
        self.last_time = 0
        
        # Load local data
        self.load_cashiers()
        self.load_credit_logs()
        
        if RFID_AVAILABLE:
            try:
                # Initialize raw MFRC522 (same as ESP32)
                self.rfid_reader = MFRC522()
                logger.info("Raw MFRC522 reader initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize RFID reader: {e}")
                self.rfid_reader = None
    
    def load_cashiers(self):
        """Load cashier data from local JSON file"""
        try:
            if os.path.exists(CASHIERS_FILE):
                with open(CASHIERS_FILE, 'r') as f:
                    self.cashiers = json.load(f)
                logger.info(f"Loaded {len(self.cashiers)} cashiers from {CASHIERS_FILE}")
            else:
                # Create default cashiers file
                self.cashiers = DEFAULT_CASHIERS.copy()
                self.save_cashiers()
                logger.info(f"Created default cashiers file with {len(self.cashiers)} cashiers")
        except Exception as e:
            logger.error(f"Error loading cashiers: {e}")
            self.cashiers = DEFAULT_CASHIERS.copy()
    
    def save_cashiers(self):
        """Save cashier data to local JSON file"""
        try:
            with open(CASHIERS_FILE, 'w') as f:
                json.dump(self.cashiers, f, indent=2)
            logger.info("Cashiers data saved successfully")
        except Exception as e:
            logger.error(f"Error saving cashiers: {e}")
    
    def load_credit_logs(self):
        """Load credit loading history from local JSON file"""
        try:
            if os.path.exists(CREDIT_LOG_FILE):
                with open(CREDIT_LOG_FILE, 'r') as f:
                    self.credit_logs = json.load(f)
                logger.info(f"Loaded {len(self.credit_logs)} credit log entries")
            else:
                self.credit_logs = []
        except Exception as e:
            logger.error(f"Error loading credit logs: {e}")
            self.credit_logs = []
    
    def save_credit_logs(self):
        """Save credit loading history to local JSON file"""
        try:
            # Keep only last 1000 entries to prevent file from growing too large
            if len(self.credit_logs) > 1000:
                self.credit_logs = self.credit_logs[-1000:]
            
            with open(CREDIT_LOG_FILE, 'w') as f:
                json.dump(self.credit_logs, f, indent=2)
            logger.info("Credit logs saved successfully")
        except Exception as e:
            logger.error(f"Error saving credit logs: {e}")
    
    def log_credit_load(self, card_uuid, amount, cashier_pin, cashier_name, success=True):
        """Log a credit loading transaction"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "card_uuid": card_uuid,
            "amount": amount,
            "cashier_name": cashier_name,
            "cashier_pin": cashier_pin,  # Store for audit trail
            "success": success
        }
        self.credit_logs.append(log_entry)
        self.save_credit_logs()
        logger.info(f"Logged credit load: {amount} credits to {card_uuid} by {cashier_name}")
    
    def authenticate_cashier(self, pin):
        """Authenticate cashier with PIN against local data"""
        if pin in self.cashiers:
            return {
                "authenticated": True,
                "cashier": self.cashiers[pin]
            }
        else:
            return {
                "authenticated": False,
                "cashier": None
            }
    
    def get_auth_headers(self):
        """Get headers with API key authentication"""
        return {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {API_KEY}'
        }
        
    def format_uid_esp32_style(self, raw_uid):
        """
        Format UID exactly like ESP32 does
        ESP32 uses: "%02X%02X%02X%02X" % (raw_uid[0], raw_uid[1], raw_uid[2], raw_uid[3])
        """
        try:
            if len(raw_uid) >= 4:
                return "%02X%02X%02X%02X" % (raw_uid[0], raw_uid[1], raw_uid[2], raw_uid[3])
            else:
                logger.error(f"Invalid UID length: {len(raw_uid)}")
                return None
        except Exception as e:
            logger.error(f"Error formatting UID: {e}")
            return None

    def read_card_raw(self):
        """Read RFID card using raw MFRC522 method (same as ESP32)"""
        try:
            if not self.rfid_reader:
                return None
                
            # Request card
            (status, tag_type) = self.rfid_reader.MFRC522_Request(self.rfid_reader.PICC_REQIDL)
            
            if status == self.rfid_reader.MI_OK:
                # Get UID
                (status, raw_uid) = self.rfid_reader.MFRC522_Anticoll()
                
                if status == self.rfid_reader.MI_OK:
                    # Format UID exactly like ESP32
                    card_uuid = self.format_uid_esp32_style(raw_uid)
                    
                    if card_uuid:
                        current_time = time.time()
                        # Prevent duplicate reads (debounce)
                        if card_uuid != self.last_card or (current_time - self.last_time) > 2:
                            self.last_card = card_uuid
                            self.last_time = current_time
                            return card_uuid
                            
            return None
            
        except Exception as e:
            logger.error(f"Error reading card: {e}")
            return None

    async def register_client(self, websocket, path):
        """Register a new WebSocket client"""
        self.connected_clients.add(websocket)
        logger.info(f"Client connected. Total clients: {len(self.connected_clients)}")
        
        try:
            # Send initial status
            cashier_list = [{"name": data["name"], "id": data["id"]} for data in self.cashiers.values()]
            
            await websocket.send(json.dumps({
                "type": "status",
                "rfid_available": RFID_AVAILABLE and self.rfid_reader is not None,
                "message": "Dashboard connected (Raw MFRC522 mode + Local Cashier Tracking)",
                "api_auth": True,
                "cashiers": cashier_list
            }))
            
            async for message in websocket:
                await self.handle_client_message(websocket, json.loads(message))
                
        except websockets.exceptions.ConnectionClosed:
            pass
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
        finally:
            self.connected_clients.remove(websocket)
            logger.info(f"Client disconnected. Total clients: {len(self.connected_clients)}")

    async def handle_client_message(self, websocket, data):
        """Handle messages from WebSocket clients"""
        message_type = data.get("type")
        
        if message_type == "get_card":
            uuid = data.get("uuid")
            response = await self.get_card_info(uuid)
            await websocket.send(json.dumps(response))
            
        elif message_type == "add_credits":
            uuid = data.get("uuid")
            amount = data.get("amount")
            cashier_pin = data.get("cashier_pin")
            response = await self.add_credits(uuid, amount, cashier_pin)
            await websocket.send(json.dumps(response))
            
        elif message_type == "authenticate_cashier":
            pin = data.get("pin")
            response = await self.authenticate_cashier_async(pin)
            await websocket.send(json.dumps(response))
            
        elif message_type == "get_cashiers":
            response = await self.get_cashiers()
            await websocket.send(json.dumps(response))
            
        elif message_type == "create_card":
            uuid = data.get("uuid")
            name = data.get("name")
            credits = data.get("credits", 0)
            response = await self.create_card(uuid, name, credits)
            await websocket.send(json.dumps(response))
            
        elif message_type == "block_card":
            uuid = data.get("uuid")
            response = await self.block_card(uuid)
            await websocket.send(json.dumps(response))
            
        elif message_type == "unblock_card":
            uuid = data.get("uuid")
            response = await self.unblock_card(uuid)
            await websocket.send(json.dumps(response))

    async def broadcast_to_clients(self, message):
        """Broadcast message to all connected clients"""
        if self.connected_clients:
            disconnected = set()
            for client in self.connected_clients:
                try:
                    await client.send(json.dumps(message))
                except websockets.exceptions.ConnectionClosed:
                    disconnected.add(client)
            
            # Remove disconnected clients
            self.connected_clients -= disconnected

    async def rfid_loop(self):
        """Main RFID reading loop using raw MFRC522 (matches ESP32)"""
        if not self.rfid_reader:
            logger.warning("RFID reader not available, starting demo mode")
            await self.demo_mode()
            return
            
        logger.info("Starting RFID reading loop with raw MFRC522 (ESP32-compatible)...")
        
        while self.running:
            try:
                # Read RFID card using raw method
                card_uuid = self.read_card_raw()
                
                if card_uuid:
                    logger.info(f"RFID card detected (ESP32 format): {card_uuid}")
                    
                    # Broadcast card detection to all clients
                    await self.broadcast_to_clients({
                        "type": "card_detected",
                        "uuid": card_uuid,
                        "timestamp": datetime.now().isoformat()
                    })
                
                await asyncio.sleep(0.1)  # Small delay to prevent excessive CPU usage
                
            except Exception as e:
                logger.error(f"RFID reading error: {e}")
                await asyncio.sleep(1)

    async def demo_mode(self):
        """Demo mode for testing without RFID hardware"""
        # Use ESP32-compatible demo card IDs
        demo_cards = ["12345678", "87654321", "ABCDEF12"]
        current_card = 0
        
        while self.running:
            await asyncio.sleep(5)  # Simulate card tap every 5 seconds
            
            card_uuid = demo_cards[current_card]
            current_card = (current_card + 1) % len(demo_cards)
            
            logger.info(f"Demo: Simulating card tap (ESP32 format): {card_uuid}")
            
            await self.broadcast_to_clients({
                "type": "card_detected",
                "uuid": card_uuid,
                "timestamp": datetime.now().isoformat()
            })

    async def authenticate_cashier_async(self, pin):
        """Authenticate cashier with PIN (async wrapper)"""
        auth_result = self.authenticate_cashier(pin)
        
        if auth_result["authenticated"]:
            return {
                "type": "cashier_auth",
                "authenticated": True,
                "cashier_id": auth_result["cashier"]["id"],
                "cashier_name": auth_result["cashier"]["name"],
                "message": f"Welcome, {auth_result['cashier']['name']}!"
            }
        else:
            return {
                "type": "cashier_auth",
                "authenticated": False,
                "message": "Invalid PIN"
            }

    async def get_cashiers(self):
        """Get list of all cashiers"""
        cashier_list = [{"name": data["name"], "id": data["id"]} for data in self.cashiers.values()]
        return {
            "type": "cashiers_list",
            "cashiers": cashier_list
        }

    async def get_card_info(self, uuid):
        """Get card information from API with authentication"""
        try:
            headers = self.get_auth_headers()
            
            # Get card details
            response = requests.get(f"{self.api_base_url}/cards/{uuid}", headers=headers)
            
            if response.status_code == 401:
                return {
                    "type": "error",
                    "message": "Authentication failed - Invalid API key"
                }
            
            if response.status_code == 404:
                return {
                    "type": "card_info",
                    "found": False,
                    "uuid": uuid,
                    "message": "Card not found in database"
                }
            
            if response.status_code != 200:
                return {
                    "type": "error",
                    "message": f"API error: {response.status_code}"
                }
            
            card_data = response.json()
            
            # Get recent transactions
            transactions_response = requests.get(f"{self.api_base_url}/transactions/card/{uuid}", headers=headers)
            
            if transactions_response.status_code == 401:
                return {
                    "type": "error",
                    "message": "Authentication failed - Invalid API key"
                }
            
            transactions = transactions_response.json() if transactions_response.status_code == 200 else []
            
            # Get last played game (most recent transaction)
            last_game = None
            if transactions:
                last_transaction = transactions[0]
                last_game = {
                    "machine_id": last_transaction["machine_id"],
                    "timestamp": last_transaction["timestamp"],
                    "credits_used": last_transaction["credits_used"]
                }
            
            # Get last credit load from local logs
            last_credit_load = None
            card_credit_logs = [log for log in self.credit_logs if log["card_uuid"] == uuid and log["success"]]
            if card_credit_logs:
                last_load = card_credit_logs[-1]  # Most recent
                last_credit_load = {
                    "cashier_name": last_load["cashier_name"],
                    "timestamp": last_load["timestamp"],
                    "credits_added": last_load["amount"]
                }
            
            return {
                "type": "card_info",
                "found": True,
                "uuid": uuid,
                "name": card_data["name"],
                "credits": card_data["credits"],
                "is_active": card_data["is_active"],
                "created_at": card_data["created_at"],
                "last_used": card_data["last_used"],
                "last_game": last_game,
                "last_credit_load": last_credit_load,
                "recent_transactions": transactions[:5]  # Last 5 transactions
            }
            
        except requests.exceptions.ConnectionError:
            return {
                "type": "error",
                "message": "Cannot connect to API server"
            }
        except Exception as e:
            return {
                "type": "error",
                "message": f"Error getting card info: {str(e)}"
            }

    async def add_credits(self, uuid, amount, cashier_pin):
        """Add credits to a card with cashier authentication"""
        try:
            # First authenticate the cashier
            cashier_auth = self.authenticate_cashier(cashier_pin)
            
            if not cashier_auth["authenticated"]:
                return {
                    "type": "error",
                    "message": "Invalid cashier PIN"
                }
            
            cashier_name = cashier_auth["cashier"]["name"]
            
            # Prepare the request data as expected by the API
            request_data = {
                "amount": amount,
                "added_by": cashier_name,
                "method": "cashier_dashboard",
                "notes": f"Credits added via dashboard by {cashier_name}"
            }
            
            headers = self.get_auth_headers()
            
            # Make the API call with proper JSON body
            response = requests.post(
                f"{self.api_base_url}/cards/{uuid}/add-credits", 
                json=request_data, 
                headers=headers
            )
            
            if response.status_code == 401:
                return {
                    "type": "error",
                    "message": "Authentication failed - Invalid API key"
                }
            
            if response.status_code == 404:
                return {
                    "type": "error",
                    "message": "Card not found"
                }
            
            if response.status_code == 400:
                error_detail = response.json().get("detail", "Invalid request")
                return {
                    "type": "error",
                    "message": f"Bad request: {error_detail}"
                }
            
            if response.status_code == 200:
                card_data = response.json()
                
                # Log the credit load locally
                self.log_credit_load(
                    card_uuid=uuid,
                    amount=amount,
                    cashier_pin=cashier_pin,
                    cashier_name=cashier_name,
                    success=True
                )
                
                return {
                    "type": "credits_added",
                    "uuid": uuid,
                    "amount": amount,
                    "new_balance": card_data["credits"],
                    "cashier_name": cashier_name,
                    "message": f"Added {amount} credits successfully by {cashier_name}"
                }
            else:
                return {
                    "type": "error",
                    "message": f"Failed to add credits: {response.status_code}"
                }
                
        except requests.exceptions.ConnectionError:
            return {
                "type": "error",
                "message": "Cannot connect to API server"
            }
        except Exception as e:
            # Log failed attempt
            try:
                if 'cashier_name' in locals():
                    self.log_credit_load(
                        card_uuid=uuid,
                        amount=amount,
                        cashier_pin=cashier_pin,
                        cashier_name=cashier_name,
                        success=False
                    )
            except:
                pass
                
            return {
                "type": "error",
                "message": f"Error adding credits: {str(e)}"
            }

    async def create_card(self, uuid, name, credits=0):
        """Create a new card with authentication"""
        try:
            data = {
                "uuid": uuid,
                "name": name,
                "credits": credits
            }
            
            headers = self.get_auth_headers()
            response = requests.post(f"{self.api_base_url}/cards/", json=data, headers=headers)
            
            if response.status_code == 401:
                return {
                    "type": "error",
                    "message": "Authentication failed - Invalid API key"
                }
            
            if response.status_code == 400:
                return {
                    "type": "error",
                    "message": "Card with this ID already exists"
                }
            
            if response.status_code == 200:
                return {
                    "type": "card_created",
                    "uuid": uuid,
                    "name": name,
                    "credits": credits,
                    "message": "Card created successfully"
                }
            else:
                return {
                    "type": "error",
                    "message": f"Failed to create card: {response.status_code}"
                }
                
        except Exception as e:
            return {
                "type": "error",
                "message": f"Error creating card: {str(e)}"
            }

    async def block_card(self, uuid):
        """Block a card with authentication"""
        try:
            headers = self.get_auth_headers()
            response = requests.put(f"{self.api_base_url}/cards/{uuid}/block", headers=headers)
            
            if response.status_code == 401:
                return {
                    "type": "error",
                    "message": "Authentication failed - Invalid API key"
                }
            
            if response.status_code == 404:
                return {
                    "type": "error",
                    "message": "Card not found"
                }
            
            if response.status_code == 200:
                return {
                    "type": "card_blocked",
                    "uuid": uuid,
                    "message": "Card blocked successfully"
                }
            else:
                return {
                    "type": "error",
                    "message": f"Failed to block card: {response.status_code}"
                }
                
        except Exception as e:
            return {
                "type": "error",
                "message": f"Error blocking card: {str(e)}"
            }

    async def unblock_card(self, uuid):
        """Unblock a card with authentication"""
        try:
            headers = self.get_auth_headers()
            response = requests.put(f"{self.api_base_url}/cards/{uuid}/unblock", headers=headers)
            
            if response.status_code == 401:
                return {
                    "type": "error",
                    "message": "Authentication failed - Invalid API key"
                }
            
            if response.status_code == 404:
                return {
                    "type": "error",
                    "message": "Card not found"
                }
            
            if response.status_code == 200:
                return {
                    "type": "card_unblocked",
                    "uuid": uuid,
                    "message": "Card unblocked successfully"
                }
            else:
                return {
                    "type": "error",
                    "message": f"Failed to unblock card: {response.status_code}"
                }
                
        except Exception as e:
            return {
                "type": "error",
                "message": f"Error unblocking card: {str(e)}"
            }

    def cleanup(self):
        """Cleanup resources"""
        self.running = False
        if RFID_AVAILABLE:
            try:
                GPIO.cleanup()
            except:
                pass

async def main():
    print(f"🚀 Starting Arcade Dashboard with Raw MFRC522 (ESP32-compatible) + Local Cashier Tracking...")
    print(f"🔐 Using API Key: {API_KEY[:8]}..." if len(API_KEY) > 8 else "🔐 API Key configured")
    print(f"👥 Local cashier tracking enabled for credit loads")
    print(f"📁 Cashier data: {CASHIERS_FILE}")
    print(f"📁 Credit logs: {CREDIT_LOG_FILE}")
    
    dashboard = ArcadeDashboard()
    
    # Signal handler for graceful shutdown
    def signal_handler(sig, frame):
        print("\nShutting down...")
        dashboard.cleanup()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Start WebSocket server
    server = await serve(dashboard.register_client, "localhost", 8765)
    logger.info("WebSocket server started on ws://localhost:8765")
    
    # Start RFID reading loop
    rfid_task = asyncio.create_task(dashboard.rfid_loop())
    
    try:
        await rfid_task
    except KeyboardInterrupt:
        pass
    finally:
        dashboard.cleanup()
        server.close()
        await server.wait_closed()

if __name__ == "__main__":
    asyncio.run(main())