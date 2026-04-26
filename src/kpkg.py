#!/usr/bin/env python3
"""
kpkg – The Kortex Package Manager v2.0
Usage:
    python kpkg.py install <package>
    python kpkg.py install github:<user>/<repo>
    python kpkg.py remove  <package>
    python kpkg.py list
    python kpkg.py search  <search_term>
    python kpkg.py info    <package>
    python kpkg.py update
"""

import os
import sys
import json
import shutil
import urllib.request
import urllib.error
import time

# ══════════════════════════════════════════════════════
#  CONFIGURATION
# ══════════════════════════════════════════════════════

PACKAGE_DIR = os.path.join(os.path.expanduser("~"), ".kortex", "packages")
CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".kortex", "kpkg.json")

# URL to your GitHub registry.json
DEFAULT_REGISTRY = "https://raw.githubusercontent.com/Kortex-Lang/Kortex-Standard-Library/refs/heads/main/registry.json"

# ══════════════════════════════════════════════════════
#  COLORS
# ══════════════════════════════════════════════════════

class Color:
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    RED     = "\033[91m"
    BLUE    = "\033[94m"
    GRAY    = "\033[90m"
    BOLD    = "\033[1m"
    RESET   = "\033[0m"

def ok(text):    print(f"{Color.GREEN}✓{Color.RESET} {text}")
def info(text):  print(f"{Color.BLUE}i{Color.RESET} {text}")
def warn(text):  print(f"{Color.YELLOW}!{Color.RESET} {text}")
def error(text): print(f"{Color.RED}✗{Color.RESET} {text}")
def bold(text):  return f"{Color.BOLD}{text}{Color.RESET}"
def gray(text):  return f"{Color.GRAY}{text}{Color.RESET}"

# ══════════════════════════════════════════════════════
#  CORE UTILITIES
# ══════════════════════════════════════════════════════

def ensure_directory():
    os.makedirs(PACKAGE_DIR, exist_ok=True)

def load_config():
    if not os.path.exists(CONFIG_FILE):
        return {"registry": DEFAULT_REGISTRY}
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def get_registry_url():
    return load_config().get("registry", DEFAULT_REGISTRY)

def load_url(url):
    """Downloads text from a given URL (Always fresh, ignores caches)."""
    # KORTEX CACHE-BUSTER: Zwingt GitHub, immer die neueste Version zu liefern!
    fresh_url = f"{url}&t={int(time.time())}" if "?" in url else f"{url}?t={int(time.time())}"
        
    try:
        req = urllib.request.Request(fresh_url, headers={
            "User-Agent": "kpkg/2.0", 
            "Cache-Control": "no-cache, no-store, must-revalidate"
        })
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        raise ConnectionError(f"HTTP {e.code} for URL: {url}")
    except urllib.error.URLError as e:
        raise ConnectionError(f"Network error: {e.reason}")

def fetch_registry():
    """Loads the main registry JSON."""
    url = get_registry_url()
    try:
        return json.loads(load_url(url))
    except Exception as e:
        error(f"Failed to load registry from {url}\n{e}")
        sys.exit(1)

def get_installed_packages():
    """Reads all locally installed package.json files."""
    ensure_directory()
    packages = {}
    for entry in os.scandir(PACKAGE_DIR):
        if entry.is_dir():
            manifest_path = os.path.join(entry.path, "package.json")
            if os.path.exists(manifest_path):
                with open(manifest_path, "r", encoding="utf-8") as f:
                    packages[entry.name] = json.load(f)
    return packages

# ══════════════════════════════════════════════════════
#  INSTALLATION ENGINE
# ══════════════════════════════════════════════════════

