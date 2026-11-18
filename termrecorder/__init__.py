"""
TermRecorder - 终端调试会话录制与结构化存储

一个专注于将终端调试会话录制为结构化、可检索 JSON 的工具，
解决调试知识沉淀和复现困难的问题。
"""

__version__ = "0.1.0"
__author__ = "TermRecorder Team"

from typing import Dict, Any, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime
import json
import os
import subprocess
import tempfile
import uuid
from pathlib import Path


@dataclass
class CommandEvent:
    """单个命令事件"""
    timestamp: str
    command: str
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: float
    cwd: str
    env_vars: Dict[str, str] = field(default_factory=dict)
    session_id: Optional[str] = None
    event_id: Optional[str] = None


@dataclass
class Session:
    """调试会话"""
    session_id: str
    title: str
    tag: str
    created_at: str
    duration_ms: float
    command_count: int
    exit_code: int
    events: list = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


class SessionRecorder:
    """会话录制器"""
    
    def __init__(self, output_dir: Optional[str] = None):
        self.output_dir = Path(output_dir or os.path.expanduser("~/.termrecorder/sessions"))
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.current_session: Optional[Session] = None
        self.events: list = []
    
    def start_session(self, title: str, tag: str = "debug") -> str:
        """开始新的录制会话"""
        session_id = str(uuid.uuid4())[:8]
        self.current_session = Session(
            session_id=session_id,
            title=title,
            tag=tag,
            created_at=datetime.now().isoformat(),
            duration_ms=0.0,
            command_count=0,
            events=[]
        )
        return session_id
    
    def record_command(self, command: str, cwd: str = ".") -> CommandEvent:
        """记录单个命令"""
        if not self.current_session:
            raise RuntimeError("No active session. Call start_session() first.")
        
        start_time = datetime.now()
        
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                cwd=cwd,
                timeout=300  # 5分钟超时
            )
            exit_code = result.returncode
            stdout = result.stdout
            stderr = result.stderr
        except subprocess.TimeoutExpired as e:
            exit_code = -1
            stdout = e.stdout or ""
            stderr = str(e)
        except Exception as e:
            exit_code = -2
            stdout = ""
            stderr = str(e)
        
        end_time = datetime.now()
        duration_ms = (end_time - start_time).total_seconds() * 1000
        
        event = CommandEvent(
            timestamp=end_time.isoformat(),
            command=command,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr,
            duration_ms=duration_ms,
            cwd=os.path.abspath(cwd),
            session_id=self.current_session.session_id,
            event_id=str(uuid.uuid4())[:8]
        )
        
        self.events.append(event)
        self.current_session.events.append(event)
        self.current_session.command_count += 1
        
        return event
    
    def stop_session(self) -> Session:
        """停止当前会话并保存"""
        if not self.current_session:
            raise RuntimeError("No active session.")
        
        # 计算总时长
        if self.events:
            first_ts = datetime.fromisoformat(self.events[0].timestamp)
            last_ts = datetime.fromisoformat(self.events[-1].timestamp)
            self.current_session.duration_ms = (last_ts - first_ts).total_seconds() * 1000
        
        # 保存会话
        self.current_session.exit_code = 0 if all(e.exit_code == 0 for e in self.events) else -1
        
        # 写入文件
        session_file = self.output_dir / f"{self.current_session.session_id}.json"
        with open(session_file, 'w', encoding='utf-8') as f:
            f.write(self.current_session.to_json())
        
        saved_session = self.current_session
        self.current_session = None
        self.events = []
        
        return saved_session
    
    def save_session(self) -> str:
        """保存当前会话"""
        if not self.current_session:
            raise RuntimeError("No active session.")
        
        session_file = self.output_dir / f"{self.current_session.session_id}.json"
        with open(session_file, 'w', encoding='utf-8') as f:
            f.write(self.current_session.to_json())
        
        return str(session_file)
    
    def load_session(self, session_id: str) -> Session:
        """加载已保存的会话"""
        session_file = self.output_dir / f"{session_id}.json"
        if not session_file.exists():
            raise FileNotFoundError(f"Session {session_id} not found")
        
        with open(session_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        session = Session(**data)
        session.events = [CommandEvent(**e) for e in data.get('events', [])]
        return session
    
    def list_sessions(self, tag: Optional[str] = None) -> list:
        """列出所有会话"""
        sessions = []
        for f in self.output_dir.glob("*.json"):
            with open(f, 'r', encoding='utf-8') as fp:
                data = json.load(fp)
            if tag is None or data.get('tag') == tag:
                sessions.append({
                    'session_id': data['session_id'],
                    'title': data['title'],
                    'tag': data['tag'],
                    'created_at': data['created_at'],
                    'duration_ms': data['duration_ms'],
                    'command_count': data['command_count']
                })
        return sorted(sessions, key=lambda x: x['created_at'], reverse=True)


def replay_session(session: Session, dry_run: bool = False) -> None:
    """复现会话"""
    print(f"复现会话: {session.title}")
    print(f"会话ID: {session.session_id}")
    print(f"事件数: {len(session.events)}")
    print("-" * 50)
    
    for i, event in enumerate(session.events, 1):
        print(f"\n[{i}] {event.timestamp}")
        print(f"    命令: {event.command}")
        print(f"    当前目录: {event.cwd}")
        print(f"    退出码: {event.exit_code}")
        print(f"    时长: {event.duration_ms:.2f}ms")
        
        if event.stdout:
            print(f"    输出 ({len(event.stdout)}字符):")
            for line in event.stdout.split('\n')[:10]:  # 限制显示行数
                print(f"      {line[:80]}")  # 限制每行长度
            if len(event.stdout.split('\n')) > 10:
                print(f"      ...显示前10行，共{len(event.stdout.split('\n'))}行")
        
        if event.stderr and event.stderr.strip():
            print(f"    错误: {event.stderr[:200]}")