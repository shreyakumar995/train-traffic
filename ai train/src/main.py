"""
Main entry point for the Indian Railways Traffic Management System.
Coordinates all components and provides system startup/shutdown.
"""

import asyncio
import logging
import signal
import sys
from typing import List
import uvicorn
from contextlib import asynccontextmanager

from .api.railway_api import app
from .decision_support.decision_engine import DecisionEngine
from .monitoring.performance_monitor import performance_monitor
from .monitoring.audit_system import audit_logger


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('railway_system.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


class RailwaySystem:
    """Main system coordinator for the railway traffic management system."""
    
    def __init__(self):
        self.decision_engine = DecisionEngine()
        self.performance_monitor = performance_monitor
        self.audit_logger = audit_logger
        self.dashboard = None
        self.api_server = None
        self.running = False
        
        # Background tasks
        self.background_tasks: List[asyncio.Task] = []
    
    async def start(self):
        """Start the railway traffic management system."""
        if self.running:
            logger.warning("System is already running")
            return
        
        logger.info("Starting Indian Railways Traffic Management System")
        
        try:
            # Start performance monitoring
            await self.performance_monitor.start_monitoring()
            logger.info("Performance monitoring started")
            
            # Start decision support system
            # In a real system, this would be started for each controller
            # For demo purposes, we'll start with a sample controller
            from ..models.railway_models import SectionController
            
            sample_controller = SectionController(
                id="demo_controller",
                name="Demo Section Controller",
                section_id="demo_section",
                managed_stations=["Delhi Central", "Ghaziabad"],
                managed_tracks=["track_001"]
            )
            
            # Start decision support monitoring
            decision_task = asyncio.create_task(
                self.decision_engine.start_monitoring(sample_controller)
            )
            self.background_tasks.append(decision_task)
            logger.info("Decision support system started")
            
            # Log system startup
            self.audit_logger.log_system_alert(
                alert_type="system_startup",
                message="Railway Traffic Management System started successfully",
                severity="low"
            )
            
            self.running = True
            logger.info("System startup completed successfully")
            
        except Exception as e:
            logger.error(f"Failed to start system: {e}")
            await self.stop()
            raise
    
    async def stop(self):
        """Stop the railway traffic management system."""
        if not self.running:
            return
        
        logger.info("Stopping Indian Railways Traffic Management System")
        
        try:
            # Cancel background tasks
            for task in self.background_tasks:
                task.cancel()
            
            # Stop performance monitoring
            await self.performance_monitor.stop_monitoring()
            logger.info("Performance monitoring stopped")
            
            # Log system shutdown
            self.audit_logger.log_system_alert(
                alert_type="system_shutdown",
                message="Railway Traffic Management System stopped",
                severity="low"
            )
            
            self.running = False
            logger.info("System shutdown completed")
            
        except Exception as e:
            logger.error(f"Error during system shutdown: {e}")
    
    def start_api_server(self, host: str = "0.0.0.0", port: int = 8000):
        """Start the API server."""
        logger.info(f"Starting API server on {host}:{port}")
        uvicorn.run(app, host=host, port=port, log_level="info")
    
    def start_dashboard(self, port: int = 8050):
        """Start the web dashboard."""
        logger.info(f"Starting web dashboard on port {port}")
        try:
            # Lazy import to avoid hard dependency when running API-only mode
            from .ui.dashboard import RailwayDashboard  # type: ignore
        except Exception as import_error:
            logger.error(f"Failed to import dashboard module: {import_error}")
            raise

        self.dashboard = RailwayDashboard()
        self.dashboard.run(debug=False, port=port)


# Global system instance
railway_system = RailwaySystem()


def signal_handler(signum, frame):
    """Handle shutdown signals."""
    logger.info(f"Received signal {signum}, shutting down...")
    asyncio.create_task(railway_system.stop())
    sys.exit(0)


async def main():
    """Main application entry point."""
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Start the system
        await railway_system.start()
        
        # Keep the system running
        while railway_system.running:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
    except Exception as e:
        logger.error(f"System error: {e}")
    finally:
        await railway_system.stop()


def run_api_server():
    """Run the API server."""
    railway_system.start_api_server()


def run_dashboard():
    """Run the web dashboard."""
    railway_system.start_dashboard()


def run_full_system():
    """Run the complete system with API and dashboard."""
    import threading
    
    # Start API server in a separate thread
    api_thread = threading.Thread(target=run_api_server)
    api_thread.daemon = True
    api_thread.start()
    
    # Start dashboard in a separate thread
    dashboard_thread = threading.Thread(target=run_dashboard)
    dashboard_thread.daemon = True
    dashboard_thread.start()
    
    # Run the main system
    asyncio.run(main())


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Indian Railways Traffic Management System")
    parser.add_argument("--mode", choices=["api", "dashboard", "full"], 
                       default="full", help="Run mode")
    parser.add_argument("--api-port", type=int, default=8000, 
                       help="API server port")
    parser.add_argument("--dashboard-port", type=int, default=8050, 
                       help="Dashboard port")
    
    args = parser.parse_args()
    
    if args.mode == "api":
        railway_system.start_api_server(port=args.api_port)
    elif args.mode == "dashboard":
        railway_system.start_dashboard(port=args.dashboard_port)
    else:  # full
        run_full_system()

