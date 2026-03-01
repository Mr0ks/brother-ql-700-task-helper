"""
One-time setup for a permanent Cloudflare tunnel (fixed URL).
Run this once (House Printer.bat → option 4); then Run uses the permanent tunnel.
"""
import os
import re
import subprocess
import sys

TUNNEL_NAME = "house-printer"
PORT = 3000


def find_cloudflared():
    base = os.path.dirname(os.path.abspath(__file__))
    exe = os.path.join(base, "cloudflared.exe")
    if os.path.isfile(exe):
        return exe
    try:
        subprocess.run(["cloudflared", "version"], capture_output=True, check=True)
        return "cloudflared"
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def get_cloudflared_dir():
    return os.path.join(os.path.expanduser("~"), ".cloudflared")


def main():
    print()
    print("  === Permanent tunnel setup (fixed URL) ===")
    print()
    print("  You need: Cloudflare account + a domain added to Cloudflare.")
    print()

    cf = find_cloudflared()
    if not cf:
        print("  cloudflared not found. Put cloudflared.exe in this folder or add it to PATH.")
        sys.exit(1)

    cloudflared_dir = get_cloudflared_dir()
    os.makedirs(cloudflared_dir, exist_ok=True)
    print("  Using config dir:", cloudflared_dir)
    print()

    # Step 1: Login
    print("  Step 1: Log in to Cloudflare (browser will open)...")
    r = subprocess.run([cf, "login"], cwd=cloudflared_dir)
    if r.returncode != 0:
        print("  Login failed or was cancelled.")
        sys.exit(1)
    print("  Login OK.")
    print()

    # Step 2: Create tunnel
    print("  Step 2: Creating tunnel '%s'..." % TUNNEL_NAME)
    out = subprocess.run(
        [cf, "tunnel", "create", TUNNEL_NAME],
        capture_output=True,
        text=True,
        cwd=cloudflared_dir,
    )
    if out.returncode != 0:
        print("  Failed:", out.stderr or out.stdout)
        sys.exit(1)

    # Parse tunnel ID from output, e.g. "Created tunnel house-printer with id abc-123-def"
    match = re.search(r"\bid\s+([a-f0-9-]{36})\b", out.stdout + out.stderr, re.I)
    if not match:
        print("  Could not read tunnel ID from output.")
        print(out.stdout)
        print(out.stderr)
        sys.exit(1)
    tunnel_id = match.group(1).strip()
    creds_path = os.path.join(cloudflared_dir, tunnel_id + ".json")
    if not os.path.isfile(creds_path):
        print("  Credentials file not found:", creds_path)
        sys.exit(1)
    print("  Tunnel created. ID:", tunnel_id)
    print()

    # Step 3: Hostname
    print("  Step 3: Enter the hostname for your tunnel.")
    print("  Example: print.mydomain.com  (must be a hostname in a domain on Cloudflare)")
    hostname = input("  Hostname: ").strip()
    if not hostname:
        print("  No hostname entered. Edit config manually later.")
        hostname = "YOUR_HOSTNAME"

    # Step 4: Write config
    config_path = os.path.join(cloudflared_dir, "config.yml")
    config = f"""tunnel: {tunnel_id}
credentials-file: {creds_path.replace(os.sep, "/")}

ingress:
  - hostname: {hostname}
    service: http://127.0.0.1:{PORT}
  - service: http_status:404
"""
    with open(config_path, "w") as f:
        f.write(config)
    print()
    print("  Config saved to:", config_path)
    print()

    # Step 5: DNS instructions
    cname_target = tunnel_id + ".cfargotunnel.com"
    print("  Step 4: Add this CNAME record in Cloudflare Dashboard:")
    print()
    print("    Domain: your zone")
    print("    Type:   CNAME")
    print("    Name:  ", hostname.split(".", 1)[0] if "." in hostname else hostname)
    print("    Target:", cname_target)
    print("    Proxy:  Proxied (orange cloud) is OK")
    print()
    print("  Then your fixed URL will be: https://" + hostname)
    print()
    print("  To run: use House Printer.bat (it will use the permanent tunnel automatically)")
    print()


if __name__ == "__main__":
    main()
