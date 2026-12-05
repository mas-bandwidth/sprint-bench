import json
import unittest
import policy_adapter as a


def lines(rows):
    return b"".join(json.dumps(r).encode()+b"\n" for r in rows)


class PolicyGradeTest(unittest.TestCase):
    def setUp(self):
        self.rows=a.case_rows(lines([dict(id='a',call='query',args=[],want={'value':True}),
                                     dict(id='b',call='query',args=[],want={'fail':'invalid'})]))
        self.right=[{'id':'a','got':{'value':True}},{'id':'b','got':{'fail':'invalid'}}]

    def test_order_independent_complete(self):
        self.assertEqual(a.adjudicate(self.rows,0,lines(self.right[::-1])),('green','',[]))

    def test_boolean_is_not_integer(self):
        wrong=[{'id':'a','got':{'value':1}},self.right[1]]
        self.assertEqual(a.adjudicate(self.rows,0,lines(wrong)),('red','mismatch',['case-0000']))

    def test_first_mismatch_plus_duplicate(self):
        wrong=[{'id':'a','got':{'value':False}},*self.right]
        self.assertEqual(a.adjudicate(self.rows,0,lines(wrong)),('hold','duplicate-result',[]))

    def test_blank_and_incomplete(self):
        for raw in (b'',lines(self.right[:1])):
            self.assertEqual(a.adjudicate(self.rows,0,raw),('hold','missing-output',[]))

    def test_malformed(self):
        for raw in (b'bad',b'{"id":"a","id":"b","got":{"value":true}}',lines([{'id':'a','got':{}},self.right[1]])):
            self.assertEqual(a.adjudicate(self.rows,0,raw),('hold','malformed-output',[]))

    def test_unknown(self):
        self.assertEqual(a.adjudicate(self.rows,0,lines([{'id':'wrong','got':{'value':True}}])),('hold','unexpected-result',[]))

    def test_no_completed_semantic_response(self):
        self.assertEqual(a.adjudicate(self.rows,0,lines([{'id':'a','got':{'error':'stopped'}},self.right[1]])),('hold','case-exit',[]))

    def test_exit_status(self):
        self.assertEqual(a.adjudicate(self.rows,127,lines(self.right)),('hold','missing-tool',[]))
        self.assertEqual(a.adjudicate(self.rows,1,lines(self.right)),('hold','policy runner exit 1',[]))

    def test_bad_ledger(self):
        for rows in ([],[{'id':'a','want':{'value':0}}],[{'id':'a','call':'q','args':[],'want':{'unknown':1}}]):
            with self.assertRaises(ValueError): a.case_rows(lines(rows))


if __name__=='__main__': unittest.main()
