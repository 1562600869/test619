#!/usr/bin/env python3
import argparse
import json
import os
import sys
from datetime import date, datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "goals.json")


def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            content = f.read().strip()
            return json.loads(content) if content else {}
    except (json.JSONDecodeError, OSError):
        print("错误：数据文件损坏或无法读取。", file=sys.stderr)
        sys.exit(1)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_current_year():
    return date.today().year


def cmd_add(args):
    data = load_data()
    year = str(args.year or get_current_year())
    if year not in data:
        data[year] = {}
    if args.name in data[year]:
        print(f"目标 '{args.name}' 在 {year} 年已存在。", file=sys.stderr)
        sys.exit(1)
    data[year][args.name] = {
        "target": args.target,
        "current": 0,
        "unit": args.unit,
        "created_at": datetime.now().isoformat(),
    }
    save_data(data)
    print(f"已添加 {year} 年目标：{args.name}（{args.target}{args.unit}）")


def cmd_update(args):
    data = load_data()
    year = str(args.year or get_current_year())
    if year not in data or args.name not in data[year]:
        print(f"未找到 {year} 年的目标 '{args.name}'。", file=sys.stderr)
        sys.exit(1)
    goal = data[year][args.name]
    if args.increment:
        new_current = goal["current"] + args.current
    else:
        new_current = args.current
    if new_current < 0:
        print("进度不能为负数")
        return
    if new_current > goal["target"]:
        ans = input(f"进度{new_current}超过目标{goal['target']}，是否直接标记完成？(y/n) ")
        if ans.strip().lower() == "y":
            new_current = goal["target"]
        else:
            print("已取消更新")
            return
    goal["current"] = new_current
    goal["updated_at"] = datetime.now().isoformat()
    save_data(data)
    pct = (goal["current"] / goal["target"]) * 100 if goal["target"] else 0
    print(f"已更新：{args.name}  进度 {goal['current']}/{goal['target']}{goal['unit']}（{pct:.1f}%）")


def cmd_list(args):
    data = load_data()
    years = [str(args.year)] if args.year else sorted(data.keys(), reverse=True)
    found = False
    for year in years:
        if year not in data or not data[year]:
            continue
        found = True
        print(f"=== {year} 年目标 ===")
        for name, g in data[year].items():
            pct = (g["current"] / g["target"]) * 100 if g["target"] else 0
            bar_len = 20
            filled = int(bar_len * g["current"] / g["target"]) if g["target"] else 0
            bar = "█" * filled + "░" * (bar_len - filled)
            print(f"  {name}")
            print(f"    [{bar}] {g['current']}/{g['target']}{g['unit']}  {pct:.1f}%")
    if not found:
        print("暂无目标。")


def cmd_on_track(args):
    data = load_data()
    today = date.today()
    year = args.year or today.year
    year_int = year
    year_str = str(year)
    if year_str not in data or not data[year_str]:
        print(f"{year_int} 年暂无目标。")
        return

    if year_int == today.year:
        year_start = date(year_int, 1, 1)
        day_of_year = (today - year_start).days + 1
    else:
        day_of_year = 365

    is_leap = (year_int % 4 == 0 and year_int % 100 != 0) or (year_int % 400 == 0)
    total_days = 366 if is_leap else 365
    year_ratio = day_of_year / total_days

    print(f"=== {year_int} 年目标进度评估（截至第 {day_of_year}/{total_days} 天，期望进度 {year_ratio*100:.1f}%）===")
    any_goal = False
    for name, g in data[year_str].items():
        any_goal = True
        expected = year_ratio * g["target"]
        actual_ratio = g["current"] / g["target"] if g["target"] else 0
        on_track = g["current"] >= expected * 0.8
        status = "✓ 进度正常" if on_track else "⚠ 略有落后"
        print(f"  [{status}] {name}: 预期进度{expected:.1f}{g['unit']}，当前{g['current']}{g['unit']}")
    if not any_goal:
        print(f"{year_int} 年暂无目标。")


def main():
    parser = argparse.ArgumentParser(description="年度目标追踪工具")
    sub = parser.add_subparsers(dest="command")

    p_add = sub.add_parser("add", help="添加新目标")
    p_add.add_argument("name", help="目标名称")
    p_add.add_argument("--target", type=float, required=True, help="目标数值")
    p_add.add_argument("--unit", default="", help="单位（如 本、公里）")
    p_add.add_argument("--year", type=int, help="年份，默认今年")

    p_upd = sub.add_parser("update", help="更新目标进度")
    p_upd.add_argument("name", help="目标名称")
    p_upd.add_argument("current", type=float, help="当前进度数值")
    p_upd.add_argument("--year", type=int, help="年份，默认今年")
    p_upd.add_argument("--increment", action="store_true", help="累加当前进度而非覆盖")

    p_list = sub.add_parser("list", help="列出目标")
    p_list.add_argument("--year", type=int, help="查看指定年份")

    p_ot = sub.add_parser("on-track", help="评估目标是否按计划进行")
    p_ot.add_argument("--year", type=int, help="查看指定年份")

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(0)

    if args.command == "add":
        cmd_add(args)
    elif args.command == "update":
        cmd_update(args)
    elif args.command == "list":
        cmd_list(args)
    elif args.command == "on-track":
        cmd_on_track(args)


if __name__ == "__main__":
    main()
