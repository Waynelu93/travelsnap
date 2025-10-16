#!/usr/bin/env python3
"""
Verification script to check if backend setup is correct
"""

import os
import sys
from pathlib import Path

def check_env_file():
    """Check if .env file exists and has required variables"""
    env_path = Path(".env")
    
    if not env_path.exists():
        print("❌ .env file not found!")
        print("   Please copy .env.example to .env and configure it")
        return False
    
    print("✅ .env file exists")
    
    required_vars = [
        "GOOGLE_AI_API_KEY",
        "GOOGLE_CLIENT_ID",
        "GOOGLE_CLIENT_SECRET",
        "GOOGLE_MAPS_API_KEY",
        "SECRET_KEY"
    ]
    
    with open(env_path) as f:
        content = f.read()
        
    missing_vars = []
    for var in required_vars:
        if f"{var}=your_" in content or f"{var}=" not in content:
            missing_vars.append(var)
    
    if missing_vars:
        print(f"⚠️  Missing or unconfigured variables: {', '.join(missing_vars)}")
        return False
    
    print("✅ All required environment variables are configured")
    return True

def check_dependencies():
    """Check if required packages are installed"""
    try:
        import fastapi
        import uvicorn
        import sqlalchemy
        import googlemaps
        print("✅ Core dependencies installed")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e.name}")
        print("   Please run: uv sync")
        return False

def check_directories():
    """Check if required directories exist"""
    required_dirs = ["app", "app/routers", "app/services", "app/utils"]
    
    all_exist = True
    for dir_name in required_dirs:
        if not Path(dir_name).exists():
            print(f"❌ Directory not found: {dir_name}")
            all_exist = False
    
    if all_exist:
        print("✅ All required directories exist")
    
    return all_exist

def main():
    print("=" * 50)
    print("补打卡 Backend Setup Verification")
    print("=" * 50)
    print()
    
    checks = [
        ("Environment File", check_env_file),
        ("Dependencies", check_dependencies),
        ("Directory Structure", check_directories),
    ]
    
    results = []
    for name, check_func in checks:
        print(f"\nChecking {name}...")
        results.append(check_func())
    
    print("\n" + "=" * 50)
    if all(results):
        print("✅ All checks passed! You're ready to start the backend.")
        print("\nRun: uvicorn app.main:app --reload")
    else:
        print("❌ Some checks failed. Please fix the issues above.")
        sys.exit(1)
    print("=" * 50)

if __name__ == "__main__":
    main()

