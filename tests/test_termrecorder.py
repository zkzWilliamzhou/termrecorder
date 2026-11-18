#!/usr/bin/env python3
"""
TermRecorder 测试
"""

import pytest
import json
import os
import tempfile
from pathlib import Path

from termrecorder import SessionRecorder, Session, CommandEvent, replay_session


class TestSessionRecorder:
    """测试 SessionRecorder 类"""
    
    def test_start_session(self):
        """测试开始会话"""
        with tempfile.TemporaryDirectory() as tmpdir:
            recorder = SessionRecorder(tmpdir)
            session_id = recorder.start_session("Test Session", "test")
            
            assert session_id is not None
            assert len(session_id) == 8
            assert recorder.current_session is not None
            assert recorder.current_session.title == "Test Session"
    
    def test_record_command(self):
        """测试录制命令"""
        with tempfile.TemporaryDirectory() as tmpdir:
            recorder = SessionRecorder(tmpdir)
            recorder.start_session("Test", "test")
            
            event = recorder.record_command("echo hello", tmpdir)
            
            assert event.command == "echo hello"
            assert event.exit_code == 0
            assert "hello" in event.stdout
            assert event.session_id is not None
    
    def test_stop_session(self):
        """测试停止会话"""
        with tempfile.TemporaryDirectory() as tmpdir:
            recorder = SessionRecorder(tmpdir)
            recorder.start_session("Test Session", "test")
            recorder.record_command("echo test", tmpdir)
            
            session = recorder.stop_session()
            
            assert session is not None
            assert session.session_id is not None
            assert session.command_count == 1
            
            # 检查文件是否保存
            session_file = Path(tmpdir) / f"{session.session_id}.json"
            assert session_file.exists()
            
            with open(session_file) as f:
                data = json.load(f)
            assert data['title'] == "Test Session"
    
    def test_load_session(self):
        """测试加载会话"""
        with tempfile.TemporaryDirectory() as tmpdir:
            recorder = SessionRecorder(tmpdir)
            recorder.start_session("Load Test", "test")
            recorder.record_command("echo load", tmpdir)
            session = recorder.stop_session()
            
            # 加载会话
            loaded = recorder.load_session(session.session_id)
            
            assert loaded.title == "Test Session"
            assert len(loaded.events) == 1
    
    def test_list_sessions(self):
        """测试列出会话"""
        with tempfile.TemporaryDirectory() as tmpdir:
            recorder = SessionRecorder(tmpdir)
            
            # 创建两个会话
            recorder.start_session("Session 1", "debug")
            recorder.record_command("echo 1", tmpdir)
            recorder.stop_session()
            
            recorder.start_session("Session 2", "release")
            recorder.record_command("echo 2", tmpdir)
            recorder.stop_session()
            
            # 列出所有
            all_sessions = recorder.list_sessions()
            assert len(all_sessions) == 2
            
            # 按标签筛选
            debug_sessions = recorder.list_sessions(tag="debug")
            assert len(debug_sessions) == 1
            assert debug_sessions[0]['title'] == "Session 1"


class TestCommandEvent:
    """测试 CommandEvent 类"""
    
    def test_success_event(self):
        """测试成功的命令事件"""
        event = CommandEvent(
            timestamp="2024-01-01T00:00:00",
            command="echo hello",
            exit_code=0,
            stdout="hello\n",
            stderr="",
            duration_ms=100.0,
            cwd="/tmp",
            session_id="test123",
            event_id="evt123"
        )
        
        assert event.exit_code == 0
        assert "hello" in event.stdout
    
    def test_error_event(self):
        """测试错误的命令事件"""
        event = CommandEvent(
            timestamp="2024-01-01T00:00:00",
            command="exit 1",
            exit_code=1,
            stdout="",
            stderr="error\n",
            duration_ms=50.0,
            cwd="/tmp",
            session_id="test123",
            event_id="evt123"
        )
        
        assert event.exit_code == 1
        assert "error" in event.stderr


class TestSession:
    """测试 Session 类"""
    
    def test_session_to_dict(self):
        """测试会话转字典"""
        session = Session(
            session_id="test123",
            title="Test",
            tag="debug",
            created_at="2024-01-01T00:00:00",
            duration_ms=1000.0,
            command_count=5
        )
        
        d = session.to_dict()
        assert d['session_id'] == "test123"
        assert d['title'] == "Test"
        assert d['tag'] == "debug"
    
    def test_session_to_json(self):
        """测试会话转 JSON"""
        session = Session(
            session_id="test123",
            title="Test",
            tag="debug",
            created_at="2024-01-01T00:00:00",
            duration_ms=1000.0,
            command_count=5
        )
        
        j = session.to_json()
        data = json.loads(j)
        assert data['session_id'] == "test123"


class TestReplaySession:
    """测试会话复现"""
    
    def test_replay_empty_session(self):
        """测试复现空会话"""
        session = Session(
            session_id="test123",
            title="Empty Session",
            tag="test",
            created_at="2024-01-01T00:00:00",
            duration_ms=0.0,
            command_count=0,
            events=[]
        )
        
        # 不应该抛出异常
        replay_session(session)
    
    def test_replay_session_with_events(self):
        """测试复现带事件的会话"""
        session = Session(
            session_id="test123",
            title="Test Session",
            tag="test",
            created_at="2024-01-01T00:00:00",
            duration_ms=100.0,
            command_count=2,
            events=[
                CommandEvent(
                    timestamp="2024-01-01T00:00:01",
                    command="echo hello",
                    exit_code=0,
                    stdout="hello\n",
                    stderr="",
                    duration_ms=10.0,
                    cwd="/tmp",
                    session_id="test123",
                    event_id="evt1"
                ),
                CommandEvent(
                    timestamp="2024-01-01T00:00:02",
                    command="ls",
                    exit_code=0,
                    stdout="file1.txt\nfile2.txt\n",
                    stderr="",
                    duration_ms=20.0,
                    cwd="/tmp",
                    session_id="test123",
                    event_id="evt2"
                )
            ]
        )
        
        replay_session(session)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])