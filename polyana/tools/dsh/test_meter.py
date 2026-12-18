import json
import unittest
from datetime import datetime, timezone

from meter import account, group, rate


class SessionTest(unittest.TestCase):
    def events(self, n):
        base = dict(turn=n, time=1000*n)
        step = dict(base, step=1, provider='hf-sail',
                    model='deepseek-ai/DeepSeek-V4.1-Flash-1214:sail-research')
        msg = dict(step, type='assistant/message', usage=dict(
            inputTokens=137, outputTokens=132, cacheReadTokens=135680, totalTokens=135949))
        return [dict(base,type='turn/start'), msg, msg, dict(step,type='step/end'),
                dict(base,type='turn/end',time=base['time']+200,completed=True)]

    def test_resume_and_split(self):
        rows = account(self.events(1)+self.events(2)+self.events(3))
        b, a = group([('id','{"1":"a","3":"b"}','thread',json.dumps(rows))])
        self.assertEqual((a['total'], a['ms'], a['cached'], b['total']),
                         (271898, 400, 271360, 135949))
        self.assertFalse(a['partial'])
        self.assertEqual(a['route'], 'Sail')

    def test_unfinished_and_unknown(self):
        events = self.events(1)
        events[1]['model'] = 'unknown'
        r, = account(events[:-1])
        self.assertEqual((r['nano'],r['partial'],r['status']), (0,True,'incomplete'))

    def test_weekday(self):
        def price(day,hour):
            stamp = datetime(2026,12,day,hour,tzinfo=timezone.utc).timestamp()*1000
            return rate('DeepSeek',stamp)[0]
        self.assertEqual([price(18,h) for h in [0,1,4,6,10,17]], [150,300,150,300,150,150])
        self.assertEqual(price(19,1),150)
