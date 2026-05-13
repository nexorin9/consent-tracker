#!/usr/bin/env python3
"""知情同意书流转追踪系统 - CLI 工具

用法:
    python cli.py create <患者姓名> <表单类型> [--operator <操作人>]
    python cli.py list [--state <状态>]
    python cli.py status <记录ID>
    python cli.py next <记录ID> [--operator <操作人>]
    python cli.py stats
    python cli.py batch-create <CSV路径>
    python cli.py export <CSV路径>
    python cli.py history <记录ID>
    python cli.py ocr <图片路径>
    python cli.py --help
"""
import sys
import os
import argparse
from typing import Optional

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.cli_commands import CLICommands, print_json, print_table


def cmd_create(args, cli: CLICommands) -> None:
    """创建新同意书记录"""
    result = cli.create(
        patient_name=args.patient_name,
        form_type=args.form_type,
        operator=args.operator
    )
    print_json(result)


def cmd_list(args, cli: CLICommands) -> None:
    """列出所有记录"""
    records = cli.list_records(state=args.state)

    if not records:
        print("没有找到记录")
        return

    headers = ["记录ID", "患者姓名", "表单类型", "状态", "创建时间"]
    rows = [
        [r["record_id"], r["patient_name"], r["form_type"],
         r["current_state"], r["created_at"]]
        for r in records
    ]
    print_table(headers, rows)
    print(f"\n共 {len(records)} 条记录")


def cmd_status(args, cli: CLICommands) -> None:
    """查看单个记录状态"""
    result = cli.status(args.record_id)
    if result:
        print_json(result)
    else:
        print(f"记录 {args.record_id} 不存在")


def cmd_next(args, cli: CLICommands) -> None:
    """推进到下一状态"""
    result = cli.next_state(args.record_id, operator=args.operator)
    if result:
        print_json(result)
    else:
        print(f"记录 {args.record_id} 不存在或状态转换失败")


def cmd_stats(args, cli: CLICommands) -> None:
    """显示各状态统计"""
    stats = cli.stats()
    print_json(stats)

    # 打印格式化表格
    print("\n各状态统计:")
    headers = ["状态", "数量"]
    rows = [
        ["待签署 (PENDING)", stats.get("PENDING", 0)],
        ["护士已收 (NURSE_RECEIVED)", stats.get("NURSE_RECEIVED", 0)],
        ["患者已签 (PATIENT_SIGNED)", stats.get("PATIENT_SIGNED", 0)],
        ["归档完成 (ARCHIVED)", stats.get("ARCHIVED", 0)],
        ["总计", stats.get("TOTAL", 0)]
    ]
    print_table(headers, rows)


def cmd_batch_create(args, cli: CLICommands) -> None:
    """批量导入同意书"""
    result = cli.batch_create(args.csv_path)
    print_json(result)


def cmd_export(args, cli: CLICommands) -> None:
    """导出记录到 CSV"""
    result = cli.export(args.csv_path)
    print_json(result)


def cmd_history(args, cli: CLICommands) -> None:
    """查看状态变更历史"""
    history = cli.history(args.record_id)
    if history is None:
        print(f"记录 {args.record_id} 不存在")
        return

    if not history:
        print("暂无历史记录")
        return

    print(f"记录 {args.record_id} 的状态变更历史:\n")
    headers = ["从状态", "到状态", "时间", "操作人"]
    rows = [
        [h["from_state"] or "初始化", h["to_state"], h["timestamp"], h["operator"] or "-"]
        for h in history
    ]
    print_table(headers, rows)


def cmd_ocr(args, cli: CLICommands) -> None:
    """对本地图片做 OCR 识别"""
    result = cli.ocr(args.image_path)
    print_json(result)


def main():
    parser = argparse.ArgumentParser(
        description="知情同意书流转追踪系统 CLI 工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
    python cli.py create 张三 SURGERY --operator 护士李四
    python cli.py list --state PENDING
    python cli.py status CR20260501001
    python cli.py next CR20260501001 --operator 护士李四
    python cli.py stats
    python cli.py batch-create data/sample_import.csv
    python cli.py export data/export.csv
    python cli.py history CR20260501001
    python cli.py ocr data/test_samples/consent_form.jpg
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # create 命令
    create_parser = subparsers.add_parser("create", help="创建新同意书记录")
    create_parser.add_argument("patient_name", help="患者姓名")
    create_parser.add_argument("form_type", help="表单类型 (SURGERY/ANESTHESIA/EXAMINATION/BLOOD_TRANSFUSION/OTHER)")
    create_parser.add_argument("--operator", help="操作人")
    create_parser.set_defaults(func=cmd_create)

    # list 命令
    list_parser = subparsers.add_parser("list", help="列出所有记录")
    list_parser.add_argument("--state", help="按状态筛选 (PENDING/NURSE_RECEIVED/PATIENT_SIGNED/ARCHIVED)")
    list_parser.set_defaults(func=cmd_list)

    # status 命令
    status_parser = subparsers.add_parser("status", help="查看单个记录状态")
    status_parser.add_argument("record_id", help="记录ID")
    status_parser.set_defaults(func=cmd_status)

    # next 命令
    next_parser = subparsers.add_parser("next", help="推进到下一状态")
    next_parser.add_argument("record_id", help="记录ID")
    next_parser.add_argument("--operator", help="操作人")
    next_parser.set_defaults(func=cmd_next)

    # stats 命令
    stats_parser = subparsers.add_parser("stats", help="显示各状态统计")
    stats_parser.set_defaults(func=cmd_stats)

    # batch-create 命令
    batch_parser = subparsers.add_parser("batch-create", help="批量导入同意书")
    batch_parser.add_argument("csv_path", help="CSV 文件路径")
    batch_parser.set_defaults(func=cmd_batch_create)

    # export 命令
    export_parser = subparsers.add_parser("export", help="导出记录到 CSV")
    export_parser.add_argument("csv_path", help="CSV 文件路径")
    export_parser.set_defaults(func=cmd_export)

    # history 命令
    history_parser = subparsers.add_parser("history", help="查看状态变更历史")
    history_parser.add_argument("record_id", help="记录ID")
    history_parser.set_defaults(func=cmd_history)

    # ocr 命令
    ocr_parser = subparsers.add_parser("ocr", help="对本地图片做 OCR 识别")
    ocr_parser.add_argument("image_path", help="图片文件路径")
    ocr_parser.set_defaults(func=cmd_ocr)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    # 执行命令
    cli = CLICommands()
    args.func(args, cli)


if __name__ == "__main__":
    main()