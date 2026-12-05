"""The Scala T01 control must separately generate code for each schema and conceal routing."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
import case_ledger
import trial_jvm

SLOT='t01-table-scalars'


class ScalaT01(unittest.TestCase):
    def test_public_examples_and_language_scope(self):
        # The language's own ledger (the public rows plus the alternate-declaration rows) is held by the
        # private referee: the card pins its digest, and the public tree never falls back to the shared suite.
        problem=case_ledger.pin_problem(ROOT.parent/'cards',ROOT,'scala',SLOT)
        self.assertTrue(problem.startswith('missing case ledger'),problem)
        for lang in ('kotlin','scala'):
            build,launch=trial_jvm.recipe(lang,SLOT,ROOT)
            self.assertEqual(list(json.loads(build[-3])),['t01pilot','t01alternate'])
            self.assertEqual((build[-1],launch[-1]),('t01alternate','t01alternate'))
        build,_=trial_jvm.recipe('kotlin','t05-table-blobs',ROOT)
        self.assertEqual((list(json.loads(build[-3])),build[-1]),(['blobdemo'],''))

    def test_each_unit_generates_its_own_jar(self):
        build,_=trial_jvm.recipe('scala',SLOT,ROOT)
        program=build[3].removesuffix('sys.exit(main())\n')
        with tempfile.TemporaryDirectory() as tmp,patch.object(sys,'argv',['runner',*build[4:]]):
            root=Path(tmp)
            ns={}
            exec(program,ns)
            pilot=root/'tables/t01pilot/Pilot.schema'
            pilot.parent.mkdir(parents=True)
            pilot.write_text('baseline marker')
            generated={}
            def record(_,work,src,artifact,_cp):
                generated[artifact.name]=(src/'Pilot.schema').read_text()
            ns.update(repo=root,assets=root/'assets',tool=lambda _:Path('/bin/true'),run=lambda *args:None,
                      compile_unit=record,scala_libraries=lambda _: '')
            self.assertEqual(ns['main'](),0)
            self.assertEqual(generated,{'0.jar':'baseline marker','1.jar':(ROOT/'jvm/t01/ReorderedPilot.schema').read_text()})

    def test_runtime_does_not_receive_selector(self):
        _,launch=trial_jvm.recipe('scala',SLOT,ROOT)
        program=launch[3].removesuffix('sys.exit(main())\n')
        with tempfile.TemporaryDirectory() as tmp,patch.object(sys,'argv',['runner',*launch[4:]]):
            request=Path(tmp)/'in'
            observed=[]
            ns={}
            exec(program,ns)
            def capture(jar,body):
                observed.append((jar.name,body))
                return 0
            ns['launch']=capture
            with patch.dict(ns['os'].environ,SPRINT_BENCH_REQUEST=str(request)):
                for unit in ('t01pilot','t01alternate'):
                    request.write_text(json.dumps(dict(v=1,slot=SLOT,op='decode',params=dict(unit=unit,root='Pilot'),input=dict(bytes=''))))
                    self.assertEqual(ns['main'](),0)
            self.assertEqual([x[0] for x in observed],['0.jar','1.jar'])
            self.assertEqual(observed[0][1],observed[1][1])


if __name__=='__main__':
    unittest.main()
