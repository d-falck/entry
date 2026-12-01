import importlib.util
from pathlib import Path
import sys
import unittest
import urllib.request

directory=Path(__file__).resolve().parents[1]/'deploy'
sys.path.insert(0,str(directory))
try:
    spec=importlib.util.spec_from_file_location('retry',directory/'retry.py')
    retry=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(retry)
finally:sys.path.pop(0)


class RecoverDeploymentInputs(unittest.TestCase):
    def test_log_redirect_does_not_forward_github_token_to_storage(self):
        request=urllib.request.Request('https://api.github.com/repos/owner/repo/actions/jobs/1/logs',headers={'Authorization':'Bearer test-only-token'})
        redirected=retry.SafeLogRedirect().redirect_request(request,None,302,'Found',{},'https://storage.example.com/signed-log')
        self.assertIsNone(redirected.get_header('Authorization'))

    def test_recovers_only_google_fields(self):
        log='2026-12-01T00:00:00Z   ENTRY_GOOGLE_EMAIL: owner@example.com\n2026-12-01T00:00:00Z   GOOGLE_CLIENT_ID: 123.apps.googleusercontent.com\n2026-12-01T00:00:00Z   FLY_API_TOKEN: never-copy-this\n'
        self.assertEqual(retry.recover_inputs(log),{'ENTRY_GOOGLE_EMAIL':'owner@example.com','GOOGLE_CLIENT_ID':'123.apps.googleusercontent.com'})

    def test_conflicting_accounts_are_rejected(self):
        log=' env ENTRY_GOOGLE_EMAIL: first@example.com\n env ENTRY_GOOGLE_EMAIL: second@example.com\n env GOOGLE_CLIENT_ID: 123.apps.googleusercontent.com\n'
        with self.assertRaises(RuntimeError):retry.recover_inputs(log)

    def test_missing_or_masked_inputs_are_rejected(self):
        for log in ['', ' env ENTRY_GOOGLE_EMAIL: ***\n env GOOGLE_CLIENT_ID: 123.apps.googleusercontent.com\n']:
            with self.assertRaises(RuntimeError):retry.recover_inputs(log)
