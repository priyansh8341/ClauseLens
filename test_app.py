import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import server
from core import compare, retrieve, validate_brief


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = patch.object(server, 'DB', Path(self.tmp.name)/'reviews.db')
        self.db.start()
        self.client = TestClient(server.app)

    def tearDown(self):
        self.db.stop()
        self.tmp.cleanup()

    def create(self, before='Keep records for 90 days.', after='Keep records for 30 days.'):
        r = self.client.post('/api/reviews', json={'title':'Retention policy','before':before,'after':after})
        self.assertEqual(r.status_code, 200)
        return r.json()

    def test_immutable_snapshot_and_export(self):
        first = self.create()
        second = self.create(after='Keep records for 15 days.')
        saved = self.client.get('/api/reviews/'+first['id']).json()
        self.assertNotEqual(first['id'], second['id'])
        self.assertEqual(saved['after_text'], 'Keep records for 30 days.')
        self.assertEqual(self.client.get('/api/reviews/'+first['id']+'/export').json()['comparison'], first['comparison'])

    def test_exact_change_locations_insertion_deletion(self):
        diff=compare('Header\nKeep records\nFooter','Header\nFooter\nNew paragraph')
        self.assertEqual(diff['changes'][0]['before_lines'], [2,2])
        self.assertIsNone(diff['changes'][0]['after_lines'])
        self.assertEqual(diff['changes'][1]['after_lines'], [3,3])

    def test_no_change_skips_model(self):
        r=self.create('Unchanged document','Unchanged document')
        with patch.object(server,'call_model') as model:
            b=self.client.post('/api/reviews/'+r['id']+'/brief',json={}).json()
        model.assert_not_called()
        self.assertEqual(b['status'],'no_evidence')

    def test_unsupported_query_skips_model(self):
        r=self.create()
        with patch.object(server,'call_model') as model:
            b=self.client.post('/api/reviews/'+r['id']+'/brief',json={'question':'volcanoes'}).json()
        model.assert_not_called()
        self.assertEqual(b['status'],'no_evidence')

    def test_valid_quotation_saved(self):
        r=self.create()
        raw={'findings':[{'change_id':'C001','side':'after','quote':'Keep records for 30 days.','explanation':'The revised text states a 30-day retention period.'}]}
        with patch.object(server,'call_model',return_value=json.dumps(raw)):
            b=self.client.post('/api/reviews/'+r['id']+'/brief',json={}).json()
        self.assertEqual(b['status'],'citation_checked')
        self.assertEqual(len(self.client.get('/api/reviews/'+r['id']).json()['briefs']),1)

    def test_hallucinated_quotation_rejected(self):
        r=self.create()
        raw={'findings':[{'change_id':'C001','side':'after','quote':'Keep records forever.','explanation':'The rule now requires permanent retention.'}]}
        with patch.object(server,'call_model',return_value=json.dumps(raw)):
            b=self.client.post('/api/reviews/'+r['id']+'/brief',json={}).json()
        self.assertEqual(b['status'],'rejected')
        self.assertNotIn('findings',b['detail'])
        self.assertEqual(self.client.get('/api/reviews/'+r['id']).json()['comparison'],r['comparison'])

    def test_unknown_citation_and_wrong_side(self):
        changes=compare('Keep records for 90 days.','Keep records for 30 days.')['changes']
        for cid,side in [('C999','after'),('C001','before')]:
            with self.assertRaises(ValueError):
                validate_brief({'findings':[dict(change_id=cid,side=side,quote='Keep records for 30 days.',explanation='The period has been revised.')]},changes)

    def test_bad_json_and_model_timeout_rejected(self):
        r=self.create()
        for mock in [patch.object(server,'call_model',return_value='not JSON'),patch.object(server,'call_model',side_effect=TimeoutError)]:
            with mock:
                b=self.client.post('/api/reviews/'+r['id']+'/brief',json={}).json()
            self.assertEqual(b['status'],'rejected')

    def test_localhost_and_origin_boundary(self):
        self.assertEqual(self.client.post('/api/reviews',headers={'Origin':'https://evil.test'},json={}).status_code,403)
        self.assertEqual(self.client.get('/api/health',headers={'Host':'attacker.test'}).status_code,403)

    def test_empty_or_oversized_input(self):
        for text in ['  ','x'*80001,'\n'.join(['line']*1601)]:
            self.assertEqual(self.client.post('/api/reviews',json={'title':'test','before':text,'after':'new'}).status_code,422)

    def test_retrieval_selects_relevant_change(self):
        changes=compare('Approval by manager\n\nKeep records for 90 days.','Approval by finance\n\nKeep records for 30 days.')['changes']
        self.assertEqual([c['id'] for c in retrieve(changes,'records')],['C002'])

    def test_retrieval_uses_nearby_heading(self):
        changes=compare('Retention\n\nKeep records for 90 days.','Retention\n\nKeep records for 30 days.')['changes']
        self.assertEqual([c['id'] for c in retrieve(changes,'retention')],['C001'])


if __name__=='__main__':unittest.main()