def _install_from_manifest_url(name, manifest_url, source_label):
    """The universal installer engine: Downloads manifest, then downloads defined files."""
    ensure_directory()
    
    # 1. Fetch package.json
    try:
        manifest_text = load_url(manifest_url)
        manifest = json.loads(manifest_text)
    except Exception as e:
        error(f"Could not load package.json from {manifest_url}\n{e}")
        return False

    version = manifest.get("version", "unknown")
    files_dict = manifest.get("files", {})

    if not isinstance(files_dict, dict):
        error(f"Invalid package.json in '{name}'. 'files' must be a dictionary: {{\"filename\": \"URL\"}}")
        return False

    # 2. Check if already installed
    installed = get_installed_packages()
    if name in installed:
        old_version = installed[name].get("version", "?")
        if old_version == version:
            warn(f"'{name}' is already installed (v{version}).")
            return True
        info(f"Updating '{name}': {old_version} → {version} ...")
    else:
        print(f"  Installing {bold(name)} {gray(f'v{version}')} ...")

    # 3. Create package folder
    folder = os.path.join(PACKAGE_DIR, name)
    os.makedirs(folder, exist_ok=True)

    # 4. Download all files directly from their URLs defined in package.json
    for filename, file_url in files_dict.items():
        target_path = os.path.join(folder, filename)
        print(f"    {gray('↓')} {filename}")
        try:
            content = load_url(file_url)
            # Create subfolders if filename is e.g. "utils/math.k"
            os.makedirs(os.path.dirname(target_path), exist_ok=True)
            with open(target_path, "w", encoding="utf-8") as f:
                f.write(content)
        except Exception as e:
            error(f"Failed to download {filename} from {file_url}\n{e}")
            return False

    # 5. Save the manifest locally
    manifest["source"] = source_label
    with open(os.path.join(folder, "package.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    ok(f"Successfully installed '{name}' v{version}.")
    
    # Show import hint for .k files
    k_files = [f for f in files_dict.keys() if f.endswith(".k")]
    if k_files:
        print(f"\n{Color.BLUE}i{Color.RESET} To use this package, add to your Kortex script:")
        print(f'    {gray("import")} "{name}/{k_files[0]}"\n')
        
    return True


def cmd_install(args):
    if not args:
        error("Usage: kpkg install <package> OR kpkg install github:<user>/<repo>")
        return

    target = args[0]

    if target.startswith("github:"):
        repo_path = target[len("github:"):]
        parts = repo_path.split("/")
        if len(parts) < 2:
            error("Format: github:<user>/<repo>")
            return
        user, repo = parts[0], parts[1]
        name = repo
        
        manifest_url = f"https://raw.githubusercontent.com/{user}/{repo}/refs/heads/main/package.json"
        _install_from_manifest_url(name, manifest_url, target)
        return

    name = target
    registry = fetch_registry()
    packages = registry.get("packages", {})

    if name not in packages:
        error(f"Package '{name}' not found in registry.")
        return

    manifest_url = packages[name].get("manifest_url")
    if not manifest_url:
        error(f"Registry error: No 'manifest_url' defined for package '{name}'.")
        return

    _install_from_manifest_url(name, manifest_url, "registry")


# ══════════════════════════════════════════════════════
#  OTHER COMMANDS
# ══════════════════════════════════════════════════════

def cmd_remove(args):
    if not args: return error("Usage: kpkg remove <package>")
    name = args[0]
    folder = os.path.join(PACKAGE_DIR, name)
    if os.path.exists(folder):
        shutil.rmtree(folder)
        ok(f"Package '{name}' removed.")
    else:
        error(f"Package '{name}' is not installed.")

def cmd_list(args):
    if "--available" in args:
        registry = fetch_registry()
        packages = registry.get("packages", {})
        print(f"\n{bold('Registry Packages')} ({len(packages)}):\n")
        for name, meta in sorted(packages.items()):
            desc = meta.get("description", "")
            print(f"  {bold(name):<20} {desc}")
        print()
        return

    installed = get_installed_packages()
    if not installed: return info("No packages installed locally.")
    print(f"\n{bold('Installed Packages')} ({len(installed)}):\n")
    for name, m in sorted(installed.items()):
        print(f"  {bold(name):<20} {gray('v'+m.get('version','?')):<8} {m.get('description','')}")
    print(gray(f"\nStored in: {PACKAGE_DIR}\n"))

def cmd_info(args):
    if not args: return error("Usage: kpkg info <package>")
    name = args[0]
    installed = get_installed_packages()
    if name in installed:
        m = installed[name]
        print(f"\n{bold(m.get('name', name))} (Installed)")
        print(f"  Version:     {m.get('version', '?')}")
        print(f"  Description: {m.get('description', '–')}")
        print(f"  Source:      {m.get('source', '–')}")
        print(f"  Files:       {', '.join(m.get('files', {}).keys())}\n")
        return

    registry = fetch_registry()
    packages = registry.get("packages", {})
    if name in packages:
        print(f"\n{bold(name)} {gray('(Available in registry)')}")
        print(f"  Manifest:    {packages[name].get('manifest_url')}")
        print(f"  Description: {packages[name].get('description', '–')}\n")
        return
    error(f"Package '{name}' not found locally or in registry.")

def cmd_update(args):
    installed = get_installed_packages()
    registry = fetch_registry().get("packages", {})
    
    updated = 0
    for name, local_manifest in installed.items():
        source = local_manifest.get("source", "")
        if source.startswith("github:"):
            print(f"Updating GitHub package {name}...")
            user_repo = source[len("github:"):]
            url = f"https://raw.githubusercontent.com/{user_repo}/refs/heads/main/package.json"
            if _install_from_manifest_url(name, url, source): updated += 1
            continue
            
        if name in registry:
            manifest_url = registry[name].get("manifest_url")
            if manifest_url:
                if _install_from_manifest_url(name, manifest_url, "registry"): updated += 1
            
    ok(f"Update process finished. ({updated} actions performed)")

def cmd_config(args):
    if len(args) < 2:
        config = load_config()
        print(f"\n{bold('kpkg Configuration')}\n")
        for k, v in config.items():
            print(f"  {k:<20} {v}")
        print()
        return

    key, value = args[0], args[1]
    config = load_config()
    config[key] = value
    ok(f"'{key}' was set to '{value}'.")

# ══════════════════════════════════════════════════════
#  BOOTSTRAP
# ══════════════════════════════════════════════════════
if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("help", "-h", "--help"):
        print(f"\n{bold('kpkg')} – Kortex Package Manager v2.0\n")
        print("  kpkg install <pkg>            Install from registry")
        print("  kpkg install github:usr/repo  Install from GitHub")
        print("  kpkg remove <pkg>             Uninstall package")
        print("  kpkg list [--available]       List packages")
        print("  kpkg info <pkg>               Show details")
        print("  kpkg update                   Update all installed packages\n")
        sys.exit(0)

    cmd = sys.argv[1].lower()
    args = sys.argv[2:]

    cmds = {"install": cmd_install, "remove": cmd_remove, "list": cmd_list, "info": cmd_info, "update": cmd_update, "config": cmd_config}
    if cmd in cmds:
        try: cmds[cmd](args)
        except KeyboardInterrupt: print("\nAborted.")
    else:
        error(f"Unknown command: {cmd}")