"""
WhatsApp Connection Worker
==========================

This worker bridges Django (ORM) with Neonize (WhatsApp engine).
It's tenant-aware and manages WhatsApp connections for all active accounts.

Usage:
    python whatsapp_worker.py

Environment Variables Required:
    DATABASE_URL: PostgreSQL DSN (e.g., postgresql://user:pass@host/db)
    DJANGO_SETTINGS_MODULE: Django settings module (usually 'config.settings')
"""

import asyncio
import logging
import os
import sys
import signal
import django
from pathlib import Path
from typing import Dict, List

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add backend to path so we can import Django modules
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.conf import settings
from integrations.models import WhatsAppAccount
from config.utils import get_database_url

# Import Neonize after Django setup
try:
    from neonize.aioze.client import NewAClient
    from neonize.aioze.events import QRDataEv, ConnectedEv, DisconnectedEv
except ImportError:
    logger.error("Neonize library not installed. Install with: pip install neonize")
    sys.exit(1)


class WhatsAppWorker:
    """
    Manages WhatsApp connections for all tenants.
    
    This worker:
    1. Reads WhatsApp accounts from the public database
    2. Initializes connections using Neonize
    3. Captures QR codes and saves to database
    4. Tracks connection status
    """

    def __init__(self):
        self.active_clients: Dict[int, NewAClient] = {}
        self.running = True
        self.db_url = get_database_url()

    async def start_whatsapp_session(self, account: WhatsAppAccount) -> None:
        """
        Initialize and manage a WhatsApp connection for a single account.
        
        Args:
            account: WhatsAppAccount instance from database
        """
        try:
            logger.info(
                f"Starting WhatsApp session for {account.phone_number} "
                f"(Tenant: {account.tenant.name}, Session: {account.session_id})"
            )

            # Initialize Neonize client with DATABASE_URL and session ID
            client = NewAClient(
                self.db_url,
                props=account.session_id,  # Unique session per account
            )

            # Store reference for later management
            self.active_clients[account.id] = client

            @client.event(QRDataEv)
            async def on_qr(client, data: str) -> None:
                """
                Handle QR code generation event.
                Save QR data to database so frontend can display it.
                """
                try:
                    logger.info(f"New QR code generated for {account.phone_number}")

                    # Refresh from database to avoid stale data
                    account.refresh_from_db()

                    # Save QR code data
                    account.qr_code_data = data
                    account.status = 'CONNECTING'
                    account.save()

                    logger.info(
                        f"QR code saved to database for {account.phone_number} "
                        f"(Tenant: {account.tenant.name})"
                    )
                except Exception as e:
                    logger.error(
                        f"Error saving QR code for {account.phone_number}: {str(e)}"
                    )

            @client.event(ConnectedEv)
            async def on_connected(client, event) -> None:
                """
                Handle successful connection event.
                Update status and clear QR code from database.
                """
                try:
                    logger.info(f"✅ Connected: {account.phone_number}")

                    # Refresh from database
                    account.refresh_from_db()

                    # Mark as connected and clear QR
                    account.status = 'CONNECTED'
                    account.qr_code_data = None
                    account.last_connected = django.utils.timezone.now()
                    account.save()

                    logger.info(
                        f"Status updated to CONNECTED for {account.phone_number} "
                        f"(Tenant: {account.tenant.name})"
                    )
                except Exception as e:
                    logger.error(
                        f"Error updating status for {account.phone_number}: {str(e)}"
                    )

            @client.event(DisconnectedEv)
            async def on_disconnected(client, event) -> None:
                """
                Handle disconnection event.
                Update status and log the event.
                """
                try:
                    logger.warning(
                        f"❌ Disconnected: {account.phone_number} "
                        f"(Reason: {getattr(event, 'reason', 'unknown')})"
                    )

                    # Refresh from database
                    account.refresh_from_db()

                    # Mark as disconnected
                    account.status = 'DISCONNECTED'
                    account.qr_code_data = None
                    account.save()

                    logger.info(
                        f"Status updated to DISCONNECTED for {account.phone_number} "
                        f"(Tenant: {account.tenant.name})"
                    )
                except Exception as e:
                    logger.error(
                        f"Error updating disconnect status for {account.phone_number}: {str(e)}"
                    )

            # Connect to WhatsApp
            await client.connect()

        except Exception as e:
            logger.error(
                f"Failed to start WhatsApp session for {account.phone_number}: {str(e)}",
                exc_info=True
            )
            # Mark account as disconnected on error
            try:
                account.refresh_from_db()
                account.status = 'DISCONNECTED'
                account.qr_code_data = None
                account.save()
            except Exception as update_error:
                logger.error(f"Failed to update account status: {str(update_error)}")

    async def start_all_sessions(self) -> None:
        """
        Load all active WhatsApp accounts and start their connections.
        Runs all connections concurrently.
        """
        try:
            # Fetch all accounts from public table
            accounts = WhatsAppAccount.objects.select_related('tenant').all()

            if not accounts.exists():
                logger.warning("No WhatsApp accounts found in database")
                return

            logger.info(f"Found {accounts.count()} WhatsApp account(s) to manage")

            # Start all connections concurrently
            tasks = [
                self.start_whatsapp_session(account)
                for account in accounts
            ]

            # Run all tasks and wait for completion or interruption
            await asyncio.gather(*tasks, return_exceptions=True)

        except Exception as e:
            logger.error(f"Error in start_all_sessions: {str(e)}", exc_info=True)

    async def reload_accounts(self) -> None:
        """
        Periodically check for new accounts to connect.
        This allows hot-adding accounts without restarting the worker.
        """
        while self.running:
            try:
                await asyncio.sleep(30)  # Check every 30 seconds

                current_ids = set(self.active_clients.keys())
                db_ids = set(
                    WhatsAppAccount.objects.values_list('id', flat=True)
                )

                # Find new accounts to connect
                new_accounts = db_ids - current_ids
                if new_accounts:
                    logger.info(f"Detected {len(new_accounts)} new account(s)")
                    for account_id in new_accounts:
                        try:
                            account = WhatsAppAccount.objects.get(id=account_id)
                            await self.start_whatsapp_session(account)
                        except WhatsAppAccount.DoesNotExist:
                            logger.warning(f"Account {account_id} not found")

            except asyncio.CancelledError:
                logger.info("Account reload task cancelled")
                break
            except Exception as e:
                logger.error(f"Error in reload_accounts: {str(e)}", exc_info=True)

    def handle_shutdown(self, signum, frame):
        """
        Gracefully handle shutdown signals.
        """
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False

    async def run(self) -> None:
        """
        Main entry point for the worker.
        Starts all sessions and handles account reloads.
        """
        try:
            logger.info("WhatsApp Worker starting...")
            logger.info(f"Database: {self.db_url.split('@')[1] if '@' in self.db_url else 'unknown'}")

            # Start all sessions
            session_task = asyncio.create_task(self.start_all_sessions())

            # Start reload checker
            reload_task = asyncio.create_task(self.reload_accounts())

            # Wait for completion
            await asyncio.gather(session_task, reload_task)

        except KeyboardInterrupt:
            logger.info("Worker interrupted by user")
        except Exception as e:
            logger.error(f"Fatal error in worker: {str(e)}", exc_info=True)
            raise


def main():
    """
    Entry point for the WhatsApp worker script.
    """
    logger.info("=" * 70)
    logger.info("WhatsApp Connection Worker - Neonize Integration")
    logger.info(f"Django Settings: {settings.SETTINGS_MODULE}")
    logger.info(f"Database: Using DATABASE_URL from environment")
    logger.info("=" * 70)

    # Initialize worker
    worker = WhatsAppWorker()

    # Setup signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, worker.handle_shutdown)
    signal.signal(signal.SIGTERM, worker.handle_shutdown)

    # Run the worker
    try:
        asyncio.run(worker.run())
    except KeyboardInterrupt:
        logger.info("Worker stopped")
    except Exception as e:
        logger.error(f"Worker crashed: {str(e)}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
