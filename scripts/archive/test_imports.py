import os
import importlib.util
import sys

def test_imports():
    base_dir = os.path.abspath(os.path.dirname(__file__))
    app_dir = os.path.join(base_dir, 'app')
    sys.path.insert(0, base_dir)
    
    failed_imports = []
    
    for root, dirs, files in os.walk(app_dir):
        for file in files:
            if file.endswith('.py') and file != '__init__.py':
                module_path = os.path.join(root, file)
                module_name = os.path.relpath(module_path, base_dir).replace(os.path.sep, '.')[:-3]
                try:
                    importlib.import_module(module_name)
                    print(f"[OK] {module_name}")
                except Exception as e:
                    print(f"[FAIL] {module_name}: {e}")
                    failed_imports.append((module_name, str(e)))
                    
    if failed_imports:
        print("\nFailed Imports:")
        for name, err in failed_imports:
            print(f"  {name}: {err}")
        return False
    else:
        print("\nAll imports successful.")
        return True

if __name__ == "__main__":
    if test_imports():
        sys.exit(0)
    else:
        sys.exit(1)
