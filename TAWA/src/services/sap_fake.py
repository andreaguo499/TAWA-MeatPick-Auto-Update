# services/sap_fake.py - Mock SAP session for testing and dry-run mode

class MockSAPControl:
    """Mock SAP control object"""
    
    def __init__(self, **kwargs):
        self.text = ""
        self.key = ""
        self.caretPosition = 0
        
    def setFocus(self):
        pass
    
    def press(self):
        pass
    
    def sendVKey(self, key):
        pass
    
    @property
    def MessageType(self):
        return "S"  # Success
    
    @property
    def MessageNumber(self):
        return "000"
    
    @property
    def Text(self):
        return "Mock SAP operation completed successfully"

class MockSAPSession:
    """Mock SAP session for testing"""
    
    def __init__(self):
        self._controls = {}
    
    def FindById(self, path):
        """Mock FindById that returns a mock control"""
        if path not in self._controls:
            self._controls[path] = MockSAPControl()
        return self._controls[path]
    
    def sendVKey(self, key):
        pass

def get_fake_session():
    """Get a fake SAP session for testing"""
    return MockSAPSession()
