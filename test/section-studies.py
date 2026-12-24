"""Constructed regression cases for the research summaries in §§49–52."""
from pathlib import Path
import itertools
import sys
import unittest
import math

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"research"/"v2"))
import second_read as joint
from whole_analysis import change, decisions, compare, length_test
from whole_leads import category
from whole_replay import bounds, expected
from whole_switch import transition
from whole_tables import build_sheet, movement_sheet
from whole_order import edge
from intro_metrics import compare as curves, COLUMNS, ALGORITHMS
from intro_review import eligible
from intro_tables import gate
from version_results import align, operational
import csv
import io

class SectionStudyChecks(unittest.TestCase):
    def test_change_requires_all_domains_and_both_gains(self):
        def result(n,a,low):
            m={"above":[a,n],"vsCoverage":{"difference":[.1,low,.2]}}
            return {"methods":{"desklib":{"p05":{"mean":m}}}}
        def suite():
            return {b:{"arms":{k:result(100,5,.01) for k in ("original","mixed","reworded")}}
                    for b in ("aig","idm","pmc-early","pmc-later")}
        trial=suite()
        self.assertTrue(gate(trial)["conditionsMet"])
        self.assertFalse(gate(trial)["changeDefault"])
        for key in trial:
            bad=suite()
            bad[key]["arms"]["original"]=result(99,5,.02)
            self.assertFalse(gate(bad)["conditionsMet"])
        for k in ("mixed","reworded"):
            bad=suite()
            bad["aig"]["arms"][k]=result(100,5,0)
            self.assertFalse(gate(bad)["conditionsMet"])

    def test_both_sides_required_for_v1_comparison(self):
        def row(letter,n):
            return dict(paper=n,digest=letter+str(n))
        arms={"original":[row("a",1),row("a",2)],"mixed":[row("b",1),row("b",2)]}
        source=dict(a1=[120],a2=[120],b1=[0],b2=[90])
        data=align(dict(items=arms,paired=True),source)
        self.assertEqual([r["paper"] for r in data["original"]],[2])
        self.assertEqual([r["paper"] for r in data["mixed"]],[2])
        independent=align(dict(items=arms,paired=False),source)
        self.assertEqual([r["paper"] for r in independent["original"]],[1,2])
        self.assertEqual([r["paper"] for r in independent["mixed"]],[2])

    def test_version_operation_follows_group_not_window(self):
        d={"section":"introduction","score":{"quick":[{"codes":[1],"intro":{"above":False}}]}}
        self.assertFalse(operational(d,"quick",0))
        d.update(section="abstract",usable=(0,))
        self.assertTrue(operational(d,"quick",0))
        d["score"]["quick"][0]["codes"]=[None]
        with self.assertRaises(AssertionError):
            operational(d,"quick",0)

    def test_alternate_corpus_pairing(self):
        def records(letter,n):
            return [dict(paper=letter+str(i),tokens=i+1,
                         ordered={m:{k:i%3 for k in COLUMNS} for m in ALGORITHMS}) for i in range(n)]
        a,b=records("u",9),records("v",6)
        x=curves("demo",a,b,False,55,8)
        self.assertEqual(x,curves("demo",a,b,False,55,17))
        self.assertEqual(x["methods"]["quick-p05"]["values"]["auc"][0],.5)
        # Each paired bootstrap draw of the same texts has perfect score ties.
        exact=curves("demo",a,a,True,55,8)
        self.assertEqual(exact["methods"]["luca-mean"]["values"]["auc"],[.5,.5,.5])
        self.assertNotEqual(x["methods"]["luca-mean"]["values"]["auc"],[.5,.5,.5])
        with self.assertRaises(AssertionError):
            curves("demo",a,a,False,10,4)
        with self.assertRaises(AssertionError):
            curves("demo",a,a[::-1],True,10,4)

    def test_alternate_unassessed_sections(self):
        def score(codes):
            return [dict(codes=codes,checked=120*sum(v is not None for v in codes),
                         intro={"above":None}) for _ in range(2)]
        blank={"luca":None,"desklib":None}
        d=dict(align={"status":"missing"},quick=score([]),count=0)
        self.assertEqual(eligible(d,blank,blank),"missing")
        d["align"]["status"]="direct"
        self.assertEqual(eligible(d,blank,blank),"empty")
        d.update(count=2,quick=score([0,1]),blocks=[{"kind":"introduction"}]*2)
        v=dict(desklib=score([0,1]),luca=score([0,None]))
        self.assertEqual(eligible(d,blank,v),"differentWindows")
        v["luca"]=v["desklib"]
        self.assertEqual(eligible(d,blank,v),"noGroupThreshold")
        d["blocks"][0]["kind"]="figure"
        self.assertEqual(eligible(d,blank,v),"differentRole")

    def test_transition_is_not_an_origin_label(self):
        # An input switch can involve two arms. It cannot also be an
        # original-versus-edited pair in the rate table.
        p=decisions([(False,True)])
        c=compare([(False,True)],[(True,False)])
        values=dict(fixed=p,first=p,any=p,fixedToFirst=c,firstToAny=c,fixedToAny=c,
                    matchedWidth=dict(n=1,any=p,prefix=p,anyToPrefix=c),
                    aggregate=dict(n=1,threshold=0.1,any=p,section=p,anyToSection=c))
        panel={b:{k:values for k in ("quick","desklib","luca")} for b in ("p05","p01")}
        for k in ("all","frozen","outsideLengths","overlap","clean"):
            panel[k]=dict(available={"n":0})
        data={"panels":{"example":panel},"intersection":{}}
        rates=list(csv.DictReader(io.StringIO(build_sheet(data))))
        moves=list(csv.DictReader(io.StringIO(movement_sheet(data))))
        self.assertEqual(len(rates),42)
        self.assertEqual(len(moves),60)
        self.assertNotIn("aggregate.anyToSection",{x["scope"] for x in rates})
        self.assertIn("anyToSection",{x["transition"] for x in moves})
        self.assertIn("anyToPrefix",{x["transition"] for x in moves})
        self.assertTrue(all(x["reference_alerts"]=="0" and x["variant_alerts"]=="1" for x in rates))

    def test_extreme_roc_steps(self):
        r=edge([1]*53,[1]*53,100)
        self.assertEqual((r["strict"],r["inclusive"],r["tied"]),([0,0],[53,53],[53,53]))
        self.assertTrue(r["lessThanOne"])
        self.assertAlmostEqual(r["roc"],.01)
        self.assertAlmostEqual(r["mean"],.005)
        v=edge([2]+[0]*19,[1]*20,20)
        self.assertEqual(v["strict"],[1,20])
        self.assertEqual((v["roc"],v["mean"]),(1,0))

    def test_rank_direction_and_ties(self):
        pack=lambda x: {"tokens":x}
        cases=[(pack(2),pack(1)),(pack(1),pack(1))]
        self.assertEqual(length_test(cases)["auc"][0],.75)
        self.assertEqual(length_test([(b,a) for a,b in cases])["auc"][0],.25)

    def test_missing_denominator_and_uncertainty(self):
        self.assertEqual(joint.wilson(0,0),[0,0,None,None,None])
        self.assertGreater(joint.wilson(0,10)[-1],0)
        self.assertLess(joint.wilson(10,10)[-2],1)
        with self.assertRaises(AssertionError):
            decisions([(False,None)])
        with self.assertRaises(AssertionError):
            compare([(True,False)],[])

    def test_pair_preservation(self):
        a=change([False,True,True,False],[True,False,True,False])
        self.assertEqual([a[x] for x in ["added","lost","both","neither"]],[1,1,1,1])
        self.assertEqual(a["difference"][0],0)
        pair=decisions([(False,True),(False,True),(True,False),(True,True)])
        self.assertEqual([pair["ref"][0],pair["edit"][0],pair["paired"]["added"]],[2,3,2])

    def test_joint_all_cells_and_ties(self):
        # One occurrence of each ordered pair of decision codes. An equality
        # at the threshold is not an alert.
        names=["contrast","desklib","luca"]
        cut=dict.fromkeys(names,.5)
        def doc(i,j):
            return {"paper":i,"n":120,**{k:.75 if j&b else .5 for k,b in zip(names,(4,2,1))}}
        pairs=[(doc(i,a),doc(i,b)) for i,(a,b) in enumerate(itertools.product(range(8),repeat=2))]
        margins={k:{"physics-p05":{"t":.5,"fpr":[32,64],"tpr":[32,64]}} for k in names}
        r=joint.analyze(pairs,cut,margins,"p05",False)
        self.assertEqual(r["pairedCodes"],[[1]*8]*8)
        self.assertEqual(r["reference"]["givenNoQuick"]["either"][:2],[24,32])
        self.assertEqual(r["measurements"]["anyOfThree"]["reference"][:2],[56,64])
        self.assertEqual(r["measurements"]["additionalLocal"]["variant"][:2],[24,64])
        self.assertEqual(r["measurements"]["localBoth"]["bothForms"],4)
        pairs[0][0]["paper"]="changed"
        with self.assertRaises(AssertionError):
            joint.analyze(pairs,cut,margins,"p05",False)

    def test_ineligible_and_clipped(self):
        t=bounds("body","introduction120","desklib","p05")
        def b(i):
            return dict(n=120,first=120*i,eligible=True,ref="body",role="introduction120",
                        unmatched=None,kind="introduction")
        record=dict(section="introduction",blocks=[b(i) for i in range(4)])
        record["blocks"][1]["unmatched"]="proof"
        record["blocks"][3]["eligible"]=False
        data=dict(rows=[{"margin":m,"clipped":flag} for m,flag in ((t,False),(t+1,False),(t+1,True))])
        v=expected(record,"desklib",data,"p05")
        self.assertEqual(v["codes"],[0,None,None,None])
        self.assertEqual(v["checked"],120)
        self.assertIsNone(v["intro"]["above"])
        self.assertEqual(v["intro"]["state"],"too-short")
        data["rows"][2].update(margin=math.nextafter(t,math.inf),clipped=False)
        v=expected(record,"desklib",data,"p05")
        self.assertEqual(v["codes"],[0,None,1,None])
        self.assertEqual(v["intro"]["count"],2)
        self.assertEqual(v["intro"]["above"],.5>v["intro"]["threshold"])
        record["blocks"][2]["first"]=0
        with self.assertRaises(AssertionError):
            expected(record,"desklib",data,"p05")

    def test_punctuation_and_length_changes(self):
        v={"n":2}
        self.assertEqual(category("one two","one two.",v,v),"trailing")
        self.assertEqual(category("one two","one two?",v,v),"trailing")
        self.assertEqual(category("one. two","one two",v,v),"other")
        self.assertEqual(category("one two","one two%",v,v),"other")
        self.assertEqual(category("one two","one two",v,v),"same")
        self.assertEqual(category("one two","one",v,{"n":1}),"length")
        self.assertEqual(category("one two",None,v,None),"unavailable")

    def test_reversed_changes_cannot_hide(self):
        limits=[2,2,3,3,3]
        raw=[1,2.5,2.5,4,1]
        item=dict(values=raw,limits=limits,decisions=[a>b for a,b in zip(raw,limits)])
        t=transition([item])
        self.assertEqual(t["pathCounts"],[0,0,0,0,1])
        self.assertEqual(t["endpoints"]["neither"],1)
        self.assertEqual(t["transitions"]["cutoffOnly"]["lost"],1)
        self.assertEqual(t["transitions"]["rebatch"]["lost"],1)

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Use assertions.")
    unittest.main(verbosity=2)
