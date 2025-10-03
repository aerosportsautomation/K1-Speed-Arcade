import gc
import json
import time

import network
import st7789
import urequests
from machine import SPI, Pin
from mfrc522 import MFRC522
from text_display import TextDisplay

WIFI_SSID = "K1 Speed"
WIFI_PASSWORD = "K1speed@2025"
API_BASE_URL = "http://192.168.1.218:8000"
API_KEY = "b825571844decde2ef8cb66c0a5ab62837bdfcdb1392567b4ebb0f0b56806123"
MACHINE_ID = ""

MASTER_CARDS = ["93D7F704" "C394F704", "29B6F804", "6DD2F404", "AA16F504", "E34B3111"]


class ArcadeSystem:
    def __init__(self):
        self.display = None
        self.text_display = None
        self.rfid_reader = None
        self.relay_pin = Pin(22, Pin.OUT)
        self.relay_pin.off()

        self.wifi_connected = False
        self.api_available = False
        self.offline_mode = False
        self.machine_cost = 2
        self.current_state = "INIT"

        self.last_card = None
        self.last_time = 0

        self.last_api_check = 0
        self.api_check_interval = 60

        self.BLACK = st7789.BLACK
        self.WHITE = st7789.WHITE
        self.GREEN = st7789.GREEN
        self.RED = st7789.RED
        self.BLUE = st7789.BLUE
        self.YELLOW = st7789.YELLOW
        self.CYAN = st7789.CYAN
        self.MAGENTA = st7789.MAGENTA

    def get_auth_headers(self):
        """Get headers with API key authentication"""
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        }

    def setup_display(self):
        """Initialize the ST7789 display"""
        print("🖥️  Setting up display...")

        spi = SPI(2, baudrate=20000000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(23))

        self.display = st7789.ST7789(
            spi=spi,
            width=240,
            height=320,
            reset=Pin(4, Pin.OUT),
            dc=Pin(2, Pin.OUT),
            cs=Pin(5, Pin.OUT),
            backlight=Pin(15, Pin.OUT),
            rotation=1,
            color_order=st7789.RGB,
        )

        self.display.init()
        Pin(15, Pin.OUT).on()

        self.text_display = TextDisplay(self.display)
        self.text_display.clear_screen(self.BLACK)

        print("✅ Display initialized")

    def setup_rfid(self):
        """Initialize the RFID reader - EXACT same setup as V0.1"""
        print("🏷️  Setting up RFID reader...")
        spi = SPI(
            1,
            baudrate=1000000,
            polarity=0,
            phase=0,
            sck=Pin(14),
            mosi=Pin(13),
            miso=Pin(12),
        )

        sda = Pin(21, Pin.OUT)
        irq_pin = Pin(19, Pin.IN, Pin.PULL_UP)

        self.rfid_reader = MFRC522(spi, sda)
        self.rfid_reader.irq_pin = irq_pin
        self.rfid_reader.card_detected = False

        def irq_handler(pin):
            self.rfid_reader.card_detected = True

        irq_pin.irq(trigger=Pin.IRQ_FALLING, handler=irq_handler)
        print("✅ RFID reader initialized")

    def connect_wifi(self):
        """Connect to WiFi network"""
        print("📶 Connecting to WiFi...")
        self.show_connecting_screen()

        wlan = network.WLAN(network.STA_IF)
        wlan.active(True)

        if not wlan.isconnected():
            wlan.connect(WIFI_SSID, WIFI_PASSWORD)

            timeout = 20
            while not wlan.isconnected() and timeout > 0:
                time.sleep(1)
                timeout -= 1
                print(f"Connecting... {timeout}s remaining")

        if wlan.isconnected():
            self.wifi_connected = True
            print(f"✅ Connected to WiFi: {wlan.ifconfig()[0]}")
            return True
        else:
            print("❌ Failed to connect to WiFi")
            self.wifi_connected = False
            return False

    def check_api_availability(self):
        """Check if API is available with authentication"""
        if not self.wifi_connected:
            self.api_available = False
            return False

        try:
            url = f"{API_BASE_URL}/health"
            response = urequests.get(url, timeout=5)

            if response.status_code == 200:
                self.api_available = True
                response.close()
                print("✅ API is available")
                return True
            else:
                self.api_available = False
                response.close()
                print(f"❌ API health check failed: {response.status_code}")
                return False

        except Exception as e:
            print(f"❌ API check failed: {e}")
            self.api_available = False
            return False

    def get_machine_info(self):
        """Fetch machine information from API with authentication"""
        if not self.api_available:
            return False

        try:
            url = f"{API_BASE_URL}/machines/"
            headers = self.get_auth_headers()
            response = urequests.get(url, headers=headers, timeout=10)

            if response.status_code == 200:
                machines = json.loads(response.text)
                for machine in machines:
                    if machine["id"] == MACHINE_ID:
                        self.machine_cost = machine["cost_per_play"]
                        print(f"✅ Machine cost: {self.machine_cost} credits")
                        response.close()
                        return True

                print("⚠️  Machine not found, creating new machine...")
                response.close()
                return self.create_machine()

            elif response.status_code == 401:
                print("❌ API Authentication failed - Invalid API key")
                response.close()
                return False
            else:
                print(f"❌ Failed to fetch machine info: {response.status_code}")
                response.close()
                return False

        except Exception as e:
            print(f"❌ Error fetching machine info: {e}")
            return False

    def create_machine(self):
        """Create machine in database if it doesn't exist with authentication"""
        if not self.api_available:
            return False

        try:
            url = f"{API_BASE_URL}/machines/"
            data = {
                "id": MACHINE_ID,
                "name": MACHINE_ID.replace("_", " ").title(),
                "location": "Arcade Floor",
                "cost_per_play": 2,
            }

            headers = self.get_auth_headers()
            response = urequests.post(
                url, data=json.dumps(data), headers=headers, timeout=10
            )

            if response.status_code == 200:
                machine_data = json.loads(response.text)
                self.machine_cost = machine_data["cost_per_play"]
                print(f"✅ Machine created with cost: {self.machine_cost} credits")
                response.close()
                return True
            elif response.status_code == 401:
                print("❌ API Authentication failed - Invalid API key")
                response.close()
                self.machine_cost = 2
                return False
            else:
                print(
                    f"⚠️  Could not create machine (status: {response.status_code}), using default cost"
                )
                response.close()
                self.machine_cost = 2
                return False

        except Exception as e:
            print(f"❌ Error creating machine: {e}")
            self.machine_cost = 2
            return False

    def is_master_card(self, card_uuid):
        """Check if the card is a master card"""
        return card_uuid in MASTER_CARDS

    def validate_card(self, card_uuid):
        """Validate card with API and deduct credits with authentication"""
        if not self.api_available:
            return {"valid": False, "message": "API not available"}

        try:
            url = f"{API_BASE_URL}/validate"
            data = {"uuid": card_uuid, "machine_id": MACHINE_ID}

            headers = self.get_auth_headers()
            response = urequests.post(
                url, data=json.dumps(data), headers=headers, timeout=10
            )

            if response.status_code == 200:
                result = json.loads(response.text)
                response.close()
                return result
            elif response.status_code == 401:
                print("❌ API Authentication failed - Invalid API key")
                response.close()
                return {"valid": False, "message": "Authentication Error"}
            else:
                print(f"❌ API validation failed: {response.status_code}")
                response.close()
                return {"valid": False, "message": "API Error"}

        except Exception as e:
            print(f"❌ Error validating card: {e}")
            return {"valid": False, "message": "Connection Error"}

    def format_uid(self, raw_uid):
        """Format UID exactly like V0.1"""
        return "%02X%02X%02X%02X" % (raw_uid[0], raw_uid[1], raw_uid[2], raw_uid[3])

    def show_connecting_screen(self):
        """Display connecting to WiFi screen"""
        self.text_display.clear_screen(self.BLACK)

        self.text_display.write_text("Connecting", 25, 100, 16, self.YELLOW)
        self.text_display.write_text("to WiFi...", 25, 130, 16, self.YELLOW)

    def show_offline_mode_screen(self):
        """Display offline mode screen"""
        self.text_display.clear_screen(self.RED)

        self.text_display.write_bitmap_text(
            "OFFLINE MODE", 10, 80, st7789.WHITE, st7789.RED, 2
        )
        self.text_display.write_bitmap_text(
            "Master cards", 10, 120, st7789.WHITE, st7789.RED, 2
        )
        self.text_display.write_bitmap_text(
            "only", 10, 160, st7789.WHITE, st7789.RED, 2
        )
        self.text_display.write_bitmap_text(
            "Tap master card", 10, 220, st7789.YELLOW, st7789.RED, 1
        )
        self.text_display.write_bitmap_text(
            "to play", 10, 250, st7789.YELLOW, st7789.RED, 1
        )

    def show_wifi_error_screen(self):
        """Display WiFi connection error screen"""
        self.text_display.clear_screen(self.RED)

        self.text_display.write_bitmap_text(
            "WiFi Error", 10, 100, st7789.WHITE, st7789.RED, 2
        )
        self.text_display.write_bitmap_text(
            "Connection", 10, 140, st7789.WHITE, st7789.RED, 2
        )
        self.text_display.write_bitmap_text(
            "Failed", 10, 180, st7789.WHITE, st7789.RED, 2
        )

    def show_api_error_screen(self):
        """Display API connection error screen"""
        self.text_display.clear_screen(self.RED)

        self.text_display.write_bitmap_text(
            "API Error", 10, 100, st7789.WHITE, st7789.RED, 2
        )
        self.text_display.write_bitmap_text(
            "Server not", 10, 140, st7789.WHITE, st7789.RED, 2
        )
        self.text_display.write_bitmap_text(
            "responding", 10, 180, st7789.WHITE, st7789.RED, 2
        )

    def show_auth_error_screen(self):
        """Display authentication error screen"""
        self.text_display.clear_screen(self.RED)

        self.text_display.write_bitmap_text(
            "AUTH ERROR", 10, 100, st7789.WHITE, st7789.RED, 2
        )
        self.text_display.write_bitmap_text(
            "Invalid", 10, 140, st7789.WHITE, st7789.RED, 2
        )
        self.text_display.write_bitmap_text(
            "API Key", 10, 180, st7789.WHITE, st7789.RED, 2
        )

    def show_ready_screen(self):
        """Display ready to tap screen"""

        gc.collect()
        self.text_display.clear_screen(self.BLACK)

        self.text_display.write_text("K1 Speed", 80, 10, 25, self.CYAN)

        if self.offline_mode:
            self.text_display.write_bitmap_text(
                "OFFLINE", 150, 50, st7789.RED, st7789.BLACK, 1
            )
        else:
            self.text_display.write_bitmap_text(
                "ONLINE", 150, 50, st7789.GREEN, st7789.BLACK, 1
            )

        self.text_display.write_bitmap_text(
            "Credit Per/Game:", 15, 70, st7789.GREEN, st7789.BLACK, 2
        )

        if not self.offline_mode:

            if self.machine_cost > 9:
                x_pos = 85
                self.text_display.write_big_number_preset(
                    str(self.machine_cost), x_pos, 100, "huge", self.YELLOW
                )
            else:
                x_pos = 120
                self.text_display.write_big_number_preset(
                    str(self.machine_cost), x_pos, 100, "huge", self.YELLOW
                )
        else:
            self.text_display.write_bitmap_text(
                "FREE", 70, 160, st7789.YELLOW, st7789.BLACK, 3
            )

        if self.offline_mode:
            self.text_display.write_bitmap_text(
                "Tap master card to play", 15, 300, st7789.WHITE, st7789.BLACK, 1
            )
        else:
            self.text_display.write_bitmap_text(
                "Tap your card on K1speed.", 25, 300, st7789.WHITE, st7789.BLACK, 1
            )

    def show_processing_screen(self, uid):
        """Display processing screen with card UID"""
        self.text_display.clear_screen(self.BLACK)

        self.text_display.write_bitmap_text(
            "Processing...", 50, 80, st7789.WHITE, st7789.BLACK, 2
        )
        self.text_display.write_bitmap_text(
            "Please wait", 50, 110, st7789.WHITE, st7789.BLACK, 2
        )

    def show_master_card_success_screen(self):
        """Display master card success screen"""
        self.text_display.clear_screen(self.GREEN)

        self.text_display.write_bitmap_text(
            "MASTER CARD", 25, 35, st7789.BLACK, st7789.GREEN, 2
        )
        self.text_display.write_bitmap_text(
            "ACCEPTED", 25, 65, st7789.BLACK, st7789.GREEN, 2
        )

        self.text_display.write_bitmap_text(
            "FREE PLAY", 10, 130, st7789.BLACK, st7789.GREEN, 3
        )

        self.text_display.write_bitmap_text(
            "Enjoy your game!", 50, 200, st7789.WHITE, st7789.GREEN, 1
        )

    def show_success_screen(self, credits_remaining):
        self.text_display.clear_screen(self.GREEN)

        self.text_display.write_bitmap_text(
            "GAME STARTED!", 60, 10, st7789.BLACK, st7789.GREEN, 2
        )
        self.text_display.write_bitmap_text(
            "Credits Left:", 60, 40, st7789.BLACK, st7789.GREEN, 2
        )

        if credits_remaining > 99:
            x_pos = 50
        else:
            x_pos = 85

        self.text_display.write_big_number_preset(
            str(credits_remaining), x_pos, 60, "huge", self.BLACK
        )

        self.text_display.write_bitmap_text(
            "Enjoy your game!", 100, 200, st7789.WHITE, st7789.GREEN, 1
        )

    def show_error_screen(self, message):
        """Display error screen"""
        self.text_display.clear_screen(self.RED)

        if "Not enough credits" in message:
            self.show_no_credit()
        elif "Card not recognized" in message:
            self.show_card_not_detected()
        elif "Authentication" in message or "Invalid API key" in message:
            self.show_auth_error_screen()
        else:
            self.text_display.write_text("ERROR", 30, 50, 32, self.WHITE)
            words = message.split()
            start_y = 120
            line_spacing = 30

            for i, word in enumerate(words):
                y = start_y + i * line_spacing
                self.text_display.write_text(word, 30, y, 20, self.WHITE)

    def show_no_credit(self):
        """Display no credit error screen"""
        self.text_display.clear_screen(self.RED)

        self.text_display.write_text("Card rejected:", 0, 40, 8, self.WHITE)
        self.text_display.write_text("Please recharge ", 0, 80, 8, self.WHITE)
        self.text_display.write_text("your card.", 0, 120, 8, self.WHITE)

    def show_card_not_detected(self):
        """Display card not detected error screen"""
        self.text_display.clear_screen(self.RED)

        self.text_display.write_bitmap_text(
            "Card rejected:", 10, 120, st7789.WHITE, st7789.RED, 2
        )
        self.text_display.write_bitmap_text(
            "Invalid Card !", 10, 180, st7789.WHITE, st7789.RED, 2
        )

    def show_master_card_only_error(self):
        """Display master card only error screen"""
        self.text_display.clear_screen(self.RED)

        self.text_display.write_bitmap_text(
            "OFFLINE MODE", 10, 100, st7789.WHITE, st7789.RED, 2
        )
        self.text_display.write_bitmap_text(
            "Master cards", 10, 140, st7789.WHITE, st7789.RED, 2
        )
        self.text_display.write_bitmap_text(
            "only accepted", 10, 180, st7789.WHITE, st7789.RED, 2
        )

    def activate_game(self):
        """Activate the game by turning on relay"""
        print("🎮 Activating game...")
        self.relay_pin.on()
        time.sleep(0.5)
        self.relay_pin.off()
        print("✅ Game activated")

    def read_card_v01_method(self):
        """Read RFID card using EXACT same method as V0.1"""
        try:
            gc.collect()

            card_present = (
                hasattr(self.rfid_reader, "card_detected")
                and self.rfid_reader.card_detected
            )
            if card_present:
                self.rfid_reader.card_detected = False
                time.sleep(0.1)

            (status, tag_type) = self.rfid_reader.request(self.rfid_reader.REQIDL)

            if status == self.rfid_reader.OK:
                (status, raw_uid) = self.rfid_reader.anticoll()

                if status == self.rfid_reader.OK:
                    uid = self.format_uid(raw_uid)
                    current_time = time.time()

                    if uid != self.last_card or (current_time - self.last_time) > 3:
                        self.last_card = uid
                        self.last_time = current_time

                        print(f"📱 Card detected: {uid}")

                        if self.rfid_reader.select_tag(raw_uid) == self.rfid_reader.OK:
                            return uid
                        else:
                            print("❌ Card select error")
                            return None

            return None

        except Exception as e:
            print(f"❌ Error reading card: {e}")
            return None

    def determine_operating_mode(self):
        """Determine if system should operate in online or offline mode"""
        if not self.wifi_connected:
            print("📶 WiFi not available - switching to offline mode")
            self.offline_mode = True
            return False

        if not self.check_api_availability():
            print("🌐 API not available - switching to offline mode")
            self.offline_mode = True
            return False

        self.offline_mode = False
        return True

    def periodic_connectivity_check(self):
        """Periodically check connectivity when in offline mode"""
        current_time = time.time()

        if (
            self.offline_mode
            and (current_time - self.last_api_check) > self.api_check_interval
        ):
            self.last_api_check = current_time
            print("🔄 Checking connectivity...")

            if not self.wifi_connected:
                self.connect_wifi()

            if self.determine_operating_mode():
                print("✅ Connectivity restored - switching to online mode")
                self.get_machine_info()
                self.show_ready_screen()

    def run(self):
        """Main system loop"""
        print("🚀 Starting Enhanced Arcade System with API Authentication...")
        print(
            f"🔐 Using API Key: {API_KEY[:8]}..."
            if len(API_KEY) > 8
            else "🔐 API Key configured"
        )

        self.setup_display()
        self.setup_rfid()

        wifi_success = self.connect_wifi()

        if not wifi_success:
            self.show_wifi_error_screen()
            time.sleep(3)

        online_mode = self.determine_operating_mode()

        if not online_mode:
            if not self.wifi_connected:
                self.show_wifi_error_screen()
            else:
                self.show_api_error_screen()
            time.sleep(3)
            self.show_offline_mode_screen()
            time.sleep(3)
        else:
            if not self.get_machine_info():
                self.show_auth_error_screen()
                time.sleep(5)
                self.offline_mode = True
                self.show_offline_mode_screen()
                time.sleep(3)

        self.last_api_check = time.time()

        self.current_state = "READY"
        self.show_ready_screen()
        print(
            f"✅ System ready in {'ONLINE' if not self.offline_mode else 'OFFLINE'} mode. Waiting for cards..."
        )

        while True:
            try:
                gc.collect()

                current_time = time.time()

                self.periodic_connectivity_check()

                if self.current_state == "READY":
                    card_uuid = self.read_card_v01_method()

                    if card_uuid:
                        self.current_state = "PROCESSING"
                        self.show_processing_screen(card_uuid)
                        time.sleep(1)

                        if self.is_master_card(card_uuid):
                            print(f"🎯 Master card detected: {card_uuid}")
                            self.show_master_card_success_screen()
                            time.sleep(2)
                            self.activate_game()
                            self.show_ready_screen()

                        elif self.offline_mode:
                            print(f"⚠️  Regular card in offline mode: {card_uuid}")
                            self.show_master_card_only_error()
                            time.sleep(3)
                            self.show_ready_screen()

                        else:
                            result = self.validate_card(card_uuid)

                            if result.get("valid", False):
                                credits_remaining = result.get("credits_after", 0)
                                print(
                                    f"✅ Card validated! Credits: {credits_remaining}"
                                )
                                self.show_success_screen(credits_remaining)
                                time.sleep(2)

                                self.activate_game()
                                self.show_ready_screen()

                            else:
                                error_msg = result.get("message", "Unknown error")
                                print(f"❌ Card rejected: {error_msg}")

                                if (
                                    "API" in error_msg
                                    or "Connection" in error_msg
                                    or "Authentication" in error_msg
                                ):
                                    self.offline_mode = True
                                    if "Authentication" in error_msg:
                                        self.show_auth_error_screen()
                                    else:
                                        self.show_api_error_screen()
                                    time.sleep(3)
                                    self.show_offline_mode_screen()
                                    time.sleep(3)
                                else:
                                    self.show_error_screen(error_msg)
                                    time.sleep(3)

                                self.show_ready_screen()

                        self.current_state = "READY"

                if time.time() - self.last_time > 30 and self.last_card is not None:
                    self.show_ready_screen()
                    self.last_card = None

                time.sleep(0.1)

            except KeyboardInterrupt:
                print("\n🛑 System stopped by user")
                break
            except Exception as e:
                print(f"❌ Unexpected error: {e}")
                self.show_error_screen("System Error")
                time.sleep(3)
                self.current_state = "READY"
                self.show_ready_screen()

        self.relay_pin.off()
        self.text_display.clear_screen(self.BLACK)
        print("👋 Enhanced Arcade System shutdown complete")


if __name__ == "__main__":
    gc.collect()

    arcade = ArcadeSystem()
    arcade.run()
