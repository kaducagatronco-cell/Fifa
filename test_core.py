import unittest, tempfile, random
from pathlib import Path
from unittest.mock import patch
import teams, simulation, career, extras, player_profile, upgrade
from match_clock import FixedClock
class CoreTests(unittest.TestCase):
    def test_teams(self):
        self.assertEqual(len(teams.NATIONS),48);self.assertEqual(len(teams.PLAYERS),864)
        self.assertEqual(len(set(teams.roster(47))),18)
    def test_fixed_clock(self):
        c=FixedClock();times=[]
        for _ in range(120):c.advance(1/120,times.append)
        self.assertEqual(len(times),60)
    def test_analog(self):
        def travel(x):
            m=simulation.Match(10,0,fixed=9);p=m.players[0][9][0];m.step(1/60,[{'x':x},None]);return m.players[0][9][0]-p
        self.assertAlmostEqual(travel(.5)*2,travel(1))
    def test_goal(self):
        m=simulation.Match();m.ball=[53.,0];m.cool=1;m.step(1/60,[{},{}]);self.assertEqual(m.score,[1,0])
    def test_clock_match(self):
        m=simulation.Match(1,5)
        for _ in range(61):m.step(1/60,[None,None])
        self.assertEqual(m.remaining,0)
    def test_buy_and_share(self):
        with tempfile.TemporaryDirectory() as d,patch.object(player_profile,'PATH',Path(d)/'save.json'):
            p=player_profile.load();self.assertTrue(player_profile.buy(p,'1:1'));self.assertTrue(player_profile.receive(p,player_profile.share(p)));self.assertIn('1:1',player_profile.load()['owned'])
    def test_loan(self):
        with tempfile.TemporaryDirectory() as d,patch.object(player_profile,'PATH',Path(d)/'save.json'):
            p=player_profile.load();extras.action(p,'bank');self.assertEqual(p['debt'],1100);extras.action(p,'loan');self.assertEqual(len(p['loans']),1)
            for _ in range(3):extras.finish(p,[0,0])
            self.assertEqual(len(p['loans']),0)
    def test_careers(self):
        for k in ('existing','custom','manager'):
            c=career.create(k,47);career.train(c);career.finish(c,2,1);self.assertEqual(c['wins'],1)
    def test_history(self):
        with tempfile.TemporaryDirectory() as d,patch.object(upgrade,'DB',Path(d)/'db.sqlite'):
            p={'wins':1,'matches':1};upgrade.defaults(p,{});upgrade.record(p,'friendly',['A','B'],[1,0],[2,1],[3,2]);self.assertEqual(len(p['match_log']),1);self.assertTrue(upgrade.DB.exists());self.assertIn('Primeira vitória',p['achievements'])
if __name__=='__main__':unittest.main()
