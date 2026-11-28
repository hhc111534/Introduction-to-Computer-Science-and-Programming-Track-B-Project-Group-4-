import argparse
import json
import mimetypes
import os
import sys
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
sys.path.insert(0, str(ROOT))

try:
    from paper_term_explainer import DeepSeekClient, DeepSeekConfig, Document
    from paper_term_explainer import PaperExplainer, Selection, TextBlock
    from paper_term_explainer.client import ConfigError
    from paper_term_explainer.models import Explanation, InputError
except ImportError as exc:
    print("无法导入 paper_term_explainer：" + str(exc))
    print("请先把该包放到 " + str(ROOT / "paper_term_explainer"))
    sys.exit(1)

import key_store

MAX_BODY = 4 * 1024 * 1024
MAX_PAGES = 400
MAX_CHARS = 2000000

class MockClient:
    def generate(self, prepared):
        evidence = prepared.evidence
        if evidence:
            cited = (evidence[0].evidence_id,)
        else:
            cited = ()
        term = prepared.context.selection.selected_text
        return Explanation(
            definition=term + " —— 离线演示模式的模拟解释，未调用 DeepSeek。",
            in_this_paper="演示模式只回显本地检索到的证据；配置密钥后才会真正解释。",
            role="用于验证选区、检索、引用校验和结果渲染。",
            background="",
            limitations=() if cited else ("演示文档没有可用证据。",),
            cited_evidence_ids=cited,
            evidence_sufficient=bool(cited),
        )

def build_document(data):
    if not isinstance(data, dict):
        raise InputError("document 必须是对象")
    blocks = data.get("blocks")
    if not isinstance(blocks, list) or len(blocks) == 0:
        raise InputError("document.blocks 必须是非空数组")
    if len(blocks) > MAX_PAGES:
        raise InputError("文档页数超过 " + str(MAX_PAGES) + " 页上限")
    result = []
    total = 0
    for i in range(len(blocks)):
        block = blocks[i]
        if not isinstance(block, dict):
            raise InputError("blocks[" + str(i) + "] 必须是对象")
        try:
            text = block["text"]
            if isinstance(text, str):
                total = total + len(text)
            result.append(TextBlock(
                block_id=block["block_id"],
                page=block["page"],
                text=text,
                order=block["order"],
                section=block.get("section", ""),
            ))
        except KeyError as exc:
            raise InputError("blocks[" + str(i) + "] 缺少字段 " + str(exc.args[0]))
    if total > MAX_CHARS:
        raise InputError("文档文本超过大小上限")
    return Document(document_id=data["document_id"], blocks=tuple(result))

def build_selection(data):
    if not isinstance(data, dict):
        raise InputError("selection 必须是对象")
    try:
        return Selection(
            document_id=data["document_id"],
            block_id=data["block_id"],
            selected_text=data["selected_text"],
            start=data["start"],
            end=data["end"],
        )
    except KeyError as exc:
        raise InputError("selection 缺少字段 " + str(exc.args[0]))

def run_explain(payload, mock):
    if not isinstance(payload, dict):
        raise InputError("请求体必须是 JSON 对象")
    document = build_document(payload.get("document"))
    selection = build_selection(payload.get("selection"))
    if mock:
        client = MockClient()
    else:
        client = DeepSeekClient(DeepSeekConfig.from_env())
    return PaperExplainer(document, client).explain(selection).to_dict()

def error_payload(code, message):
    return {"status": "error", "error": {"code": code, "message": message}}

class Handler(BaseHTTPRequestHandler):
    server_version = "PaperReader/1.0"
    mock = False

    def send_body(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_body(status, body, "application/json; charset=utf-8")

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/health":
            data = {
                "status": "ok",
                "mode": "mock" if self.mock else "deepseek",
                "model": os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"),
                "api_key_present": bool(os.environ.get("DEEPSEEK_API_KEY", "").strip()),
            }
            return self.send_json(200, data)
        if path == "/api/settings":
            return self.send_json(200, key_store.status())
        if path == "/":
            path = "/index.html"
        candidate = (STATIC / path.lstrip("/")).resolve()
        try:
            candidate.relative_to(STATIC.resolve())
        except ValueError:
            return self.send_json(403, error_payload("forbidden", "路径不合法"))
        if not candidate.is_file():
            return self.send_json(404, error_payload("not_found", "资源不存在"))
        content_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type == "application/javascript":
            content_type = content_type + "; charset=utf-8"
        self.send_body(200, candidate.read_bytes(), content_type)

    def do_POST(self):
        path = self.path.split("?")[0]
        if path == "/api/settings":
            return self.save_settings()
        if path != "/api/explain":
            return self.send_json(404, error_payload("not_found", "接口不存在"))
        self.explain()

    def do_DELETE(self):
        path = self.path.split("?")[0]
        if path != "/api/settings":
            return self.send_json(404, error_payload("not_found", "接口不存在"))
        key_store.clear()
        key_store.clear_env()
        data = key_store.status()
        data["status"] = "ok"
        self.send_json(200, data)

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json(400, error_payload("invalid_body", "请求长度无效"))
            return None
        if length <= 0 or length > MAX_BODY:
            self.send_json(413, error_payload("payload_too_large", "请求体为空或超过大小上限"))
            return None
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json(400, error_payload("invalid_json", "请求体不是合法 JSON"))
            return None

    def save_settings(self):
        body = self.read_json()
        if body is None:
            return
        if not isinstance(body, dict):
            return self.send_json(400, error_payload("invalid_input", "请求体必须是对象"))
        api_key = body.get("api_key")
        model = body.get("model") or ""
        base_url = body.get("base_url") or ""
        if not isinstance(api_key, str) or not api_key.strip():
            return self.send_json(400, error_payload("invalid_api_key", "请填写 API Key。"))
        if not isinstance(model, str) or not isinstance(base_url, str):
            return self.send_json(400, error_payload("invalid_input", "model / base_url 必须是字符串"))
        try:
            key_store.save(api_key, model, base_url)
        except ConfigError as exc:
            return self.send_json(400, error_payload(exc.code, str(exc)))
        except key_store.StoreError as exc:
            return self.send_json(500, error_payload("key_store_error", str(exc)))
        key_store.apply_to_env(force=True)
        data = key_store.status()
        data["status"] = "ok"
        self.send_json(200, data)

    def explain(self):
        payload = self.read_json()
        if payload is None:
            return
        try:
            result = run_explain(payload, self.mock)
        except InputError as exc:
            return self.send_json(400, error_payload("invalid_input", str(exc)))
        except ConfigError as exc:
            return self.send_json(503, error_payload(exc.code, str(exc)))
        except Exception:
            traceback.print_exc()
            return self.send_json(500, error_payload("internal_error", "服务内部错误，请查看终端日志。"))
        self.send_json(200, result)

def main():
    parser = argparse.ArgumentParser(description="Serve the paper reader and explainer API.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--mock", action="store_true", help="offline mode")
    parser.add_argument("--open", action="store_true", help="open browser")
    args = parser.parse_args()
    Handler.mock = args.mock
    key_store.apply_to_env()
    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    url = "http://" + args.host + ":" + str(args.port) + "/"
    mode = "MOCK" if args.mock else "DEEPSEEK"
    print("Paper reader ready: " + url + "  mode=" + mode)
    if not args.mock and not os.environ.get("DEEPSEEK_API_KEY", "").strip():
        print("提示：尚未配置 API Key。打开页面右上角「设置」即可保存。")
    if args.open:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        httpd.server_close()
    return 0

if __name__ == "__main__":
    sys.exit(main())
