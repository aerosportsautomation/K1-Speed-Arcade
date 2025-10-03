#!/usr/bin/env python3
"""
Administrative functions for managing cards and machines in the arcade system.
These functions interact with the FastAPI backend to create and manage resources.
"""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional

import requests


class ArcadeAdmin:
    """Administrative interface for the arcade credit system"""
    
    def __init__(self, api_base_url: str = "http://localhost:8000"):
        """
        Initialize the admin interface
        
        Args:
            api_base_url: Base URL of the FastAPI server
        """
        self.api_base_url = api_base_url.rstrip('/')
        self.session = requests.Session()
        
    def _make_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> Dict[str, Any]:
        """Make HTTP request to the API"""
        url = f"{self.api_base_url}{endpoint}"
        
        try:
            if method.upper() == "GET":
                response = self.session.get(url)
            elif method.upper() == "POST":
                response = self.session.post(url, json=data)
            elif method.upper() == "PUT":
                response = self.session.put(url, json=data)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            print(f"❌ API request failed: {e}")
            return {"error": str(e)}
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse API response: {e}")
            return {"error": "Invalid JSON response"}

    # ============================================================================
    # CARD MANAGEMENT FUNCTIONS
    # ============================================================================
    
    def create_card(self, uuid: str, name: str, initial_credits: int = 0) -> Dict[str, Any]:
        """
        Create a new RFID card in the system
        
        Args:
            uuid: Unique identifier of the RFID card (hex string)
            name: Display name for the card holder
            initial_credits: Starting credit balance (default: 0)
            
        Returns:
            Dict containing card information or error details
        """
        print(f"🏷️  Creating card: {uuid} ({name}) with {initial_credits} credits")
        
        card_data = {
            "uuid": uuid.upper(),  # Standardize to uppercase
            "name": name,
            "credits": initial_credits
        }
        
        result = self._make_request("POST", "/cards/", card_data)
        
        if "error" not in result:
            print(f"✅ Card created successfully!")
            print(f"   UUID: {result.get('uuid')}")
            print(f"   Name: {result.get('name')}")
            print(f"   Credits: {result.get('credits')}")
            print(f"   Created: {result.get('created_at')}")
        else:
            print(f"❌ Failed to create card: {result['error']}")
            
        return result
    
    def add_credits_to_card(self, uuid: str, amount: int) -> Dict[str, Any]:
        """
        Add credits to an existing card
        
        Args:
            uuid: Card UUID
            amount: Number of credits to add (must be positive)
            
        Returns:
            Dict containing updated card information
        """
        print(f"💰 Adding {amount} credits to card {uuid}")
        
        if amount <= 0:
            print("❌ Amount must be positive")
            return {"error": "Amount must be positive"}
        
        result = self._make_request("POST", f"/cards/{uuid}/add-credits", {"amount": amount})
        
        if "error" not in result:
            print(f"✅ Credits added successfully!")
            print(f"   New balance: {result.get('credits')} credits")
        else:
            print(f"❌ Failed to add credits: {result['error']}")
            
        return result
    
    def set_card_credits(self, uuid: str, credits: int) -> Dict[str, Any]:
        """
        Set the exact credit balance for a card
        
        Args:
            uuid: Card UUID
            credits: New credit balance
            
        Returns:
            Dict containing updated card information
        """
        print(f"🔄 Setting card {uuid} credits to {credits}")
        
        result = self._make_request("PUT", f"/cards/{uuid}/credits", {"credits": credits})
        
        if "error" not in result:
            print(f"✅ Credits updated successfully!")
            print(f"   New balance: {result.get('credits')} credits")
        else:
            print(f"❌ Failed to update credits: {result['error']}")
            
        return result
    
    def block_card(self, uuid: str) -> Dict[str, Any]:
        """
        Block a card from being used
        
        Args:
            uuid: Card UUID to block
            
        Returns:
            Dict containing operation result
        """
        print(f"🚫 Blocking card {uuid}")
        
        result = self._make_request("PUT", f"/cards/{uuid}/block")
        
        if "error" not in result:
            print(f"✅ Card blocked successfully!")
        else:
            print(f"❌ Failed to block card: {result['error']}")
            
        return result
    
    def unblock_card(self, uuid: str) -> Dict[str, Any]:
        """
        Unblock a previously blocked card
        
        Args:
            uuid: Card UUID to unblock
            
        Returns:
            Dict containing operation result
        """
        print(f"✅ Unblocking card {uuid}")
        
        result = self._make_request("PUT", f"/cards/{uuid}/unblock")
        
        if "error" not in result:
            print(f"✅ Card unblocked successfully!")
        else:
            print(f"❌ Failed to unblock card: {result['error']}")
            
        return result
    
    def get_card_info(self, uuid: str) -> Dict[str, Any]:
        """
        Get detailed information about a card
        
        Args:
            uuid: Card UUID
            
        Returns:
            Dict containing card information
        """
        result = self._make_request("GET", f"/cards/{uuid}")
        
        if "error" not in result:
            print(f"📋 Card Information:")
            print(f"   UUID: {result.get('uuid')}")
            print(f"   Name: {result.get('name')}")
            print(f"   Credits: {result.get('credits')}")
            print(f"   Status: {'Active' if result.get('is_active') else 'Blocked'}")
            print(f"   Created: {result.get('created_at')}")
            print(f"   Last Used: {result.get('last_used') or 'Never'}")
        else:
            print(f"❌ Card not found: {result['error']}")
            
        return result
    
    def list_all_cards(self) -> List[Dict[str, Any]]:
        """
        Get a list of all cards in the system
        
        Returns:
            List of card dictionaries
        """
        result = self._make_request("GET", "/cards/")
        
        if "error" not in result:
            print(f"📋 Found {len(result)} cards:")
            for card in result:
                status = "Active" if card.get('is_active') else "Blocked"
                print(f"   {card.get('uuid')}: {card.get('name')} ({card.get('credits')} credits) - {status}")
        else:
            print(f"❌ Failed to get cards: {result['error']}")
            
        return result if "error" not in result else []

    # ============================================================================
    # MACHINE MANAGEMENT FUNCTIONS  
    # ============================================================================
    
    def create_machine(self, machine_id: str, name: str, location: str = None, 
                      cost_per_play: int = 2) -> Dict[str, Any]:
        """
        Create a new arcade machine in the system
        
        Args:
            machine_id: Unique identifier for the machine (e.g., "PINBALL_01")
            name: Display name for the machine
            location: Physical location of the machine (optional)
            cost_per_play: Credits required per play (default: 2)
            
        Returns:
            Dict containing machine information or error details
        """
        print(f"🎮 Creating machine: {machine_id} ({name})")
        
        machine_data = {
            "id": machine_id.upper(),  # Standardize to uppercase
            "name": name,
            "location": location or "Arcade Floor",
            "cost_per_play": cost_per_play
        }
        
        result = self._make_request("POST", "/machines/", machine_data)
        
        if "error" not in result:
            print(f"✅ Machine created successfully!")
            print(f"   ID: {result.get('id')}")
            print(f"   Name: {result.get('name')}")
            print(f"   Location: {result.get('location')}")
            print(f"   Cost per play: {result.get('cost_per_play')} credits")
        else:
            print(f"❌ Failed to create machine: {result['error']}")
            
        return result
    
    def update_machine_cost(self, machine_id: str, new_cost: int) -> Dict[str, Any]:
        """
        Update the cost per play for a machine
        
        Args:
            machine_id: Machine ID to update
            new_cost: New cost per play in credits
            
        Returns:
            Dict containing operation result
        """
        print(f"💰 Updating {machine_id} cost to {new_cost} credits")
        
        if new_cost <= 0:
            print("❌ Cost must be positive")
            return {"error": "Cost must be positive"}
        
        result = self._make_request("PUT", f"/machines/{machine_id}/cost", {"cost": new_cost})
        
        if "error" not in result:
            print(f"✅ Machine cost updated successfully!")
        else:
            print(f"❌ Failed to update cost: {result['error']}")
            
        return result
    
    def toggle_machine_status(self, machine_id: str) -> Dict[str, Any]:
        """
        Toggle machine between active and inactive status
        
        Args:
            machine_id: Machine ID to toggle
            
        Returns:
            Dict containing operation result
        """
        print(f"🔄 Toggling status for machine {machine_id}")
        
        result = self._make_request("PUT", f"/machines/{machine_id}/toggle")
        
        if "error" not in result:
            print(f"✅ Machine status toggled successfully!")
            print(f"   {result.get('message', 'Status changed')}")
        else:
            print(f"❌ Failed to toggle machine: {result['error']}")
            
        return result
    
    def get_machine_info(self, machine_id: str) -> Dict[str, Any]:
        """
        Get detailed information about a machine
        
        Args:
            machine_id: Machine ID
            
        Returns:
            Dict containing machine information
        """
        result = self._make_request("GET", f"/machines/{machine_id}")
        
        if "error" not in result:
            print(f"🎮 Machine Information:")
            print(f"   ID: {result.get('id')}")
            print(f"   Name: {result.get('name')}")
            print(f"   Location: {result.get('location')}")
            print(f"   Cost per play: {result.get('cost_per_play')} credits")
            print(f"   Status: {'Active' if result.get('is_active') else 'Inactive'}")
        else:
            print(f"❌ Machine not found: {result['error']}")
            
        return result
    
    def list_all_machines(self) -> List[Dict[str, Any]]:
        """
        Get a list of all machines in the system
        
        Returns:
            List of machine dictionaries
        """
        result = self._make_request("GET", "/machines/")
        
        if "error" not in result:
            print(f"🎮 Found {len(result)} machines:")
            for machine in result:
                status = "Active" if machine.get('is_active') else "Inactive"
                print(f"   {machine.get('id')}: {machine.get('name')} "
                      f"({machine.get('cost_per_play')} credits) - {status}")
        else:
            print(f"❌ Failed to get machines: {result['error']}")
            
        return result if "error" not in result else []

    # ============================================================================
    # BULK OPERATIONS
    # ============================================================================
    
    def create_multiple_cards(self, card_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Create multiple cards at once
        
        Args:
            card_list: List of dictionaries with 'uuid', 'name', and optional 'credits'
            
        Returns:
            List of results for each card creation
        """
        print(f"🏷️  Creating {len(card_list)} cards...")
        
        results = []
        for card_data in card_list:
            uuid = card_data.get('uuid')
            name = card_data.get('name')
            credits = card_data.get('credits', 0)
            
            if not uuid or not name:
                print(f"❌ Skipping card with missing UUID or name: {card_data}")
                results.append({"error": "Missing UUID or name"})
                continue
                
            result = self.create_card(uuid, name, credits)
            results.append(result)
            
        successful = len([r for r in results if "error" not in r])
        print(f"✅ Successfully created {successful}/{len(card_list)} cards")
        
        return results
    
    def create_multiple_machines(self, machine_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Create multiple machines at once
        
        Args:
            machine_list: List of dictionaries with machine data
            
        Returns:
            List of results for each machine creation
        """
        print(f"🎮 Creating {len(machine_list)} machines...")
        
        results = []
        for machine_data in machine_list:
            machine_id = machine_data.get('id')
            name = machine_data.get('name')
            location = machine_data.get('location')
            cost = machine_data.get('cost_per_play', 2)
            
            if not machine_id or not name:
                print(f"❌ Skipping machine with missing ID or name: {machine_data}")
                results.append({"error": "Missing ID or name"})
                continue
                
            result = self.create_machine(machine_id, name, location, cost)
            results.append(result)
            
        successful = len([r for r in results if "error" not in r])
        print(f"✅ Successfully created {successful}/{len(machine_list)} machines")
        
        return results

    # ============================================================================
    # UTILITY FUNCTIONS
    # ============================================================================
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get overall system statistics"""
        result = self._make_request("GET", "/stats/overview")
        
        if "error" not in result:
            print("📊 System Overview:")
            cards = result.get('cards', {})
            machines = result.get('machines', {})
            transactions = result.get('transactions', {})
            
            print(f"   Cards: {cards.get('total', 0)} total, {cards.get('active', 0)} active")
            print(f"   Machines: {machines.get('total', 0)} total, {machines.get('active', 0)} active")
            print(f"   Transactions: {transactions.get('total_plays', 0)} total plays")
            print(f"   Today: {transactions.get('today_plays', 0)} plays")
        else:
            print(f"❌ Failed to get stats: {result['error']}")
            
        return result


# ============================================================================
# STANDALONE FUNCTIONS (for simple usage without class)
# ============================================================================

def add_card(uuid: str, name: str, credits: int = 0, api_url: str = "http://localhost:8000") -> bool:
    """
    Simple function to add a card
    
    Args:
        uuid: Card UUID (hex string)
        name: Cardholder name
        credits: Initial credits (default: 0)
        api_url: API server URL
        
    Returns:
        True if successful, False otherwise
    """
    admin = ArcadeAdmin(api_url)
    result = admin.create_card(uuid, name, credits)
    return "error" not in result

def add_machine(machine_id: str, name: str, location: str = "Arcade Floor", 
                cost: int = 2, api_url: str = "http://localhost:8000") -> bool:
    """
    Simple function to add a machine
    
    Args:
        machine_id: Unique machine identifier
        name: Machine display name
        location: Physical location
        cost: Credits per play
        api_url: API server URL
        
    Returns:
        True if successful, False otherwise
    """
    admin = ArcadeAdmin(api_url)
    result = admin.create_machine(machine_id, name, location, cost)
    return "error" not in result

def add_credits(uuid: str, amount: int, api_url: str = "http://localhost:8000") -> bool:
    """
    Simple function to add credits to a card
    
    Args:
        uuid: Card UUID
        amount: Credits to add
        api_url: API server URL
        
    Returns:
        True if successful, False otherwise
    """
    admin = ArcadeAdmin(api_url)
    result = admin.add_credits_to_card(uuid, amount)
    return "error" not in result


# ============================================================================
# EXAMPLE USAGE AND DEMO FUNCTIONS
# ============================================================================

def demo_setup():
    """Demonstration of setting up a complete arcade system"""
    print("🚀 Setting up demo arcade system...")
    
    # Initialize admin interface
    admin = ArcadeAdmin("http://localhost:8000")
    
    # Create some demo machines
    demo_machines = [
        {"id": "PINBALL_01", "name": "Medieval Madness", "location": "Main Floor", "cost_per_play": 3},
        {"id": "RACING_01", "name": "Street Fighter Racing", "location": "Racing Corner", "cost_per_play": 4},
        {"id": "SHOOTER_01", "name": "Galactic Defense", "location": "Shooter Alley", "cost_per_play": 2},
        {"id": "H20_MACHINE", "name": "H20 Water Game", "location": "Kids Area", "cost_per_play": 6},
        {"id": "BASKETBALL", "name": "Hoops Challenge", "location": "Sports Zone", "cost_per_play": 1},
    ]
    
    # Create some demo cards
    demo_cards = [
        {"uuid": "A1B2C3D4", "name": "John Doe", "credits": 20},
        {"uuid": "E5F6G7H8", "name": "Jane Smith", "credits": 15},
        {"uuid": "I9J0K1L2", "name": "Bob Wilson", "credits": 10},
        {"uuid": "M3N4O5P6", "name": "Alice Brown", "credits": 25},
        {"uuid": "Q7R8S9T0", "name": "Charlie Green", "credits": 5},
    ]
    
    print("\n" + "="*50)
    print("Creating demo machines...")
    admin.create_multiple_machines(demo_machines)
    
    print("\n" + "="*50)
    print("Creating demo cards...")
    admin.create_multiple_cards(demo_cards)
    
    print("\n" + "="*50)
    print("System setup complete!")
    admin.get_system_stats()

