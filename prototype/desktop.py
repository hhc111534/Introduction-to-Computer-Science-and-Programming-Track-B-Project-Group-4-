import argparse
import socket
import sys
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import key_store
import server
import webview

def wait_ready(host, port):
    for i in range(200):
        sock = socket.socket()
        sock.settimeout(0.3)
        ok = sock.connect_ex((host, port)) == 0
        sock.close()
        if ok:
            return True
        time.sleep(0.05)
    return False

def main():
    parser = argparse.ArgumentParser(description="Launch the paper reader as a desktop window.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--width", type=int, default=1440)
    parser.add_argument("--height", type=int, default=920)
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()
    server.Handler.mock = args.mock
    key_store.apply_to_env()
    try:
        httpd = ThreadingHTTPServer((args.host, args.port), server.Handler)
    except OSError as exc:
        print("端口 " + str(args.port) + " 无法监听：" + str(exc))
        print("换一个端口再试：python desktop.py --port " + str(args.port + 1))
        return 1
    thread = threading.Thread(target=httpd.serve_forever)
    thread.daemon = True
    thread.start()
    if not wait_ready(args.host, args.port):
        print("本地服务启动超时。")
        httpd.shutdown()
        return 1
    url = "http://" + args.host + ":" + str(args.port) + "/"
    demo = ROOT / "static" / "demo.pdf"
    if demo.is_file():
        url = url + "?pdf=demo.pdf"
    mode = "MOCK" if args.mock else "DEEPSEEK"
    print("Paper Reader window: " + url + "  mode=" + mode)
    webview.create_window("Paper Reader · 划词解释", url, width=args.width, height=args.height, min_size=(980, 640))
    try:
        webview.start(debug=args.debug)
    finally:
        httpd.shutdown()
        httpd.server_close()
    return 0

if __name__ == "__main__":
    sys.exit(main())
