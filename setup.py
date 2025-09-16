"""
HydroSathi - AI-driven ChatBot for INGRES
Setup script for creating virtual environment and installing dependencies
"""

import subprocess
import sys
import os

def create_venv():
    """Create virtual environment"""
    print("Creating virtual environment...")
    subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
    print("✅ Virtual environment created successfully!")

def get_pip_path():
    """Get pip path for the virtual environment"""
    if os.name == 'nt':  # Windows
        return os.path.join("venv", "Scripts", "pip.exe")
    else:  # Unix/Linux/Mac
        return os.path.join("venv", "bin", "pip")

def install_requirements():
    """Install requirements in virtual environment"""
    pip_path = get_pip_path()
    print("Installing requirements...")
    subprocess.run([pip_path, "install", "-r", "requirements.txt"], check=True)
    print("✅ Requirements installed successfully!")

def get_python_path():
    """Get python path for the virtual environment"""
    if os.name == 'nt':  # Windows
        return os.path.join("venv", "Scripts", "python.exe")
    else:  # Unix/Linux/Mac
        return os.path.join("venv", "bin", "python")

def main():
    """Main setup function"""
    print("🚀 Setting up HydroSathi Application")
    print("=" * 50)
    
    try:
        # Create virtual environment
        create_venv()
        
        # Install requirements
        install_requirements()
        
        print("\n" + "=" * 50)
        print("✅ Setup completed successfully!")
        print("\nTo run the application:")
        print("1. Activate virtual environment:")
        if os.name == 'nt':  # Windows
            print("   venv\\Scripts\\activate")
        else:  # Unix/Linux/Mac
            print("   source venv/bin/activate")
        print("2. Run the application:")
        print("   streamlit run app.py")
        print("\nMake sure Ollama is running with Gemma model before starting!")
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Error during setup: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
