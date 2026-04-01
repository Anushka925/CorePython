import sys
from core import init_db


def main():
    """Main entry point."""
    # Initialize database on startup
    init_db()
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python app.py api    - Start REST API server")
        print("  python app.py cli    - Start CLI mode")
        return
    
    mode = sys.argv[1]
    
    if mode == "api":
        from server import run_server
        run_server()
    elif mode == "cli":
        from cli import main as cli_main
        cli_main(sys.argv[2:])
    else:
        print("Unknown mode. Use 'api' or 'cli'")


if __name__ == "__main__":
    main()
