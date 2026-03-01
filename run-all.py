"""
Run House Printer (Flask) and Cloudflare tunnel in one terminal.
Uses permanent tunnel (fixed URL) if set up, otherwise quick tunnel (new URL each time).
"""
import os
import subprocess
import sys
import threading
import time

TUNNEL_NAME = "house-printer"


def run_server():
    port = int(os.environ.get("PORT", "3000"))
    from app import app
    app.run(host="0.0.0.0", port=port, use_reloader=False)


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    port = int(os.environ.get("PORT", "3000"))
    cloudflared_dir = os.path.join(os.path.expanduser("~"), ".cloudflared")
    config_path = os.path.join(cloudflared_dir, "config.yml")

    print()
    print("  House Printer + Tunnel (one window)")
    print("  Close this window to stop both.")
    print()
    print("  Starting server on http://127.0.0.1:%s ..." % port)
    print()

    server = threading.Thread(target=run_server, daemon=True)
    server.start()
    time.sleep(2)

    cf = os.path.join(base, "cloudflared.exe")
    if not os.path.isfile(cf):
        cf = "cloudflared"

    use_permanent = os.path.isfile(config_path)
    if use_permanent:
        print("  Starting permanent tunnel (fixed URL)...")
        cmd = [cf, "tunnel", "run", TUNNEL_NAME]
    else:
        print("  Starting quick tunnel (URL changes each run). For a fixed URL, run setup-permanent-tunnel.bat")
        print("  Your public URL appears below. Paste it into the website's 'Set printer backend URL'.")
        print()
        cmd = [cf, "tunnel", "--url", "http://127.0.0.1:%s" % port]

    try:
        subprocess.run(cmd)
    except FileNotFoundError:
        print("  cloudflared not found. Put cloudflared.exe in this folder or add it to PATH.")
        sys.exit(1)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
