#!/usr/bin/env python3
"""
TermRecorder 命令行界面
"""

import argparse
import sys
import os
import json
from pathlib import Path
from typing import Optional

from . import SessionRecorder, Session, replay_session


def cmd_record(args):
    """开始录制会话"""
    recorder = SessionRecorder(args.output_dir)
    
    print(f"开始录制会话: {args.title}")
    print(f"标签: {args.tag}")
    print("输入 'exit' 或 'quit' 结束录制，或按 Ctrl+D")
    print("-" * 50)
    
    session_id = recorder.start_session(args.title, args.tag)
    
    try:
        while True:
            try:
                command = input(f"$ ").strip()
                if command.lower() in ('exit', 'quit'):
                    break
                if not command:
                    continue
                
                event = recorder.record_command(command, args.cwd or ".")
                
                if event.stdout:
                    print(event.stdout, end="")
                if event.stderr:
                    print(event.stderr, file=sys.stderr, end="")
                    
            except EOFError:
                break
    except KeyboardInterrupt:
        print("\n录制被中断")
    
    session = recorder.stop_session()
    print("-" * 50)
    print(f"会话已保存: session_{session_id}.json")
    print(f"事件数: {session.command_count}")


def cmd_list(args):
    """列出会话"""
    recorder = SessionRecorder(args.output_dir)
    sessions = recorder.list_sessions(args.tag)
    
    if not sessions:
        print("没有找到会话")
        return
    
    print(f"找到 {len(sessions)} 个会话:")
    print("-" * 70)
    print(f"{'ID':<10} {'标题':<30} {'标签':<15} {'时长':<10} {'事件数':<8}")
    print("-" * 70)
    
    for s in sessions[:args.limit]:
        duration = f"{s['duration_ms']/1000:.1f}s" if s['duration_ms'] > 0 else "0.0s"
        print(f"{s['session_id']:<10} {s['title'][:30]:<30} {s['tag']:<15} {duration:<10} {s['command_count']:<8}")


def cmd_view(args):
    """查看会话详情"""
    recorder = SessionRecorder(args.output_dir)
    
    try:
        session = recorder.load_session(args.session_id)
    except FileNotFoundError:
        print(f"会话 {args.session_id} 不存在")
        return
    
    print(f"会话ID: {session.session_id}")
    print(f"标题: {session.title}")
    print(f"标签: {session.tag}")
    print(f"创建时间: {session.created_at}")
    print(f"时长: {session.duration_ms/1000:.2f}秒")
    print(f"事件数: {session.command_count}")
    print("-" * 70)
    
    if args.json:
        print(json.dumps(session.to_dict(), indent=2, ensure_ascii=False))
    else:
        print("\n事件列表:")
        for i, event in enumerate(session.events, 1):
            status = "✓" if event.exit_code == 0 else "✗"
            print(f"\n[{i}] {status} {event.timestamp}")
            print(f"    命令: {event.command}")
            print(f"    时长: {event.duration_ms:.2f}ms, 退出码: {event.exit_code}")


def cmd_replay(args):
    """复现会话"""
    recorder = SessionRecorder(args.output_dir)
    
    try:
        session = recorder.load_session(args.session_id)
    except FileNotFoundError:
        print(f"会话 {args.session_id} 不存在")
        return
    
    if args.dry_run:
        print("干运行模式 - 显示即将执行的命令:")
        for event in session.events:
            print(f"  {event.command}")
        return
    
    replay_session(session, dry_run=args.dry_run)


def cmd_analyze(args):
    """分析会话"""
    recorder = SessionRecorder(args.output_dir)
    sessions = recorder.list_sessions()
    
    if not sessions:
        print("没有找到会话")
        return
    
    print("会话分析报告")
    print("=" * 50)
    
    total_duration = 0
    total_events = 0
    tag_counts = {}
    error_count = 0
    
    for s in sessions:
        total_duration += s['duration_ms']
        total_events += s['command_count']
        tag = s['tag']
        tag_counts[tag] = tag_counts.get(tag, 0) + 1
        
        if s['command_count'] > 0:
            # 加载会话检查错误
            try:
                session = recorder.load_session(s['session_id'])
                if session.exit_code != 0:
                    error_count += 1
            except:
                pass
    
    print(f"\n总会话数: {len(sessions)}")
    print(f"总事件数: {total_events}")
    print(f"总时长: {total_duration/1000:.2f}秒")
    print(f"错误会话数: {error_count}")
    print(f"\n标签分布:")
    for tag, count in sorted(tag_counts.items()):
        print(f"  {tag}: {count}")


def main():
    parser = argparse.ArgumentParser(
        prog='termrecorder',
        description='Record terminal debugging sessions as structured, searchable JSON'
    )
    
    parser.add_argument('--version', action='version', version='%(prog)s 0.1.0')
    parser.add_argument('--output-dir', '-o', default=None,
                        help='会话存储目录，默认: ~/.termrecorder/sessions')
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # record 命令
    parser_record = subparsers.add_parser('record', help='开始录制会话')
    parser_record.add_argument('title', nargs='?', default='调试会话', help='会话标题')
    parser_record.add_argument('--tag', '-t', default='debug', help='会话标签')
    parser_record.add_argument('--cwd', '-c', default='.', help='工作目录')
    parser_record.set_defaults(func=cmd_record)
    
    # list 命令
    parser_list = subparsers.add_parser('list', help='列出所有会话')
    parser_list.add_argument('--tag', '-t', help='按标签筛选')
    parser_list.add_argument('--limit', '-n', type=int, default=20, help='限制数量')
    parser_list.set_defaults(func=cmd_list)
    
    # view 命令
    parser_view = subparsers.add_parser('view', help='查看会话详情')
    parser_view.add_argument('session_id', help='会话ID')
    parser_view.add_argument('--json', '-j', action='store_true', help='JSON格式输出')
    parser_view.set_defaults(func=cmd_view)
    
    # replay 命令
    parser_replay = subparsers.add_parser('replay', help='复现会话')
    parser_replay.add_argument('session_id', help='会话ID')
    parser_replay.add_argument('--dry-run', '-d', action='store_true', help='干运行模式')
    parser_replay.set_defaults(func=cmd_replay)
    
    # analyze 命令
    parser_analyze = subparsers.add_parser('analyze', help='分析会话')
    parser_analyze.set_defaults(func=cmd_analyze)
    
    args = parser.parse_args()
    
    if args.command is None:
        parser.print_help()
        return 1
    
    args.func(args)
    return 0


if __name__ == '__main__':
    sys.exit(main())