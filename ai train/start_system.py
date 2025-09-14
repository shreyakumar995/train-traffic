#!/usr/bin/env python3
"""
Simple startup script for the Indian Railways Traffic Management System.
This script provides an easy way to start different components of the system.
"""

import sys
import subprocess
import argparse
import time
import webbrowser
from pathlib import Path


def start_api():
    """Start the API server."""
    print("🚂 Starting Indian Railways Traffic Management API...")
    print("📍 API will be available at: http://localhost:8000")
    print("📚 API Documentation: http://localhost:8000/docs")
    print("🔍 Health Check: http://localhost:8000/api/v1/health")
    print("\n" + "="*60)
    
    try:
        subprocess.run([sys.executable, "-m", "src.main", "--mode", "api"], check=True)
    except KeyboardInterrupt:
        print("\n🛑 API server stopped by user")
    except Exception as e:
        print(f"❌ Error starting API server: {e}")


def start_dashboard():
    """Start the web dashboard."""
    print("🚂 Starting Indian Railways Traffic Management Dashboard...")
    print("📍 Dashboard will be available at: http://localhost:8050")
    print("\n" + "="*60)
    
    try:
        subprocess.run([sys.executable, "-m", "src.main", "--mode", "dashboard"], check=True)
    except KeyboardInterrupt:
        print("\n🛑 Dashboard stopped by user")
    except Exception as e:
        print(f"❌ Error starting dashboard: {e}")


def start_full_system():
    """Start both API and dashboard."""
    print("🚂 Starting Indian Railways Traffic Management System...")
    print("📍 API: http://localhost:8000")
    print("📍 Dashboard: http://localhost:8050")
    print("📚 API Documentation: http://localhost:8000/docs")
    print("\n" + "="*60)
    
    try:
        subprocess.run([sys.executable, "-m", "src.main", "--mode", "full"], check=True)
    except KeyboardInterrupt:
        print("\n🛑 System stopped by user")
    except Exception as e:
        print(f"❌ Error starting system: {e}")


def run_tests():
    """Run the test suite."""
    print("🧪 Running Indian Railways Traffic Management System Tests...")
    print("\n" + "="*60)
    
    try:
        result = subprocess.run([sys.executable, "-m", "pytest", "tests/", "-v"], check=True)
        print("\n✅ All tests passed!")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Some tests failed. Exit code: {e.returncode}")
    except Exception as e:
        print(f"❌ Error running tests: {e}")


def show_system_info():
    """Show system information and available endpoints."""
    print("🚂 Indian Railways Traffic Management System")
    print("="*60)
    print("📋 System Components:")
    print("   • Real-time Optimization Engine")
    print("   • Decision Support System")
    print("   • What-if Scenario Analysis")
    print("   • Performance Monitoring")
    print("   • Web Dashboard")
    print("   • REST API")
    print("\n🌐 Available Endpoints:")
    print("   • API Server: http://localhost:8000")
    print("   • Web Dashboard: http://localhost:8050")
    print("   • API Documentation: http://localhost:8000/docs")
    print("   • Health Check: http://localhost:8000/api/v1/health")
    print("\n🔧 Available Commands:")
    print("   • python start_system.py api        - Start API server only")
    print("   • python start_system.py dashboard  - Start dashboard only")
    print("   • python start_system.py full       - Start complete system")
    print("   • python start_system.py test       - Run test suite")
    print("   • python start_system.py info       - Show this information")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Indian Railways Traffic Management System Startup Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python start_system.py api        # Start API server only
  python start_system.py dashboard  # Start web dashboard only
  python start_system.py full       # Start complete system
  python start_system.py test       # Run test suite
  python start_system.py info       # Show system information
        """
    )
    
    parser.add_argument(
        "mode",
        choices=["api", "dashboard", "full", "test", "info"],
        help="Mode to run the system in"
    )
    
    parser.add_argument(
        "--open-browser",
        action="store_true",
        help="Open browser automatically (for dashboard mode)"
    )
    
    args = parser.parse_args()
    
    # Check if we're in the right directory
    if not Path("src").exists() or not Path("requirements.txt").exists():
        print("❌ Error: Please run this script from the project root directory")
        print("   The directory should contain 'src/' folder and 'requirements.txt'")
        sys.exit(1)
    
    # Run the selected mode
    if args.mode == "api":
        start_api()
    elif args.mode == "dashboard":
        if args.open_browser:
            # Open browser after a short delay
            import threading
            def open_browser():
                time.sleep(3)
                webbrowser.open("http://localhost:8050")
            threading.Thread(target=open_browser, daemon=True).start()
        start_dashboard()
    elif args.mode == "full":
        if args.open_browser:
            # Open browser after a short delay
            import threading
            def open_browser():
                time.sleep(5)
                webbrowser.open("http://localhost:8050")
            threading.Thread(target=open_browser, daemon=True).start()
        start_full_system()
    elif args.mode == "test":
        run_tests()
    elif args.mode == "info":
        show_system_info()


if __name__ == "__main__":
    main()








