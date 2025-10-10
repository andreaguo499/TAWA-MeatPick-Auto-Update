"""
Tests for services.sap_fake module
Tests FakeSession functionality and trace logging
"""
import pytest
import sys
from pathlib import Path
import tempfile
import os

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from services.sap_fake import FakeSession, FakeElement, get_fake_session, wait_ready_fake, status_text_fake


class TestFakeSession:
    """Test cases for FakeSession class"""
    
    def test_fake_session_creation(self):
        """Test creating a fake session"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            assert session.trace_file == Path(trace_file)
            assert len(session.interactions) == 0
            assert session.current_window == "wnd[0]"
            assert trace_file in str(session.trace_file)
    
    def test_find_by_id(self):
        """Test FindById method"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            element = session.FindById("wnd[0]/usr/txtLTAK-TANUM")
            
            assert isinstance(element, FakeElement)
            assert element.path == "wnd[0]/usr/txtLTAK-TANUM"
            assert len(session.interactions) == 1
            assert session.interactions[0]["action"] == "FindById"
            assert session.interactions[0]["path"] == "wnd[0]/usr/txtLTAK-TANUM"
    
    def test_maximize(self):
        """Test maximize method"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            session.maximize()
            
            assert len(session.interactions) == 1
            assert session.interactions[0]["action"] == "maximize"
            assert session.interactions[0]["path"] == "wnd[0]"
    
    def test_send_vkey(self):
        """Test sendVKey method"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            session.sendVKey(0)
            
            assert len(session.interactions) == 1
            assert session.interactions[0]["action"] == "sendVKey"
            assert session.interactions[0]["path"] == "wnd[0]"
            assert session.interactions[0]["value"] == 0
    
    def test_get_status_text(self):
        """Test get_status_text method"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            status = session.get_status_text()
            
            assert status == "Transfer order has been confirmed successfully"
    
    def test_trace_file_creation(self):
        """Test that trace file is created and contains interactions"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            # Perform some operations
            session.FindById("wnd[0]/usr/txtLTAK-TANUM")
            session.sendVKey(0)
            
            # Check that trace file exists and contains data
            assert os.path.exists(trace_file)
            
            with open(trace_file, 'r', encoding='utf-8') as f:
                content = f.read()
                assert "=== Fake SAP Session Trace ===" in content
                assert "FindById" in content
                assert "sendVKey" in content
    
    def test_get_interactions_summary(self):
        """Test get_interactions_summary method"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            session.FindById("wnd[0]/usr/txtLTAK-TANUM")
            session.sendVKey(0)
            
            summary = session.get_interactions_summary()
            
            assert "session_start" in summary
            assert "total_interactions" in summary
            assert "interactions" in summary
            assert "trace_file" in summary
            assert summary["total_interactions"] == 2
            assert len(summary["interactions"]) == 2


class TestFakeElement:
    """Test cases for FakeElement class"""
    
    def test_fake_element_creation(self):
        """Test creating a fake element"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            element = FakeElement("wnd[0]/usr/txtLTAK-TANUM", session)
            
            assert element.path == "wnd[0]/usr/txtLTAK-TANUM"
            assert element.session == session
    
    def test_text_property(self):
        """Test Text property getter and setter"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            element = FakeElement("wnd[0]/usr/txtLTAK-TANUM", session)
            
            # Test setter
            element.Text = "TO123456"
            assert element._text == "TO123456"
            assert len(session.interactions) == 1
            assert session.interactions[0]["action"] == "set_Text"
            assert session.interactions[0]["value"] == "TO123456"
            
            # Test getter
            text = element.Text
            assert text == "TO123456"
            assert len(session.interactions) == 2
            assert session.interactions[1]["action"] == "get_Text"
    
    def test_key_property(self):
        """Test Key property getter and setter"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            element = FakeElement("wnd[0]/usr/cmbRL03T-DUNKL", session)
            
            # Test setter
            element.Key = "H"
            assert element._key == "H"
            assert len(session.interactions) == 1
            assert session.interactions[0]["action"] == "set_Key"
            assert session.interactions[0]["value"] == "H"
            
            # Test getter
            key = element.Key
            assert key == "H"
            assert len(session.interactions) == 2
            assert session.interactions[1]["action"] == "get_Key"
    
    def test_caret_position_property(self):
        """Test caretPosition property getter and setter"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            element = FakeElement("wnd[0]/usr/txtLTAP-NISTA", session)
            
            # Test setter
            element.caretPosition = 3
            assert element._caret_position == 3
            assert len(session.interactions) == 1
            assert session.interactions[0]["action"] == "set_caretPosition"
            assert session.interactions[0]["value"] == 3
            
            # Test getter
            pos = element.caretPosition
            assert pos == 3
            assert len(session.interactions) == 2
            assert session.interactions[1]["action"] == "get_caretPosition"
    
    def test_set_focus(self):
        """Test SetFocus method"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            element = FakeElement("wnd[0]/usr/radRL03T-QENTR", session)
            
            element.SetFocus()
            
            assert len(session.interactions) == 1
            assert session.interactions[0]["action"] == "SetFocus"
    
    def test_press(self):
        """Test press method"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            element = FakeElement("wnd[0]/tbar[0]/btn[0]", session)
            
            element.press()
            
            assert len(session.interactions) == 1
            assert session.interactions[0]["action"] == "press"
    
    def test_select(self):
        """Test Select method"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            element = FakeElement("wnd[0]/mbar/menu[2]/menu[2]/menu[4]", session)
            
            element.Select()
            
            assert len(session.interactions) == 1
            assert session.interactions[0]["action"] == "Select"


