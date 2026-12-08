import unittest
from pipelines.analysis.security_policy import DemoPrincipal,authorize,readiness
class SecurityTests(unittest.TestCase):
    def principal(self,*roles):
        return DemoPrincipal("DEMO-A",frozenset(roles),frozenset({"TS_GTL"}))
    def test_allowed(self):
        self.assertTrue(authorize(self.principal("trainer"),"evidence.submit","TS_GTL","INTERNAL"))
    def test_default_deny(self):
        self.assertFalse(authorize(None,"evidence.submit","TS_GTL","INTERNAL"))
    def test_unknown_role(self):
        self.assertFalse(authorize(self.principal("trainer","unknown"),"evidence.submit","TS_GTL","INTERNAL"))
    def test_scope(self):
        self.assertFalse(authorize(self.principal("trainer"),"evidence.submit","DEMO_OTHER","INTERNAL"))
    def test_sensitive(self):
        for c in ("PERSONAL","RESTRICTED","CONFIDENTIAL","UNKNOWN"):
            self.assertFalse(authorize(self.principal("trainer"),"evidence.submit","TS_GTL",c))
    def test_admin(self):
        self.assertFalse(authorize(self.principal("technical_admin"),"decision.approve","TS_GTL","INTERNAL","DEMO-B"))
    def test_self_review(self):
        self.assertFalse(authorize(self.principal("assessor","trainer"),"evidence.review","TS_GTL","INTERNAL","DEMO-A"))
    def test_review(self):
        self.assertTrue(authorize(self.principal("assessor"),"evidence.review","TS_GTL","INTERNAL","DEMO-B"))
    def test_missing_author(self):
        self.assertFalse(authorize(self.principal("assessor"),"evidence.review","TS_GTL","INTERNAL"))
    def test_gate(self):
        self.assertFalse(readiness()["real_data_authorized"])
