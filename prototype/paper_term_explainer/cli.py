
import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from .client import ConfigError, DeepSeekClient, DeepSeekConfig
from .models import Document, InputError, Selection, TextBlock
from .retrieval import PaperIndex
from .service import PaperExplainer


class InputFileError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def load_input(path: Path) -> tuple[Document, Selection]:
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        raise InputFileError(
            "input_not_found", "找不到输入文件，请检查工作目录及输入 JSON 的路径。"
        ) from None
    except UnicodeError:
        raise InputFileError(
            "invalid_encoding", "输入 JSON 必须使用 UTF-8 编码。"
        ) from None
    except OSError:
        raise InputFileError(
            "input_unreadable", "无法读取输入文件，请检查文件类型及权限。"
        ) from None
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise InputFileError(
            "invalid_json",
            f"输入 JSON 语法错误：第 {exc.lineno} 行，第 {exc.colno} 列。",
        ) from None
    try:
        document = data["document"]
        return (
            Document(
                document_id=document["document_id"],
                blocks=tuple(TextBlock(**b) for b in document["blocks"]),
            ),
            Selection(**data["selection"]),
        )
    except (ValueError, TypeError, KeyError):
        raise InputFileError(
            "invalid_input",
            "输入结构无效，请按示例检查 document、blocks 和 selection 字段及类型。",
        ) from None


def _report_error(code: str, message: str) -> int:
    print(
        json.dumps(
            {"status": "error", "error": {"code": code, "message": message}},
            ensure_ascii=False,
        ),
        file=sys.stderr,
    )
    return 2


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Explain a selected term using its paper context."
    )
    parser.add_argument(
        "input", type=Path, nargs="?", help="JSON containing document and selection"
    )
    parser.add_argument(
        "--check-config",
        action="store_true",
        help="Validate environment configuration without a file or API request",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show context and evidence without calling DeepSeek",
    )
    args = parser.parse_args()
    if args.input is None and not args.check_config:
        parser.error("请提供输入 JSON 路径，或使用 --check-config 检查环境配置。")
    if args.check_config and args.dry_run:
        parser.error("--check-config 和 --dry-run 请分别使用。")
    try:
        if args.check_config:
            DeepSeekConfig.from_env()
            output = {
                "status": "ok",
                "api_key_present": True,
                "message": "环境配置格式检查通过；未联网，尚未验证密钥有效性或账户余额。",
            }
            code = 0
        elif args.dry_run:
            document, selection = load_input(args.input)
            output = asdict(PaperIndex(document).prepare(selection))
            code = 0
        else:
            document, selection = load_input(args.input)
            client = DeepSeekClient(DeepSeekConfig.from_env())
            result = PaperExplainer(document, client).explain(selection)
            output = result.to_dict()
            code = 1 if result.status == "error" else 0
    except (ConfigError, InputFileError) as exc:
        return _report_error(exc.code, str(exc))
    except InputError as exc:
        return _report_error("invalid_selection", str(exc))
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return code