class TestHelperFunctions:
    """Test cases for helper functions"""
    
    def test_get_fake_session(self):
        """Test get_fake_session function"""
        session = get_fake_session()
        
        assert isinstance(session, FakeSession)
        assert session.trace_file == Path("logs/mock_trace.txt")
    
    def test_wait_ready_fake(self):
        """Test wait_ready_fake function"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            wait_ready_fake(session, 0.1)
            
            assert len(session.interactions) == 1
            assert session.interactions[0]["action"] == "wait_ready"
            assert session.interactions[0]["path"] == "fake_wait"
            assert session.interactions[0]["value"] == 0.1
    
    def test_status_text_fake(self):
        """Test status_text_fake function"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            status = status_text_fake(session)
            
            assert status == "Transfer order has been confirmed successfully"
            assert len(session.interactions) == 1
            assert session.interactions[0]["action"] == "status_text"
            assert session.interactions[0]["path"] == "wnd[0]/sbar"


class TestIntegration:
    """Integration tests for fake SAP session"""
    
    def test_complete_lt11_workflow(self):
        """Test complete LT11 workflow simulation"""
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_file = os.path.join(temp_dir, "test_trace.txt")
            session = FakeSession(trace_file)
            
            # Simulate LT11 workflow
            session.FindById("wnd[0]").maximize()
            session.FindById("wnd[0]/tbar[0]/okcd").Text = "/nlt11"
            session.FindById("wnd[0]").sendVKey(0)
            wait_ready_fake(session)
            
            # Enter TO details
            session.FindById("wnd[0]/usr/txtLTAK-TANUM").Text = "TO123456"
            session.FindById("wnd[0]/usr/txtRL03T-TAPOS").Text = "10"
            session.FindById("wnd[0]/usr/ctxtLTAK-LGNUM").Text = "SC1"
            
            # Enter quantity and confirm
            session.FindById("wnd[0]/usr/txtLTAP-NISTA").Text = "100"
            session.FindById("wnd[0]").sendVKey(0)
            
            # Get final status
            status = status_text_fake(session)
            
            # Verify all interactions were recorded
            summary = session.get_interactions_summary()
            assert summary["total_interactions"] > 5
            assert status == "Transfer order has been confirmed successfully"
            
            # Verify trace file contains all operations
            with open(trace_file, 'r', encoding='utf-8') as f:
                content = f.read()
                assert "maximize" in content
                assert "set_Text" in content
                assert "sendVKey" in content
                assert "wait_ready" in content
